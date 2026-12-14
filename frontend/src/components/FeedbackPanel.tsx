"use client";

import React, { useState } from "react";
import { Check, Edit3, X, Send, MessageSquare } from "lucide-react";
import { GlassPanel } from "./ui/GlassPanel";
import { submitHumanFeedback } from "@/lib/api";

interface FeedbackPanelProps {
  query: string;
  recommendationText: string;
}

export function FeedbackPanel({ query, recommendationText }: FeedbackPanelProps) {
  const [currentAction, setCurrentAction] = useState<"accept" | "edit" | "reject" | null>(null);
  const [correctionText, setCorrectionText] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [feedbackStatus, setFeedbackStatus] = useState<string | null>(null);
  const [adjustedResult, setAdjustedResult] = useState<string | null>(null);

  const handleActionClick = async (action: "accept" | "edit" | "reject") => {
    if (action === "edit") {
      setCurrentAction("edit");
      return;
    }

    setIsSubmitting(true);
    setCurrentAction(action);
    try {
      const res = await submitHumanFeedback({
        query,
        action,
        original_recommendation: recommendationText,
      });
      setFeedbackStatus(
        action === "accept"
          ? "Feedback recorded. This does not verify the legal analysis."
          : "Feedback recorded for later review."
      );
      if (res.adjusted_recommendation) {
        setAdjustedResult(res.adjusted_recommendation);
      }
    } catch {
      setFeedbackStatus("Failed to submit feedback to backend");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleCorrectionSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!correctionText.trim()) return;

    setIsSubmitting(true);
    try {
      const res = await submitHumanFeedback({
        query,
        action: "edit",
        correction: correctionText.trim(),
        original_recommendation: recommendationText,
      });
      setFeedbackStatus("Your correction was recorded in server memory; it was not independently verified.");
      if (res.adjusted_recommendation) {
        setAdjustedResult(res.adjusted_recommendation);
      }
    } catch {
      setFeedbackStatus("Failed to save correction");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <GlassPanel depth={1} style={{ padding: "18px 20px", marginTop: "16px" }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "14px", flexWrap: "wrap", gap: "10px" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <MessageSquare size={16} color="var(--accent-teal)" />
          <span style={{ fontSize: "0.875rem", fontWeight: 600, color: "var(--text-primary)" }}>
            Feedback on this answer
          </span>
        </div>
        <span style={{ fontSize: "0.75rem", color: "var(--text-tertiary)" }}>
          Stage 12: Explicit feedback only
        </span>
      </div>

      <p style={{ fontSize: "0.72rem", color: "var(--text-tertiary)", lineHeight: 1.5, margin: "0 0 12px" }}>
        Feedback is kept in backend process memory and is lost on restart. It does not train the model or change graph weights.
      </p>

      {/* Action Buttons */}
      <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
        <button
          onClick={() => handleActionClick("accept")}
          disabled={isSubmitting}
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "6px",
            padding: "8px 16px",
            borderRadius: "9999px",
            fontSize: "0.8125rem",
            fontWeight: 600,
            cursor: isSubmitting ? "not-allowed" : "pointer",
            border: currentAction === "accept" ? "1px solid var(--accent-emerald)" : "1px solid var(--glass-border-outer)",
            background: currentAction === "accept" ? "var(--status-good-bg)" : "var(--glass-2)",
            color: currentAction === "accept" ? "var(--accent-emerald)" : "var(--text-secondary)",
            transition: "all 0.2s",
          }}
        >
          <Check size={14} />
          <span>Helpful</span>
        </button>

        <button
          onClick={() => handleActionClick("edit")}
          disabled={isSubmitting}
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "6px",
            padding: "8px 16px",
            borderRadius: "9999px",
            fontSize: "0.8125rem",
            fontWeight: 600,
            cursor: isSubmitting ? "not-allowed" : "pointer",
            border: currentAction === "edit" ? "1px solid var(--accent-cyan)" : "1px solid var(--glass-border-outer)",
            background: currentAction === "edit" ? "var(--status-active-bg)" : "var(--glass-2)",
            color: currentAction === "edit" ? "var(--accent-cyan)" : "var(--text-secondary)",
            transition: "all 0.2s",
          }}
        >
          <Edit3 size={14} />
          <span>Edit &amp; Add Caveat</span>
        </button>

        <button
          onClick={() => handleActionClick("reject")}
          disabled={isSubmitting}
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "6px",
            padding: "8px 16px",
            borderRadius: "9999px",
            fontSize: "0.8125rem",
            fontWeight: 600,
            cursor: isSubmitting ? "not-allowed" : "pointer",
            border: currentAction === "reject" ? "1px solid var(--accent-rose)" : "1px solid var(--glass-border-outer)",
            background: currentAction === "reject" ? "var(--status-critical-bg)" : "var(--glass-2)",
            color: currentAction === "reject" ? "var(--accent-rose)" : "var(--text-secondary)",
            transition: "all 0.2s",
          }}
        >
          <X size={14} />
          <span>Flag for review</span>
        </button>
      </div>

      {/* Edit Form */}
      {currentAction === "edit" && !feedbackStatus && (
        <form onSubmit={handleCorrectionSubmit} style={{ marginTop: "14px" }}>
          <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
            <label style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--text-secondary)" }}>
              Add a note or correction:
            </label>
            <textarea
              rows={3}
              value={correctionText}
              onChange={(e) => setCorrectionText(e.target.value)}
              placeholder="Add context, identify an issue, or provide a source for review..."
              style={{
                width: "100%",
                background: "var(--bg-base)",
                border: "1px solid var(--glass-border-outer)",
                borderRadius: "12px",
                padding: "10px 14px",
                color: "var(--text-primary)",
                fontFamily: "var(--font-sans)",
                fontSize: "0.8125rem",
                outline: "none",
                resize: "vertical",
              }}
            />
            <div style={{ display: "flex", justifyContent: "flex-end" }}>
              <button
                type="submit"
                disabled={isSubmitting || !correctionText.trim()}
                className="btn-solid"
                style={{ fontSize: "0.75rem", padding: "6px 14px" }}
              >
                <Send size={13} />
                <span>Submit Correction</span>
              </button>
            </div>
          </div>
        </form>
      )}

      {/* Feedback Status Alert */}
      {feedbackStatus && (
        <div
          style={{
            marginTop: "12px",
            padding: "10px 14px",
            borderRadius: "10px",
            background: "var(--accent-teal-glow)",
            border: "1px solid var(--liquid-border-focus)",
            display: "flex",
            alignItems: "center",
            gap: "8px",
            fontSize: "0.8125rem",
            color: "var(--text-primary)",
          }}
        >
          <Check size={16} color="var(--accent-teal)" />
          <span>{feedbackStatus}</span>
        </div>
      )}

      {/* Adjusted Recommendation Display */}
      {adjustedResult && (
        <div
          style={{
            marginTop: "10px",
            padding: "12px 14px",
            borderRadius: "10px",
            background: "var(--bg-base)",
            border: "1px solid var(--glass-border-outer)",
            fontSize: "0.8125rem",
            color: "var(--text-secondary)",
            lineHeight: 1.6,
          }}
        >
          <span style={{ fontWeight: 600, color: "var(--accent-cyan)", display: "block", marginBottom: "4px" }}>
            Updated Recommendation Payload:
          </span>
          {adjustedResult}
        </div>
      )}
    </GlassPanel>
  );
}
