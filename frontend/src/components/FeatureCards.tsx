"use client";

import React from "react";
import { BookOpen, GitBranch, Share2, Scale, Cpu, ShieldCheck } from "lucide-react";
import { GlassPanel } from "./ui/GlassPanel";

const FEATURES = [
  {
    icon: BookOpen,
    title: "Selective Indian Law Corpus",
    description:
      "Searches curated local statutory records and a small set of constitutional provisions. It does not contain the full Constitution or a comprehensive law library.",
  },
  {
    icon: GitBranch,
    title: "13-Stage Inspectable Pipeline",
    description:
      "Shows the intake, retrieval, model, and analysis steps reported by the backend. Some planning and synthesis steps are deterministic modules, not independent AI agents.",
  },
  {
    icon: Share2,
    title: "Local Legal Knowledge Graph",
    description:
      "A small in-memory graph links selected constitutional provisions, cases, and doctrines. Its relationships are curated and do not update dynamically.",
  },
  {
    icon: Scale,
    title: "Structured IRAC Legal Reasoning",
    description:
      "Organizes the model response as Issue, Rule, Application, and Conclusion. The structure does not itself establish that the legal analysis is correct.",
  },
  {
    icon: Cpu,
    title: "Pluggable Foundation Models",
    description:
      "Backend configuration supports Gemini, Groq, or OpenAI-compatible endpoints. Model availability depends on server configuration and connectivity.",
  },
  {
    icon: ShieldCheck,
    title: "Heuristic Evidence Checks",
    description:
      "Checks explicit legal references against retrieved records and calculates a source-overlap signal. It is not a calibrated measure of correctness or hallucination detection.",
  },
];

export default function FeatureCards() {
  return (
    <section
      id="features-section"
      style={{
        padding: "80px 24px",
        maxWidth: "1080px",
        margin: "0 auto",
      }}
    >
      <div style={{ textAlign: "center", marginBottom: "48px" }}>
        <span className="label-eyebrow">What the Prototype Does</span>
        <h2 className="heading-title" style={{ marginTop: "8px", marginBottom: "12px" }}>
          Engineered for Indian Jurisprudence
        </h2>
        <p style={{ color: "var(--text-tertiary)", fontSize: "0.9375rem", maxWidth: "600px", margin: "0 auto" }}>
          A research prototype for exploring retrieval and structured legal analysis. Verify every source against current official law.
        </p>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))",
          gap: "16px",
        }}
      >
        {FEATURES.map((feat, i) => {
          const IconComp = feat.icon;
          return (
            <GlassPanel
              key={i}
              depth={2}
              hoverEffect
              style={{
                padding: "24px",
                display: "flex",
                flexDirection: "column",
                gap: "12px",
              }}
            >
              <div
                style={{
                  width: "40px",
                  height: "40px",
                  borderRadius: "10px",
                  background: "var(--accent-teal-glow)",
                  border: "1px solid var(--liquid-border-focus)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  color: "var(--accent-teal)",
                }}
              >
                <IconComp size={20} />
              </div>

              <h3 style={{ fontSize: "1.0625rem", fontWeight: 600, color: "var(--text-primary)" }}>
                {feat.title}
              </h3>

              <p style={{ fontSize: "0.875rem", color: "var(--text-secondary)", lineHeight: 1.6 }}>
                {feat.description}
              </p>
            </GlassPanel>
          );
        })}
      </div>
    </section>
  );
}
