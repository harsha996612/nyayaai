"""Sparse and dense retrieval over the legal material shipped with NyayaAI.

The default dense representation is a deterministic random projection of hashed
word, bigram, and character features. It works offline and is explicitly reported
as a lexical embedding. A cached Sentence Transformers model can be enabled via
environment variables; retrieval never labels the lexical fallback as semantic.
"""

from __future__ import annotations

import hashlib
import importlib.util
import logging
import math
import os
import random
import re
import threading
from collections import Counter
from pathlib import Path
from typing import Any

from rag.indian_statutes import INDIAN_STATUTORY_DATABASE
from rag.knowledge_base import get_all_provisions
from rag.query_terms import STOPWORDS, expanded_query_text, expanded_query_weights, query_groups

logger = logging.getLogger(__name__)

TOKEN_RE = re.compile(r"[a-z0-9]+")
DEFAULT_MODE = os.getenv("NYAYAAI_RETRIEVAL_MODE", "hybrid").lower()
try:
    DEFAULT_DENSE_WEIGHT = float(os.getenv("NYAYAAI_DENSE_WEIGHT", "0.5"))
    if not math.isfinite(DEFAULT_DENSE_WEIGHT):
        DEFAULT_DENSE_WEIGHT = 0.5
except ValueError:
    DEFAULT_DENSE_WEIGHT = 0.5


def _build_corpus() -> list[dict[str, Any]]:
    """Merge locally available constitutional provisions and statutory records."""
    documents: list[dict[str, Any]] = []
    seen: set[str] = set()

    for provision in get_all_provisions():
        source_id = str(provision.get("article_number") or "Constitution provision").strip()
        key = source_id.casefold()
        if key in seen:
            continue
        seen.add(key)
        title = str(provision.get("title") or source_id).strip()
        text = str(provision.get("text") or "").strip()
        documents.append({
            **provision,
            "source_id": source_id,
            "act_name": "Constitution of India",
            "section_or_article": source_id,
            "source_type": "constitutional_provision",
            "search_text": " ".join((source_id, title, provision.get("part", ""), text)),
        })

    for statute in INDIAN_STATUTORY_DATABASE:
        source_id = str(statute.get("code") or statute.get("bns_section") or "statutory provision").strip()
        key = source_id.casefold()
        if key in seen:
            continue
        seen.add(key)
        keywords = " ".join(str(value) for value in statute.get("keywords", []))
        requirements = str(statute.get("procedural_requirements", ""))
        text = " ".join(part for part in (
            str(statute.get("act", "")),
            str(statute.get("bns_section", "")),
            str(statute.get("ipc_equivalent", "")),
            str(statute.get("title", "")),
            str(statute.get("domain", "")),
            keywords,
            requirements,
        ) if part).strip()
        documents.append({
            "source_id": source_id,
            "article_number": source_id,
            "section_or_article": str(statute.get("bns_section") or ""),
            "act_name": str(statute.get("act") or "Indian law"),
            "title": str(statute.get("title") or source_id),
            "text": text,
            "search_text": text,
            "source_type": "curated_statutory_record",
            "domain": str(statute.get("domain") or ""),
            "ipc_equivalent": str(statute.get("ipc_equivalent") or ""),
        })

    return documents


class BM25SearchEngine:
    """Small dependency-free BM25 index that exposes uncalibrated raw scores."""

    def __init__(self, corpus: list[dict[str, Any]], k1: float = 1.5, b: float = 0.75):
        self.corpus = corpus
        self.k1 = k1
        self.b = b
        self.doc_lengths: list[int] = []
        self.doc_freqs: Counter[str] = Counter()
        self.doc_token_counts: list[Counter[str]] = []
        self.avg_doc_len = 1.0
        self._build_index()

    @staticmethod
    def tokenize(text: str) -> list[str]:
        return TOKEN_RE.findall(text.lower())

    def _build_index(self) -> None:
        for doc in self.corpus:
            tokens = self.tokenize(str(doc.get("search_text") or doc.get("text") or ""))
            counts = Counter(tokens)
            self.doc_token_counts.append(counts)
            self.doc_lengths.append(len(tokens))
            self.doc_freqs.update(counts.keys())
        if self.corpus:
            self.avg_doc_len = sum(self.doc_lengths) / len(self.doc_lengths) or 1.0

    def score_all(self, query: str) -> list[float]:
        weights = expanded_query_weights(query)
        if not weights:
            return [0.0] * len(self.corpus)

        n_docs = len(self.corpus)
        scores: list[float] = []
        for index, doc in enumerate(self.corpus):
            counts = self.doc_token_counts[index]
            doc_len = self.doc_lengths[index]
            score = 0.0
            for token, query_weight in weights.items():
                tf = counts.get(token, 0)
                if not tf:
                    continue
                df = self.doc_freqs[token]
                idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
                denom = tf + self.k1 * (1.0 - self.b + self.b * doc_len / self.avg_doc_len)
                score += query_weight * idf * (tf * (self.k1 + 1.0) / denom)

            # Give literal provision and section references a small, bounded boost.
            ref = str(doc.get("section_or_article") or doc.get("article_number") or "")
            ref_numbers = set(re.findall(r"\d+[a-z]?", ref.lower()))
            query_terms = set(weights)
            if ref_numbers & query_terms:
                score += 3.0
            scores.append(score)
        return scores


class HashingDenseEncoder:
    """Offline lexical embedding using signed hashing and a dense projection.

    Random projection preserves much of the source feature cosine similarity; it
    does not infer meaning between unrelated words and is not a language model.
    """

    backend = "hashing_dense_lexical"
    output_dim = 256
    feature_dim = 2048

    def __init__(self) -> None:
        self.projection_rows: dict[int, tuple[float, ...]] = {}

    def _feature_vector(self, text: str) -> dict[int, float]:
        words = [word for word in TOKEN_RE.findall(text.lower()) if word not in STOPWORDS]
        features: Counter[str] = Counter(words)
        features.update(f"{left}_{right}" for left, right in zip(words, words[1:]))
        for word in words:
            if len(word) >= 4:
                padded = f"^{word}$"
                features.update(padded[i:i + 3] for i in range(len(padded) - 2))

        vector: dict[int, float] = {}
        for feature, count in features.items():
            digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
            value = int.from_bytes(digest, "little")
            slot = value % self.feature_dim
            sign = -1.0 if (value >> 32) & 1 else 1.0
            vector[slot] = vector.get(slot, 0.0) + sign * (1.0 + math.log(count))
        return vector

    def _projection(self, slot: int) -> tuple[float, ...]:
        row = self.projection_rows.get(slot)
        if row is None:
            generator = random.Random(9137 + slot)
            scale = 1.0 / math.sqrt(self.output_dim)
            row = tuple((1.0 if generator.getrandbits(1) else -1.0) * scale for _ in range(self.output_dim))
            self.projection_rows[slot] = row
        return row

    def encode(self, texts: list[str]) -> list[tuple[float, ...]]:
        encoded = []
        for text in texts:
            dense = [0.0] * self.output_dim
            for slot, value in self._feature_vector(text).items():
                row = self._projection(slot)
                for index, weight in enumerate(row):
                    dense[index] += value * weight
            norm = math.sqrt(sum(value * value for value in dense))
            if norm > 1e-12:
                dense = [value / norm for value in dense]
            encoded.append(tuple(dense))
        return encoded


class SentenceTransformerEncoder:
    """Optional pretrained dense encoder; downloads require explicit opt-in."""

    def __init__(self) -> None:
        model_name = os.getenv("NYAYAAI_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
        allow_download = os.getenv("NYAYAAI_ALLOW_MODEL_DOWNLOAD", "0").strip() == "1"
        cached_path = Path(model_name)
        model_cache = Path.home() / ".cache" / "huggingface" / "hub" / (
            "models--" + model_name.replace("/", "--")
        )
        if not allow_download and not (cached_path.exists() or model_cache.exists()):
            raise RuntimeError("No cached embedding model; set NYAYAAI_ALLOW_MODEL_DOWNLOAD=1 to download one")
        from sentence_transformers import SentenceTransformer

        if allow_download:
            self.model = SentenceTransformer(model_name)
        else:
            try:
                self.model = SentenceTransformer(model_name, local_files_only=True)
            except TypeError:
                # Older releases do not expose local_files_only in this constructor.
                os.environ["HF_HUB_OFFLINE"] = "1"
                self.model = SentenceTransformer(model_name)
        self.backend = f"sentence_transformers:{model_name}"

    def encode(self, texts: list[str]) -> list[tuple[float, ...]]:
        vectors = self.model.encode(texts, convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)
        return [tuple(float(value) for value in vector) for vector in vectors]


def _make_dense_encoder() -> HashingDenseEncoder | SentenceTransformerEncoder:
    requested = os.getenv("NYAYAAI_DENSE_BACKEND", "auto").lower()
    if requested in {"auto", "sentence-transformers", "sentence_transformers"} and importlib.util.find_spec("sentence_transformers"):
        try:
            return SentenceTransformerEncoder()
        except Exception as exc:
            logger.info("Pretrained dense encoder unavailable; using offline hashing embeddings: %s", exc)
    return HashingDenseEncoder()


class VectorStoreInterface:
    """Weighted BM25+dense retrieval with component scores for auditability."""

    def __init__(self) -> None:
        self.corpus = _build_corpus()
        self.sparse_engine = BM25SearchEngine(self.corpus)
        self.dense_encoder = _make_dense_encoder()
        self.document_vectors = self.dense_encoder.encode([
            str(doc.get("search_text") or doc.get("text") or "") for doc in self.corpus
        ])
        self.dense_backend = self.dense_encoder.backend

    def describe(self) -> dict[str, Any]:
        return {
            "corpus_size": len(self.corpus),
            "sparse_backend": "bm25",
            "dense_backend": self.dense_backend,
            "default_mode": DEFAULT_MODE if DEFAULT_MODE in {"hybrid", "bm25", "dense"} else "hybrid",
            "dense_weight": min(1.0, max(0.0, DEFAULT_DENSE_WEIGHT)),
            "score_interpretation": "query-relative ranking signal; not a probability",
        }

    def search(
        self,
        query: str,
        k: int = 5,
        mode: str | None = None,
        dense_weight: float | None = None,
    ) -> list[dict[str, Any]]:
        if not query.strip() or not self.corpus or k <= 0:
            return []

        active_mode = (mode or DEFAULT_MODE).lower()
        if active_mode not in {"hybrid", "bm25", "dense"} and mode is None:
            active_mode = "hybrid"
        if active_mode not in {"hybrid", "bm25", "dense"}:
            raise ValueError("retrieval mode must be 'hybrid', 'bm25', or 'dense'")
        weight = min(1.0, max(0.0, DEFAULT_DENSE_WEIGHT if dense_weight is None else dense_weight))

        sparse_raw = self.sparse_engine.score_all(query)
        # Saturating BM25 keeps scores comparable across queries without making
        # each query's weakest document look relevant through min-max scaling.
        sparse_scores = [score / (score + 5.0) if score > 0 else 0.0 for score in sparse_raw]
        query_vector = self.dense_encoder.encode([expanded_query_text(query)])[0]
        dense_raw = [sum(left * right for left, right in zip(vector, query_vector)) for vector in self.document_vectors]
        dense_scores = [max(0.0, min(1.0, score)) for score in dense_raw]
        groups = query_groups(query)
        requested_references = {
            re.sub(r"[^a-z0-9]", "", match.casefold())
            for match in re.findall(
                r"\b(?:article|art\.?|section|sec\.?)\s*#?\s*\d+[a-z]?(?:\(\d+[a-z]?\))?",
                query,
                re.IGNORECASE,
            )
        }
        doc_terms = [set(self.sparse_engine.doc_token_counts[index]) for index in range(len(self.corpus))]
        coverage_scores = [
            sum(bool(group & terms) for group in groups) / len(groups) if groups else 0.0
            for terms in doc_terms
        ]

        ranked: list[tuple[float, int]] = []
        for index, (sparse_score, dense_score) in enumerate(zip(sparse_scores, dense_scores)):
            # Long case descriptions naturally contain more terms, so keep the
            # minimum number of matching concepts without requiring 30% of every
            # word in the description to appear in a source.
            required_hits = min(4 if len(groups) > 8 else 3, len(groups))
            minimum_coverage = max(0.1, required_hits / max(1, len(groups)))
            document_reference = re.sub(
                r"[^a-z0-9]",
                "",
                str(self.corpus[index].get("section_or_article") or self.corpus[index].get("article_number") or "").casefold(),
            )
            exact_reference_match = document_reference in requested_references
            if coverage_scores[index] < minimum_coverage and not exact_reference_match:
                continue
            if active_mode in {"hybrid", "bm25"} and sparse_raw[index] <= 0:
                continue
            if active_mode == "bm25":
                fused = sparse_score
            elif active_mode == "dense":
                fused = dense_score
            else:
                fused = (1.0 - weight) * sparse_score + weight * dense_score
            if exact_reference_match:
                fused += 0.25
                if self.corpus[index].get("source_type") == "constitutional_provision":
                    fused += 0.15
            ranked.append((fused, index))

        ranked.sort(key=lambda row: (row[0], coverage_scores[row[1]], sparse_scores[row[1]], dense_scores[row[1]]), reverse=True)
        results: list[dict[str, Any]] = []
        for fused_score, index in ranked[:k]:
            item = dict(self.corpus[index])
            item.update({
                "relevance_score": round(float(fused_score), 4),
                "fusion_score": round(float(fused_score), 4),
                "sparse_score": round(float(sparse_scores[index]), 4),
                "dense_score": round(float(dense_scores[index]), 4),
                "term_coverage": round(float(coverage_scores[index]), 4),
                "retrieval_mode": active_mode,
                "dense_backend": self.dense_backend,
                "score_interpretation": "query-relative ranking signal; not a probability",
            })
            results.append(item)
        return results


_vector_store: VectorStoreInterface | None = None
_vector_store_lock = threading.Lock()


def get_vector_store() -> VectorStoreInterface:
    """Return the process-wide indexed corpus."""
    global _vector_store
    if _vector_store is None:
        with _vector_store_lock:
            if _vector_store is None:
                _vector_store = VectorStoreInterface()
    return _vector_store
