"use client";

import React, { useCallback, useEffect, useState } from "react";

import { callpilotFetch } from "@/lib/callpilotApi";

interface FAQRow {
  id: number;
  question: string;
  answer: string;
  language: string;
}

export default function KnowledgeBasePage() {
  const [tab, setTab] = useState<"documents" | "faqs">("documents");
  const [faqs, setFaqs] = useState<FAQRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [uploadResult, setUploadResult] = useState<string | null>(null);

  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");

  const loadFaqs = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setFaqs(await callpilotFetch<FAQRow[]>("/api/v1/knowledge-base/faqs"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load FAQs.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (tab === "faqs") loadFaqs();
  }, [tab, loadFaqs]);

  async function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setUploadResult(null);
    const fd = new FormData();
    fd.append("file", file);
    try {
      const res = await callpilotFetch<{ filename: string; chunk_count: number }>(
        "/api/v1/knowledge-base/local-upload",
        { method: "POST", body: fd }
      );
      setUploadResult(`Parsed ${res.filename} locally into ${res.chunk_count} chunks.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    }
  }

  async function handleAddFaq(e: React.FormEvent) {
    e.preventDefault();
    if (!question.trim() || !answer.trim()) return;
    setError(null);
    try {
      await callpilotFetch("/api/v1/knowledge-base/faqs", {
        method: "POST",
        body: JSON.stringify({ question: question.trim(), answer: answer.trim(), language: "bn-BD" }),
      });
      setQuestion("");
      setAnswer("");
      await loadFaqs();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add FAQ.");
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Knowledge Base & Local RAG</h1>
          <p className="text-sm text-[#475569]">
            Self-hosted PDF/DOCX/TXT chunking + Bangla/English FAQ management (zero external MPS).
          </p>
        </div>
        <div className="flex gap-1 rounded-lg bg-[#F1F5F9] p-1 text-xs font-semibold">
          <button
            type="button"
            onClick={() => setTab("documents")}
            className={`rounded-md px-3 py-1.5 ${
              tab === "documents" ? "bg-white text-[#0F766E] shadow-xs" : "text-[#475569]"
            }`}
          >
            Documents (PDF/DOCX/TXT)
          </button>
          <button
            type="button"
            onClick={() => setTab("faqs")}
            className={`rounded-md px-3 py-1.5 ${
              tab === "faqs" ? "bg-white text-[#0F766E] shadow-xs" : "text-[#475569]"
            }`}
          >
            FAQs
          </button>
        </div>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] p-3 text-sm text-[#B91C1C]">
          {error}
        </div>
      )}

      {tab === "documents" ? (
        <div className="space-y-3 rounded-[10px] border border-dashed border-[#CBD5E1] bg-white p-8 text-center">
          <input
            type="file"
            accept=".pdf,.docx,.txt,.md"
            onChange={handleFileChange}
            className="mx-auto block text-sm"
          />
          {uploadResult && (
            <div className="rounded-lg bg-[#DCFCE7] px-3 py-2 text-sm font-medium text-[#15803D]">
              {uploadResult}
            </div>
          )}
        </div>
      ) : (
        <div className="space-y-4">
          <form
            onSubmit={handleAddFaq}
            className="space-y-3 rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-xs"
          >
            <input
              required
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="প্রশ্ন / Question"
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm leading-[1.6]"
            />
            <textarea
              required
              rows={2}
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder="উত্তর / Answer"
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm leading-[1.6]"
            />
            <button
              type="submit"
              className="rounded-lg bg-[#0F766E] px-4 py-2 text-sm font-semibold text-white"
            >
              Add FAQ
            </button>
          </form>

          <div className="rounded-[10px] border border-[#E2E8F0] bg-white shadow-xs">
            {loading ? (
              <div className="p-6 text-sm text-[#475569]">Loading FAQs…</div>
            ) : faqs.length === 0 ? (
              <div className="p-6 text-sm text-[#475569]">No FAQs added yet.</div>
            ) : (
              <ul className="divide-y divide-[#E2E8F0]">
                {faqs.map((f) => (
                  <li key={f.id} className="p-4 leading-[1.6]">
                    <div className="font-semibold text-sm">{f.question}</div>
                    <div className="mt-1 text-sm text-[#475569]">{f.answer}</div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
