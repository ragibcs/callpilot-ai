"use client";

import React, { useEffect, useMemo, useState } from "react";

import { callpilotFetch } from "@/lib/callpilotApi";

interface CallRow {
  id: number;
  call_uuid: string;
  direction: string;
  handler_type: string;
  caller_e164: string;
  duration_seconds: number;
  started_at?: string;
  ai_summary?: string;
  sentiment?: string;
  outcome?: string;
  retention_until: string;
  recording_url?: string;
  transcript?: Array<{ time?: string; speaker?: string; text: string }>;
}

const WAVEFORM_BARS = [
  10, 24, 38, 20, 44, 30, 16, 40, 52, 26, 14, 34, 46, 22, 12, 30, 48, 36, 18, 42,
  28, 12, 38, 50, 24, 16, 32, 44, 20, 10, 36, 46, 26, 14, 40, 30, 18, 48, 34, 12,
  28, 42, 22, 16, 36, 26, 10, 20, 32, 14, 24, 12,
];

function formatDuration(sec?: number): string {
  const total = Math.max(0, Math.round(sec ?? 0));
  const m = Math.floor(total / 60)
    .toString()
    .padStart(2, "0");
  const s = (total % 60).toString().padStart(2, "0");
  return `${m}:${s}`;
}

function formatDhakaTime(iso?: string): string {
  if (!iso) return "—";
  try {
    return new Intl.DateTimeFormat("en-GB", {
      timeZone: "Asia/Dhaka",
      day: "2-digit",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export default function CallHistoryPage() {
  const [calls, setCalls] = useState<CallRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<CallRow | null>(null);

  const [search, setSearch] = useState("");
  const [handlerFilter, setHandlerFilter] = useState<string>("ALL");
  const [sentimentFilter, setSentimentFilter] = useState<string>("ALL");
  const [dateWindow, setDateWindow] = useState<"7D" | "30D" | "ALL">("7D");
  const [playbackSpeed, setPlaybackSpeed] = useState<"1x" | "1.5x" | "2x">("1x");
  const [isPlaying, setIsPlaying] = useState(false);

  useEffect(() => {
    let active = true;
    callpilotFetch<CallRow[] | { items?: CallRow[] }>("/api/v1/calls")
      .then((data) => {
        if (!active) return;
        const list = Array.isArray(data) ? data : data.items ?? [];
        setCalls(list);
      })
      .catch(
        (err) =>
          active &&
          setError(err instanceof Error ? err.message : "Failed to load calls.")
      )
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setSelected(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return calls.filter((c) => {
      if (q) {
        const hay = `${c.caller_e164} ${c.call_uuid} ${c.ai_summary || ""}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      if (handlerFilter !== "ALL" && (c.handler_type || "").toUpperCase() !== handlerFilter) {
        return false;
      }
      if (
        sentimentFilter !== "ALL" &&
        (c.sentiment || "").toLowerCase() !== sentimentFilter.toLowerCase()
      ) {
        return false;
      }
      return true;
    });
  }, [calls, search, handlerFilter, sentimentFilter]);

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
    <div className="relative flex min-h-[calc(100vh-110px)] gap-4">
      {/* Main table pane */}
      <div className="flex min-w-0 flex-1 flex-col gap-4">
        <h1 className="text-[24px] leading-[32px] font-semibold tracking-[-0.01em]">
          Call History
        </h1>

        {/* Filter bar — matches CallHistory.dc.html */}
        <div className="flex flex-wrap items-center gap-2.5">
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Phone, transcript, CDR ID"
            className="min-w-[220px] flex-1 rounded-lg border border-[#E2E8F0] bg-[#F1F5F9] px-3 py-1.5 text-sm text-[#0F172A] outline-none focus:border-[#0F766E] focus:bg-white"
          />
          <button
            type="button"
            onClick={() =>
              setDateWindow((d) => (d === "7D" ? "30D" : d === "30D" ? "ALL" : "7D"))
            }
            className="rounded-full bg-[#F1F5F9] px-3 py-1 text-xs font-semibold text-[#334155] hover:bg-[#E2E8F0]"
          >
            {dateWindow === "7D"
              ? "Last 7 days"
              : dateWindow === "30D"
              ? "Last 30 days"
              : "All dates"}
          </button>
          <select
            aria-label="Filter by handler"
            value={handlerFilter}
            onChange={(e) => setHandlerFilter(e.target.value)}
            className="rounded-full bg-[#F1F5F9] px-3 py-1 text-xs font-semibold text-[#334155] outline-none"
          >
            <option value="ALL">All handlers</option>
            <option value="AI">AI</option>
            <option value="HUMAN">Human</option>
            <option value="AI_TO_HUMAN">AI → Human</option>
          </select>
          <select
            aria-label="Filter by sentiment"
            value={sentimentFilter}
            onChange={(e) => setSentimentFilter(e.target.value)}
            className="rounded-full bg-[#F1F5F9] px-3 py-1 text-xs font-semibold text-[#334155] outline-none"
          >
            <option value="ALL">All sentiment</option>
            <option value="positive">Positive</option>
            <option value="neutral">Neutral</option>
            <option value="negative">Negative</option>
          </select>
          <button
            type="button"
            onClick={handleExportCsv}
            className="rounded-lg border border-[#CBD5E1] bg-white px-3.5 py-1.5 text-sm font-semibold text-[#0F172A] hover:bg-[#F8FAFC]"
          >
            Export BTRC CDR
          </button>
        </div>

        {error && (
          <div
            role="alert"
            className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] p-3 text-sm text-[#B91C1C]"
          >
            {error}
          </div>
        )}

        <div className="overflow-hidden rounded-[10px] border border-[#E2E8F0] bg-white shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          {loading ? (
            <div className="p-6 text-sm text-[#475569]">Loading call history…</div>
          ) : filtered.length === 0 ? (
            <div className="p-8 text-center text-sm text-[#475569]">
              No matching calls found. Completed calls archive here with ≥180-day BTRC retention.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-sm">
                <thead>
                  <tr className="bg-[#F1F5F9] text-left text-xs font-semibold text-[#475569]">
                    <th className="px-3 py-2">Time (Asia/Dhaka)</th>
                    <th className="px-3 py-2">Caller</th>
                    <th className="px-3 py-2">Handler</th>
                    <th className="px-3 py-2">Duration</th>
                    <th className="px-3 py-2">Sentiment</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E2E8F0]">
                  {filtered.map((call) => {
                    const isSelected = selected?.id === call.id;
                    return (
                      <tr
                        key={call.id}
                        onClick={() => {
                          setSelected(call);
                          setIsPlaying(false);
                        }}
                        className={`cursor-pointer transition ${
                          isSelected ? "bg-[#F0FDFA]" : "hover:bg-[#F8FAFC]"
                        }`}
                      >
                        <td className="px-3 py-2.5 text-[#334155]">
                          {formatDhakaTime(call.started_at)}
                        </td>
                        <td className="px-3 py-2.5 font-mono text-[13px]">
                          {call.caller_e164}
                        </td>
                        <td className="px-3 py-2.5">
                          <span
                            className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                              call.handler_type === "HUMAN"
                                ? "bg-[#DCFCE7] text-[#15803D]"
                                : "bg-[#EEF2FF] text-[#4F46E5]"
                            }`}
                          >
                            {call.handler_type === "AI_TO_HUMAN"
                              ? "AI → Human"
                              : call.handler_type || "AI"}
                          </span>
                        </td>
                        <td className="px-3 py-2.5 font-mono text-[13px]">
                          {formatDuration(call.duration_seconds)}
                        </td>
                        <td className="px-3 py-2.5">
                          <span
                            className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${
                              call.sentiment === "negative"
                                ? "bg-[#FEE2E2] text-[#B91C1C]"
                                : call.sentiment === "neutral"
                                ? "bg-[#FEF3C7] text-[#B45309]"
                                : "bg-[#DCFCE7] text-[#15803D]"
                            }`}
                          >
                            {call.sentiment || "Positive"}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {/* Right Slide-Over Call Detail Drawer (520px) — matches CallHistory.dc.html */}
      {selected && (
        <aside className="flex w-full max-w-[520px] flex-none flex-col gap-3 rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[-8px_0_24px_rgba(15,23,42,0.12)]">
          <div className="flex items-center justify-between">
            <h2 className="text-[15px] font-semibold">Call detail</h2>
            <button
              type="button"
              onClick={() => setSelected(null)}
              className="rounded-full bg-[#F1F5F9] px-2.5 py-0.5 text-xs font-semibold text-[#334155] hover:bg-[#E2E8F0]"
            >
              Esc
            </button>
          </div>

          <div className="font-mono text-[13px] text-[#475569]">
            CDR {selected.call_uuid.slice(0, 9)} · {selected.caller_e164}
          </div>

          {/* Audio Waveform Player */}
          <div className="rounded-[10px] border border-[#E2E8F0] p-3">
            <svg viewBox="0 0 420 56" className="h-14 w-full" role="img" aria-label="Waveform">
              <g fill="#0F766E">
                {WAVEFORM_BARS.map((h, i) => (
                  <rect
                    key={i}
                    x={i * 8}
                    y={Math.round((56 - h) / 2)}
                    width="4"
                    height={h}
                    rx="2"
                  />
                ))}
              </g>
            </svg>
            <div className="mt-2 flex items-center gap-2.5">
              <button
                type="button"
                onClick={() => setIsPlaying((p) => !p)}
                className="rounded-lg bg-[#0F766E] px-3.5 py-1.5 text-sm font-semibold text-white hover:bg-[#115E59]"
              >
                {isPlaying ? "Pause" : "Play"}
              </button>
              <span className="font-mono text-[13px]">
                00:00 / {formatDuration(selected.duration_seconds)}
              </span>
              <div className="flex-1" />
              {(["1x", "1.5x", "2x"] as const).map((sp) => (
                <button
                  key={sp}
                  type="button"
                  onClick={() => setPlaybackSpeed(sp)}
                  className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                    playbackSpeed === sp
                      ? "bg-[#E0F2FE] text-[#0369A1]"
                      : "bg-[#F1F5F9] text-[#334155]"
                  }`}
                >
                  {sp}
                </button>
              ))}
            </div>
          </div>

          {/* AI Intelligence Card */}
          <div className="rounded-[10px] border border-[#C7D2FE] bg-[#EEF2FF] p-3.5">
            <div className="mb-1 text-[15px] font-semibold text-[#4F46E5]">
              AI intelligence
            </div>
            <p className="text-sm text-[#0F172A]">
              {selected.ai_summary || "Post-call AI summary will appear here once processed."}
            </p>
            <div className="mt-2 flex flex-wrap gap-1.5">
              <span
                className={`rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${
                  selected.sentiment === "negative"
                    ? "bg-[#FEE2E2] text-[#B91C1C]"
                    : selected.sentiment === "neutral"
                    ? "bg-[#FEF3C7] text-[#B45309]"
                    : "bg-[#DCFCE7] text-[#15803D]"
                }`}
              >
                {selected.sentiment || "Positive"}
              </span>
              <span className="rounded-full bg-[#E0F2FE] px-2.5 py-0.5 text-xs font-semibold text-[#0369A1]">
                {selected.outcome || "Completed"}
              </span>
              <span className="rounded-full bg-white px-2.5 py-0.5 font-mono text-[11px] font-semibold text-[#475569]">
                Retain until {selected.retention_until?.slice(0, 10) || "≥180d"}
              </span>
            </div>
          </div>

          {/* Bilingual Transcript */}
          <div className="flex-1 space-y-2 overflow-y-auto rounded-[10px] border border-[#E2E8F0] p-3.5 text-sm leading-[24px] [font-family:var(--font-hind-siliguri),var(--font-inter),sans-serif]">
            {selected.transcript && selected.transcript.length > 0 ? (
              selected.transcript.map((t, idx) => (
                <div key={idx}>
                  <span className="block text-[11px] font-semibold text-[#475569]">
                    {t.time || "00:00"} · {t.speaker || "Speaker"}
                  </span>
                  {t.text}
                </div>
              ))
            ) : (
              <div className="text-xs text-[#475569]">
                No transcript segments stored for this call yet.
              </div>
            )}
          </div>
        </aside>
      )}
    </div>
  );
}
