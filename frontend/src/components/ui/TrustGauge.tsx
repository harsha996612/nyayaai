"use client";

import React from "react";
import { motion } from "framer-motion";
import { ShieldCheck } from "lucide-react";
import type { TrustMetrics } from "@/lib/api";

interface TrustGaugeProps {
  metrics: TrustMetrics;
}

export function TrustGauge({ metrics }: TrustGaugeProps) {
  const score = Math.max(0, Math.min(100, metrics.overall_score));
  
  // Radial circle params
  const radius = 42;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (score / 100) * circumference;

  const getColor = () => {
    if (score >= 85) return "var(--status-good-text)";
    if (score >= 65) return "var(--status-caution-text)";
    return "var(--status-critical-text)";
  };

  const getBadgeStyle = () => {
    if (metrics.confidence_level === "high") {
      return { bg: "var(--status-good-bg)", text: "var(--status-good-text)", border: "var(--status-good-border)" };
    }
    if (metrics.confidence_level === "medium") {
      return { bg: "var(--status-caution-bg)", text: "var(--status-caution-text)", border: "var(--status-caution-border)" };
    }
    return { bg: "var(--status-critical-bg)", text: "var(--status-critical-text)", border: "var(--status-critical-border)" };
  };

  const badge = getBadgeStyle();

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
      {/* Top Header */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          <ShieldCheck size={18} color="var(--accent-teal)" />
          <span style={{ fontSize: "0.875rem", fontWeight: 600, color: "var(--text-primary)" }}>
            Evidence Verification Signal
          </span>
        </div>
        <span
          style={{
            fontSize: "0.75rem",
            fontWeight: 700,
            padding: "3px 10px",
            borderRadius: "9999px",
            background: badge.bg,
            color: badge.text,
            border: `1px solid ${badge.border}`,
            textTransform: "uppercase",
            letterSpacing: "0.05em",
          }}
        >
          {metrics.confidence_level} CONFIDENCE
        </span>
      </div>

      <p style={{ margin: "-8px 0 0", fontSize: "0.75rem", color: "var(--text-tertiary)", lineHeight: 1.5 }}>
        Rule-based heuristic from source overlap and citation-reference checks; it is not a probability of legal correctness.
      </p>

      {/* Radial Meter + Factor Breakdowns */}
      <div style={{ display: "grid", gridTemplateColumns: "110px 1fr", gap: "20px", alignItems: "center" }}>
        {/* Radial SVG Meter */}
        <div style={{ position: "relative", width: "100px", height: "100px", display: "flex", alignItems: "center", justifyContent: "center" }}>
          <svg width="100" height="100" viewBox="0 0 100 100" style={{ transform: "rotate(-90deg)" }}>
            {/* Background track */}
            <circle
              cx="50"
              cy="50"
              r={radius}
              fill="transparent"
              stroke="var(--glass-border-outer)"
              strokeWidth="7"
            />
            {/* Animated value track */}
            <motion.circle
              cx="50"
              cy="50"
              r={radius}
              fill="transparent"
              stroke={getColor()}
              strokeWidth="7"
              strokeDasharray={circumference}
              initial={{ strokeDashoffset: circumference }}
              animate={{ strokeDashoffset }}
              transition={{ duration: 1.2, ease: [0.16, 1, 0.3, 1] }}
              strokeLinecap="round"
            />
          </svg>
          <div style={{ position: "absolute", textAlign: "center" }}>
            <span style={{ fontSize: "1.375rem", fontWeight: 800, color: "var(--text-primary)" }}>
              {Math.round(score)}%
            </span>
          </div>
        </div>

        {/* Breakdown Horizontal Progress Bars */}
        <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
          {/* Source Grounding */}
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.75rem", marginBottom: "4px" }}>
              <span style={{ color: "var(--text-secondary)" }}>Source Grounding</span>
              <span style={{ fontWeight: 600, color: "var(--text-primary)" }}>{metrics.source_grounding}%</span>
            </div>
            <div style={{ height: "4px", width: "100%", background: "var(--glass-border-outer)", borderRadius: "9999px", overflow: "hidden" }}>
              <motion.div
                style={{ height: "100%", background: "var(--accent-teal)", borderRadius: "9999px" }}
                initial={{ width: 0 }}
                animate={{ width: `${metrics.source_grounding}%` }}
                transition={{ duration: 0.8, delay: 0.2 }}
              />
            </div>
          </div>

          {/* Hallucination Risk */}
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.75rem", marginBottom: "4px" }}>
              <span style={{ color: "var(--text-secondary)" }}>Hallucination Risk (Low is better)</span>
              <span style={{ fontWeight: 600, color: metrics.hallucination_risk < 10 ? "var(--status-good-text)" : "var(--status-caution-text)" }}>
                {metrics.hallucination_risk}%
              </span>
            </div>
            <div style={{ height: "4px", width: "100%", background: "var(--glass-border-outer)", borderRadius: "9999px", overflow: "hidden" }}>
              <motion.div
                style={{
                  height: "100%",
                  background: metrics.hallucination_risk < 10 ? "var(--status-good-text)" : "var(--status-caution-text)",
                  borderRadius: "9999px",
                }}
                initial={{ width: 0 }}
                animate={{ width: `${Math.min(100, metrics.hallucination_risk * 4)}%` }}
                transition={{ duration: 0.8, delay: 0.3 }}
              />
            </div>
          </div>

          {/* Jurisdictional Relevance */}
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.75rem", marginBottom: "4px" }}>
              <span style={{ color: "var(--text-secondary)" }}>Indian Statutory Fit</span>
              <span style={{ fontWeight: 600, color: "var(--text-primary)" }}>{metrics.jurisdictional_relevance}%</span>
            </div>
            <div style={{ height: "4px", width: "100%", background: "var(--glass-border-outer)", borderRadius: "9999px", overflow: "hidden" }}>
              <motion.div
                style={{ height: "100%", background: "var(--accent-cyan)", borderRadius: "9999px" }}
                initial={{ width: 0 }}
                animate={{ width: `${metrics.jurisdictional_relevance}%` }}
                transition={{ duration: 0.8, delay: 0.4 }}
              />
            </div>
          </div>
        </div>
      </div>

      <div style={{ padding: "10px 12px", borderRadius: "10px", background: "var(--glass-1)", border: "1px solid var(--glass-border-outer)", fontSize: "0.75rem", color: "var(--text-secondary)" }}>
        <strong style={{ color: "var(--text-primary)" }}>Citation checks: </strong>
        {metrics.verified_citations ?? 0} verified / {metrics.unverified_citations ?? 0} unverified
        {metrics.evaluation_method && <span style={{ color: "var(--text-tertiary)" }}> · {metrics.evaluation_method}</span>}
        {metrics.score_note && <div style={{ marginTop: "5px", color: "var(--text-tertiary)" }}>{metrics.score_note}</div>}
      </div>
    </div>
  );
}
