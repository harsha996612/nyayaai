/**
 * NyayaAI — Frontend API Client
 * Supports 13-stage SSE streaming, multimodal image/document ingestion,
 * statutory section discovery, case breakthroughs, and dual personas (Advocate vs Citizen).
 */

export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8001";

export interface StageUpdate {
  stage_id: string;
  status: "pending" | "running" | "done" | "failed" | "skipped";
  message: string;
  output_preview?: string;
}

export interface CitedArticle {
  article_number: string;
  title: string;
  text: string;
  relevance_score: number;
  act_name?: string;
  section_or_article?: string;
  source_type?: string;
  retrieval_method?: string;
  sparse_score?: number;
  dense_score?: number;
}

export interface StatutorySection {
  act: string;
  section: string;
  ipc_equivalent: string;
  title: string;
  bailable: string;
  punishment: string;
}

export interface CaseBreakthrough {
  category: "Procedural Flaw" | "Evidentiary Gap" | "Constitutional Shield" | "Winning Precedent" | "Cross-Examination Angle" | string;
  title: string;
  impact_level: "Critical" | "High" | "Medium" | string;
  description: string;
  statutory_basis: string;
  tactical_advantage: string;
}

export interface TrustMetrics {
  overall_score: number;
  source_grounding: number;
  hallucination_risk: number;
  jurisdictional_relevance: number;
  confidence_level: "high" | "medium" | "low";
  citation_precision?: number;
  verified_citations?: number;
  unverified_citations?: number;
  citation_checks?: { reference: string; verified: boolean; supporting_source_ids: string[] }[];
  evaluation_method?: string;
  score_note?: string;
}

export interface ExplainabilityData {
  reasoning_steps: string[];
  key_articles_cited: string[];
  plain_language_summary: string;
}

export interface FinalRecommendation {
  query: string;
  persona: "advocate" | "citizen" | string;
  domain: string;
  summary: string;
  detailed_analysis: string;
  applicable_articles: CitedArticle[];
  identified_sections: StatutorySection[];
  breakthroughs: CaseBreakthrough[];
  explainability: ExplainabilityData;
  trust_metrics: TrustMetrics;
  recommended_actions: string[];
  disclaimers: string[];
  processing_time_ms: number;
  timestamp: number;
  scope_status?: "in_scope" | "out_of_scope" | "uncertain" | string;
  scope_reason?: string;
}

export interface PipelineStageMeta {
  id: string;
  name: string;
  desc: string;
}

/**
 * Stream a legal query through the 13-stage pipeline via SSE.
 */
export async function streamLegalQuery(
  query: string,
  persona: "advocate" | "citizen" = "advocate",
  imageData?: string[],
  documentAttachments?: string[],
  onStageUpdate?: (update: StageUpdate) => void,
  onFinalResult?: (result: FinalRecommendation) => void,
  onError?: (errorMsg: string) => void
): Promise<void> {
  try {
    const res = await fetch(`${API_BASE}/api/query/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query,
        persona,
        image_data: imageData,
        document_attachments: documentAttachments,
      }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Network error" }));
      onError?.(err.detail || "Server error occurred");
      return;
    }

    const reader = res.body?.getReader();
    if (!reader) {
      onError?.("Streaming response body unavailable");
      return;
    }

    const decoder = new TextDecoder();
    let buffer = "";
    let terminalEventReceived = false;

    const handleEventBlock = (block: string) => {
      let eventName = "";
      const dataLines: string[] = [];
      for (const line of block.split(/\r?\n/)) {
        if (line.startsWith("event:")) {
          eventName = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          dataLines.push(line.slice(5).trim());
        }
      }
      if (dataLines.length === 0) return;

      try {
        const parsed = JSON.parse(dataLines.join("\n"));
        if (eventName === "stage_update" || parsed.stage_id) {
          onStageUpdate?.(parsed as StageUpdate);
        } else if (eventName === "result" || parsed.query) {
          terminalEventReceived = true;
          onFinalResult?.(parsed as FinalRecommendation);
        } else if (eventName === "error" || parsed.error) {
          terminalEventReceived = true;
          onError?.(parsed.error || "Execution error in agent pipeline");
        }
      } catch {
        terminalEventReceived = true;
        onError?.("The analysis stream returned an unreadable response. Please retry.");
      }
    };

    while (true) {
      const { done, value } = await reader.read();
      if (done) {
        buffer += decoder.decode();
        break;
      }

      buffer += decoder.decode(value, { stream: true });
      const blocks = buffer.split(/\r?\n\r?\n/);
      buffer = blocks.pop() || "";
      for (const block of blocks) {
        handleEventBlock(block);
      }
    }

    if (buffer.trim()) handleEventBlock(buffer);
    if (!terminalEventReceived) {
      onError?.("The analysis stream ended before an answer arrived. Please retry.");
    }
  } catch (err) {
    onError?.(err instanceof Error ? err.message : "Connection to NyayaAI backend failed");
  }
}

/**
 * Upload a document or evidence image (PDF, JPG, PNG) for OCR/Text extraction.
 */
export async function uploadLegalFile(file: File): Promise<{
  extracted_text: string;
  filename: string;
  file_type: "image" | "document";
  summary?: string;
  has_visual_evidence?: boolean;
  truncated?: boolean;
}> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${API_BASE}/api/upload`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Upload processing failed" }));
    throw new Error(error.detail || "Upload processing failed");
  }
  return res.json();
}

/**
 * Submit explicit user feedback. The backend stores it in process memory only.
 */
export async function submitHumanFeedback(params: {
  query: string;
  action: "accept" | "edit" | "reject";
  correction?: string;
  original_recommendation?: string;
}): Promise<{ status: string; adjusted_recommendation?: string }> {
  const res = await fetch(`${API_BASE}/api/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });

  if (!res.ok) {
    throw new Error("Failed to record feedback");
  }
  return res.json();
}
