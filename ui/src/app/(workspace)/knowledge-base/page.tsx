"use client";

import React, { useState } from "react";

export default function KnowledgeBasePage() {
  const [tab, setTab] = useState<"documents" | "faqs">("documents");
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Knowledge Base & Local RAG</h1>
          <p className="text-sm text-[#475569]">
            Self-hosted PDF/DOCX/TXT chunking into pgvector + Bangla/English FAQ management (zero
            external MPS).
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
            Documents (PDF/DOCX)
          </button>
          <button
            type="button"
            onClick={() => setTab("faqs")}
            className={`rounded-md px-3 py-1.5 ${
              tab === "faqs" ? "bg-white text-[#0F766E] shadow-xs" : "text-[#475569]"
            }`}
          >
            FAQs & Suggestions
          </button>
        </div>
      </div>

      <div className="rounded-[10px] border border-dashed border-[#CBD5E1] bg-white p-10 text-center">
        <div className="text-sm font-semibold">
          {tab === "documents"
            ? "Drag & drop PDF, DOCX, or TXT files (max 10 MB)"
            : "Add structured Bangla / English FAQs or approve AI-mined suggestions"}
        </div>
        <p className="mt-1 text-xs text-[#475569]">
          Parsed and embedded locally into tenant-isolated PostgreSQL pgvector.
        </p>
      </div>
    </div>
  );
}
