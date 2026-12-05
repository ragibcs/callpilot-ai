"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";

import { callpilotFetch } from "@/lib/callpilotApi";

interface KBDocument {
  id: number;
  filename: string;
  size_bytes?: number;
  language?: string;
  chunk_count?: number;
  status: string;
  agent_count?: number;
}

interface KBFaq {
  id: number;
  question: string;
  answer: string;
  language?: string;
}

interface KBSuggestion {
  id: number;
  question: string;
  suggested_answer: string;
  status?: string;
}

function formatSize(bytes?: number): string {
  if (!bytes) return "—";
  if (bytes >= 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

export default function KnowledgeBasePage() {
  const [tab, setTab] = useState<"documents" | "faqs" | "suggestions">("documents");
  const [docs, setDocs] = useState<KBDocument[]>([]);
  const [faqs, setFaqs] = useState<KBFaq[]>([]);
  const [suggestions, setSuggestions] = useState<KBSuggestion[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [newQ, setNewQ] = useState("");
  const [newA, setNewA] = useState("");
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [dRes, fRes, sRes] = await Promise.allSettled([
        callpilotFetch<KBDocument[] | { items?: KBDocument[] }>("/api/v1/knowledge-base/documents"),
        callpilotFetch<KBFaq[] | { items?: KBFaq[] }>("/api/v1/knowledge-base/faqs"),
        callpilotFetch<KBSuggestion[] | { items?: KBSuggestion[] }>(
          "/api/v1/knowledge-base/suggestions"
        ),
      ]);
      if (dRes.status === "fulfilled") {
        setDocs(Array.isArray(dRes.value) ? dRes.value : dRes.value.items ?? []);
      }
      if (fRes.status === "fulfilled") {
        setFaqs(Array.isArray(fRes.value) ? fRes.value : fRes.value.items ?? []);
      }
      if (sRes.status === "fulfilled") {
        setSuggestions(Array.isArray(sRes.value) ? sRes.value : sRes.value.items ?? []);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load Knowledge Base");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  async function handleFileUpload(file: File) {
    setUploading(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("file", file);
      await callpilotFetch("/api/v1/knowledge-base/local-upload", {
        method: "POST",
        body: form,
      });
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  }

  async function handleAddFaq(e: React.FormEvent) {
    e.preventDefault();
    if (!newQ.trim() || !newA.trim()) return;
    try {
      await callpilotFetch("/api/v1/knowledge-base/faqs", {
        method: "POST",
        body: JSON.stringify({ question: newQ.trim(), answer: newA.trim(), language: "bn" }),
      });
      setNewQ("");
      setNewA("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save FAQ");
    }
  }

  async function handleApproveSuggestion(id: number) {
    try {
      await callpilotFetch(`/api/v1/knowledge-base/suggestions/${id}/approve`, {
        method: "POST",
      });
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to approve suggestion");
    }
  }

  return (
    <div className="space-y-4">
      {/* Header — matches KnowledgeBase.dc.html */}
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-[24px] leading-[32px] font-semibold tracking-[-0.01em]">
          Knowledge Base
        </h1>
        <div className="flex-1" />
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.docx,.txt"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) void handleFileUpload(f);
          }}
        />
        <button
          type="button"
          disabled={uploading}
          onClick={() => fileInputRef.current?.click()}
          className="rounded-lg bg-[#0F766E] px-4 py-2 text-sm font-semibold text-white hover:bg-[#115E59] disabled:opacity-60"
        >
          {uploading ? "Uploading…" : "Upload"}
        </button>
      </div>

      {/* Tabs — matches KnowledgeBase.dc.html */}
      <div className="flex flex-wrap gap-1.5">
        <button
          type="button"
          onClick={() => setTab("documents")}
          className={`rounded-full px-3 py-1 text-xs font-semibold ${
            tab === "documents"
              ? "bg-[#E0F2FE] text-[#0369A1]"
              : "bg-[#F1F5F9] text-[#334155]"
          }`}
        >
          Documents
        </button>
        <button
          type="button"
          onClick={() => setTab("faqs")}
          className={`rounded-full px-3 py-1 text-xs font-semibold ${
            tab === "faqs" ? "bg-[#E0F2FE] text-[#0369A1]" : "bg-[#F1F5F9] text-[#334155]"
          }`}
        >
          FAQs ({faqs.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("suggestions")}
          className={`rounded-full px-3 py-1 text-xs font-semibold ${
            tab === "suggestions"
              ? "bg-[#E0F2FE] text-[#0369A1]"
              : "bg-[#F1F5F9] text-[#334155]"
          }`}
        >
          AI suggestions ({suggestions.length})
        </button>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] p-3 text-sm text-[#B91C1C]">
          {error}
        </div>
      )}

      {tab === "documents" && (
        <>
          <div
            onClick={() => fileInputRef.current?.click()}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              const f = e.dataTransfer.files?.[0];
              if (f) void handleFileUpload(f);
            }}
            className="cursor-pointer rounded-[10px] border-2 border-dashed border-[#94A3B8] bg-white p-5 text-center text-sm text-[#475569] hover:border-[#0F766E]"
          >
            Drop PDF, DOCX or TXT · max 10 MB
          </div>

          <div className="overflow-hidden rounded-[10px] border border-[#E2E8F0] bg-white shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
            {loading ? (
              <div className="p-6 text-sm text-[#475569]">Loading documents…</div>
            ) : docs.length === 0 ? (
              <div className="p-8 text-center text-sm text-[#475569]">
                No documents uploaded yet. Upload Bangla or English PDFs/DOCX/TXT for pgvector RAG.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-sm">
                  <thead>
                    <tr className="bg-[#F1F5F9] text-left text-xs font-semibold text-[#475569]">
                      <th className="px-3 py-2">File</th>
                      <th className="px-3 py-2">Size</th>
                      <th className="px-3 py-2">Language</th>
                      <th className="px-3 py-2">Chunks</th>
                      <th className="px-3 py-2">Status</th>
                      <th className="px-3 py-2">Agents</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E2E8F0]">
                    {docs.map((d) => (
                      <tr key={d.id} className="hover:bg-[#F8FAFC]">
                        <td className="px-3 py-2.5 font-medium">{d.filename}</td>
                        <td className="px-3 py-2.5">{formatSize(d.size_bytes)}</td>
                        <td className="px-3 py-2.5">{d.language || "—"}</td>
                        <td className="px-3 py-2.5 font-mono text-[13px]">
                          {d.chunk_count ?? "—"}
                        </td>
                        <td className="px-3 py-2.5">
                          <span
                            className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                              d.status === "ready" || d.status === "Ready"
                                ? "bg-[#DCFCE7] text-[#15803D]"
                                : d.status.toLowerCase().includes("fail")
                                ? "bg-[#FEE2E2] text-[#B91C1C]"
                                : "bg-[#E0F2FE] text-[#0369A1]"
                            }`}
                          >
                            {d.status}
                          </span>
                        </td>
                        <td className="px-3 py-2.5">{d.agent_count ?? 0}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}

      {tab === "faqs" && (
        <div className="space-y-4">
          <form
            onSubmit={handleAddFaq}
            className="grid gap-3 rounded-[10px] border border-[#E2E8F0] bg-white p-4 sm:grid-cols-3"
          >
            <input
              value={newQ}
              onChange={(e) => setNewQ(e.target.value)}
              placeholder="Question (Bangla or English)"
              className="rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
            />
            <input
              value={newA}
              onChange={(e) => setNewA(e.target.value)}
              placeholder="Approved Answer"
              className="rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="rounded-lg bg-[#0F766E] px-4 py-2 text-sm font-semibold text-white hover:bg-[#115E59]"
            >
              Add FAQ
            </button>
          </form>

          <div className="divide-y divide-[#E2E8F0] rounded-[10px] border border-[#E2E8F0] bg-white">
            {faqs.length === 0 ? (
              <div className="p-8 text-center text-sm text-[#475569]">No FAQs added yet.</div>
            ) : (
              faqs.map((f) => (
                <div key={f.id} className="p-4">
                  <div className="font-semibold [font-family:var(--font-hind-siliguri),sans-serif]">
                    {f.question}
                  </div>
                  <p className="mt-1 text-sm text-[#475569] [font-family:var(--font-hind-siliguri),sans-serif]">
                    {f.answer}
                  </p>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {tab === "suggestions" && (
        <div className="divide-y divide-[#E2E8F0] rounded-[10px] border border-[#E2E8F0] bg-white">
          {suggestions.length === 0 ? (
            <div className="p-8 text-center text-sm text-[#475569]">
              No pending AI FAQ suggestions yet. Unanswered caller questions will appear here for review.
            </div>
          ) : (
            suggestions.map((s) => (
              <div key={s.id} className="flex flex-wrap items-center justify-between gap-3 p-4">
                <div>
                  <div className="font-semibold">{s.question}</div>
                  <div className="text-sm text-[#475569]">{s.suggested_answer}</div>
                </div>
                <button
                  type="button"
                  onClick={() => void handleApproveSuggestion(s.id)}
                  className="rounded-lg bg-[#0F766E] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#115E59]"
                >
                  Approve to FAQ
                </button>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
