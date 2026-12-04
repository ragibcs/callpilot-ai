"use client";

import React, { useEffect, useState } from "react";

import { callpilotFetch } from "@/lib/callpilotApi";

interface CallRow {
  id: number;
  call_uuid: string;
  direction: string;
  handler_type: string;
  caller_e164: string;
  duration_seconds: number;
  ai_summary?: string;
  sentiment?: string;
  outcome?: string;
  retention_until: string;
}

export default function CallHistoryPage() {
  const [calls, setCalls] = useState<CallRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<CallRow | null>(null);

  useEffect(() => {
    let active = true;
    callpilotFetch<CallRow[]>("/api/v1/calls")
      .then((data) => active && setCalls(data))
      .catch((err) => active && setError(err instanceof Error ? err.message : "Failed to load calls."))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  async function handleExportCsv() {
    try {
      const csvText = await callpilotFetch<string>("/api/v1/calls/export/btrc-csv");
      const blob = new Blob([csvText], { type: "text/csv;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "callpilot-btrc-cdr.csv";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Export failed.");
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Call History & Intelligence</h1>
          <p className="text-sm text-[#475569]">
            Audited recordings (180-day+ BTRC retention lock), Bangla/English transcripts, and AI
            summaries.
          </p>
        </div>
        <button
          type="button"
          onClick={handleExportCsv}
          className="rounded-lg bg-[#0F766E] px-4 py-2 text-sm font-semibold text-white hover:bg-[#115E59]"
        >
          Export BTRC CDR CSV
        </button>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] p-3 text-sm text-[#B91C1C]">
          {error}
        </div>
      )}

      <div className="rounded-[10px] border border-[#E2E8F0] bg-white shadow-xs">
        {loading ? (
          <div className="p-6 text-sm text-[#475569]">Loading call history…</div>
        ) : calls.length === 0 ? (
          <div className="p-8 text-center text-sm text-[#475569]">
            No completed calls yet. Completed calls archive here with ≥180-day BTRC retention.
          </div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="bg-[#F1F5F9] text-xs font-semibold text-[#475569]">
              <tr>
                <th className="px-4 py-2">Caller</th>
                <th className="px-4 py-2">Handler</th>
                <th className="px-4 py-2">Duration</th>
                <th className="px-4 py-2">Sentiment</th>
                <th className="px-4 py-2">Outcome</th>
                <th className="px-4 py-2">Inspect</th>
              </tr>
            </thead>
            <tbody>
              {calls.map((c) => (
                <tr key={c.id} className="border-t border-[#E2E8F0]">
                  <td className="px-4 py-2.5 font-mono text-xs">{c.caller_e164}</td>
                  <td className="px-4 py-2.5">{c.handler_type}</td>
                  <td className="px-4 py-2.5 font-mono text-xs">{c.duration_seconds}s</td>
                  <td className="px-4 py-2.5">{c.sentiment || "neutral"}</td>
                  <td className="px-4 py-2.5">{c.outcome || "resolved"}</td>
                  <td className="px-4 py-2.5">
                    <button
                      type="button"
                      onClick={() => setSelected(c)}
                      className="text-xs font-semibold text-[#0F766E] hover:underline"
                    >
                      Details
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {selected && (
        <div className="rounded-[10px] border border-[#C7D2FE] bg-[#EEF2FF]/50 p-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#4F46E5]">
              AI Intelligence — {selected.caller_e164}
            </h2>
            <button
              type="button"
              onClick={() => setSelected(null)}
              className="text-xs font-semibold text-[#475569]"
            >
              Close
            </button>
          </div>
          <p className="mt-2 text-sm leading-[1.6] text-[#0F172A]">
            {selected.ai_summary || "No summary available."}
          </p>
        </div>
      )}
    </div>
  );
}
