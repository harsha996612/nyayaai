"use client";

import React, { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { X, Server, ShieldAlert, Loader2 } from "lucide-react";
import { API_BASE } from "@/lib/api";

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
}

interface BackendHealth {
  status: string;
  providers: {
    selected: string;
    configured: boolean;
    connectivity_checked: boolean;
    reachable: boolean | null;
    model_available: boolean | null;
    model: string | null;
  };
  retrieval: { status: string; corpus_size?: number; default_mode?: string; dense_backend?: string };
}

export default function SettingsModal({ isOpen, onClose }: SettingsModalProps) {
  const [health, setHealth] = useState<BackendHealth | null>(null);
  const [loadError, setLoadError] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    const controller = new AbortController();
    fetch(`${API_BASE}/api/health`, {
      signal: controller.signal,
    })
      .then((response) => {
        if (!response.ok) throw new Error("Backend unavailable");
        return response.json();
      })
      .then((data: BackendHealth) => {
        setHealth(data);
        setLoadError(false);
      })
      .catch((error: unknown) => {
        if (error instanceof Error && error.name === "AbortError") return;
        setLoadError(true);
      });
    return () => controller.abort();
  }, [isOpen]);

  if (!isOpen) return null;

  return (
    <AnimatePresence>
      <div
        style={{
          position: "fixed",
          inset: 0,
          zIndex: 200,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          padding: "24px",
          background: "rgba(0, 0, 0, 0.65)",
          backdropFilter: "blur(20px)",
        }}
        onClick={onClose}
      >
        <motion.div
          initial={{ scale: 0.96, opacity: 0, y: 8 }}
          animate={{ scale: 1, opacity: 1, y: 0 }}
          exit={{ scale: 0.96, opacity: 0, y: 8 }}
          onClick={(event) => event.stopPropagation()}
          style={{ width: "100%", maxWidth: "520px" }}
        >
          <div className="liquid-glass-dock" style={{ padding: "26px", borderRadius: "20px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "24px" }}>
              <div style={{ display: "flex", gap: "12px", alignItems: "center" }}>
                <Server size={20} color="var(--text-primary)" />
                <div>
                  <h3 style={{ fontSize: "1.05rem", fontWeight: 700, color: "var(--text-primary)" }}>Backend configuration</h3>
                  <p style={{ fontSize: "0.78rem", color: "var(--text-tertiary)" }}>Read-only status from the running server</p>
                </div>
              </div>
              <button onClick={onClose} aria-label="Close settings" style={{ background: "none", border: 0, color: "var(--text-secondary)", cursor: "pointer" }}>
                <X size={18} />
              </button>
            </div>

            <div style={{ display: "grid", gap: "12px", marginBottom: "20px" }}>
              <div style={{ padding: "14px", borderRadius: "12px", background: "var(--liquid-glass-1)", border: "1px solid var(--liquid-border)" }}>
                <div style={{ fontSize: "0.72rem", color: "var(--text-tertiary)", marginBottom: "5px" }}>LANGUAGE MODEL</div>
                {health ? (
                  <div style={{ color: "var(--text-primary)", fontWeight: 600 }}>
                    {health.providers.selected} · {health.providers.configured ? "configured" : "missing configuration"}
                    <div style={{ fontSize: "0.72rem", color: "var(--text-tertiary)", fontWeight: 400, marginTop: "4px" }}>
                      {!health.providers.configured
                        ? "Add provider credentials or a model URL in backend/.env."
                        : !health.providers.connectivity_checked
                          ? "Provider connection is configured but not checked here."
                          : !health.providers.reachable
                            ? "Provider is not reachable. Start it and check the backend URL."
                            : health.providers.model_available === false
                              ? `Connected, but model ${health.providers.model} is not installed or listed.`
                              : `Connected${health.providers.model ? ` · ${health.providers.model}` : ""}`}
                    </div>
                  </div>
                ) : loadError ? (
                  <div style={{ color: "var(--text-secondary)" }}>Backend status unavailable</div>
                ) : (
                  <Loader2 size={16} className="anim-spin" />
                )}
              </div>
              <div style={{ padding: "14px", borderRadius: "12px", background: "var(--liquid-glass-1)", border: "1px solid var(--liquid-border)" }}>
                <div style={{ fontSize: "0.72rem", color: "var(--text-tertiary)", marginBottom: "5px" }}>LOCAL RETRIEVAL</div>
                <div style={{ color: "var(--text-primary)", fontWeight: 600 }}>
                  {health ? `${health.retrieval.status}${health.retrieval.corpus_size ? ` · ${health.retrieval.corpus_size} records` : ""}${health.retrieval.default_mode ? ` · ${health.retrieval.default_mode}` : ""}${health.retrieval.dense_backend ? ` · ${health.retrieval.dense_backend}` : ""}` : "Status unavailable"}
                </div>
              </div>
            </div>

            <div style={{ display: "flex", gap: "10px", padding: "13px", borderRadius: "12px", background: "var(--liquid-glass-1)", border: "1px solid var(--liquid-border)", color: "var(--text-secondary)", fontSize: "0.78rem", lineHeight: 1.5 }}>
              <ShieldAlert size={18} style={{ flexShrink: 0 }} />
              <span>Model selection and server settings are controlled by backend environment variables. This prototype does not provide federated processing, configurable privacy controls, or model training from feedback.</span>
            </div>
            <div style={{ display: "flex", justifyContent: "flex-end", marginTop: "20px" }}>
              <button onClick={onClose} className="btn-liquid-primary" style={{ fontSize: "0.875rem", padding: "9px 22px" }}>Close</button>
            </div>
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );
}
