"use client";

import Link from "next/link";
import React, { useCallback, useEffect, useState } from "react";

import { callpilotFetch } from "@/lib/callpilotApi";

interface OverviewMetrics {
  total_calls?: number;
  ai_resolved_calls?: number;
  ai_resolution_rate?: number;
  human_handled_calls?: number;
  missed_calls?: number;
  active_calls?: number;
  minutes_used?: number;
  minutes_limit?: number;
}

interface RecentCallRow {
  id: number | string;
  call_uuid?: string;
  caller_e164?: string;
  callee_e164?: string;
  handler_type?: string;
  agent_name?: string | null;
  duration_seconds?: number;
  outcome?: string;
  sentiment?: string;
  status?: string;
}

function formatDuration(sec?: number): string {
  const total = Math.max(0, Math.round(sec ?? 0));
  const m = Math.floor(total / 60)
    .toString()
    .padStart(2, "0");
  const s = (total % 60).toString().padStart(2, "0");
  return `${m}:${s}`;
}

export default function CallPilotDashboardPage() {
  const [range, setRange] = useState<"Today" | "7D" | "30D">("Today");
  const [metrics, setMetrics] = useState<OverviewMetrics | null>(null);
  const [recentCalls, setRecentCalls] = useState<RecentCallRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [overviewRes, callsRes] = await Promise.allSettled([
        callpilotFetch<OverviewMetrics>(`/api/v1/analytics/overview?range=${range.toLowerCase()}`),
        callpilotFetch<{ items?: RecentCallRow[] } | RecentCallRow[]>("/api/v1/calls?limit=6"),
      ]);
      if (overviewRes.status === "fulfilled") {
        setMetrics(overviewRes.value);
      } else {
        setError(
          overviewRes.reason instanceof Error
            ? overviewRes.reason.message
            : "Failed to load overview metrics"
        );
      }
      if (callsRes.status === "fulfilled") {
        const val = callsRes.value;
        setRecentCalls(Array.isArray(val) ? val.slice(0, 5) : (val.items ?? []).slice(0, 5));
      }
    } finally {
      setLoading(false);
    }
  }, [range]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const totalCalls = metrics?.total_calls ?? 0;
  const aiPct =
    metrics?.ai_resolution_rate !== undefined
      ? Math.round(metrics.ai_resolution_rate * (metrics.ai_resolution_rate <= 1 ? 100 : 1))
      : totalCalls > 0
      ? Math.round(((metrics?.ai_resolved_calls ?? 0) / totalCalls) * 100)
      : 0;
  const humanHandled = metrics?.human_handled_calls ?? 0;
  const missedCalls = metrics?.missed_calls ?? 0;
  const activeNow = metrics?.active_calls ?? 0;
  const minutesPct =
    metrics?.minutes_limit && metrics.minutes_limit > 0
      ? Math.min(100, Math.round(((metrics.minutes_used ?? 0) / metrics.minutes_limit) * 100))
      : 0;

  const humanPct = totalCalls > 0 ? Math.round((humanHandled / totalCalls) * 100) : 0;
  const abandonedPct = Math.max(0, 100 - aiPct - humanPct);

  const donutAi = totalCalls > 0 ? aiPct : 68;
  const donutHuman = totalCalls > 0 ? humanPct : 25;
  const donutAbandoned = totalCalls > 0 ? abandonedPct : 7;

  return (
    <div className="space-y-4">
      {/* Header Row — matches Main.dc.html */}
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-[24px] leading-[32px] font-semibold tracking-[-0.01em] text-[#0F172A]">
          Dashboard
        </h1>
        <div className="flex-1" />
        <div className="flex items-center gap-1.5">
          {(["Today", "7D", "30D"] as const).map((r) => (
            <button
              key={r}
              type="button"
              onClick={() => setRange(r)}
              className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
                range === r
                  ? "bg-[#E0F2FE] text-[#0369A1]"
                  : "bg-[#F1F5F9] text-[#334155] hover:bg-[#E2E8F0]"
              }`}
            >
              {r}
            </button>
          ))}
        </div>
        <Link
          href="/agents"
          className="rounded-lg bg-[#0F766E] px-3.5 py-2 text-sm font-semibold text-white hover:bg-[#115E59]"
        >
          Create AI Agent
        </Link>
      </div>

      {error && (
        <div
          role="alert"
          className="flex items-center justify-between rounded-[10px] border border-amber-300 bg-amber-50 px-4 py-2.5 text-sm text-amber-950"
        >
          <span>{error}</span>
          <button type="button" onClick={() => void loadData()} className="font-semibold underline">
            Retry
          </button>
        </div>
      )}

      {/* 6 KPI Cards — matches Main.dc.html */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <div className="text-xs font-medium text-[#475569]">Total Calls</div>
          <div className="mt-1 text-[28px] leading-[34px] font-bold tabular-nums text-[#0F172A]">
            {loading ? "—" : totalCalls.toLocaleString()}
          </div>
        </div>
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <div className="text-xs font-medium text-[#475569]">AI-Resolved</div>
          <div className="mt-1 text-[28px] leading-[34px] font-bold tabular-nums text-[#4F46E5]">
            {loading ? "—" : `${aiPct}%`}
          </div>
        </div>
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <div className="text-xs font-medium text-[#475569]">Human-Handled</div>
          <div className="mt-1 text-[28px] leading-[34px] font-bold tabular-nums text-[#0F172A]">
            {loading ? "—" : humanHandled.toLocaleString()}
          </div>
        </div>
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <div className="text-xs font-medium text-[#475569]">Missed / Abandoned</div>
          <div className="mt-1 text-[28px] leading-[34px] font-bold tabular-nums text-[#B91C1C]">
            {loading ? "—" : missedCalls.toLocaleString()}
          </div>
        </div>
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <div className="text-xs font-medium text-[#475569]">Active Now</div>
          <div className="mt-1 text-[28px] leading-[34px] font-bold tabular-nums text-[#15803D]">
            {loading ? "—" : activeNow}
          </div>
        </div>
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <div className="text-xs font-medium text-[#475569]">Minutes vs Plan</div>
          <div className="mt-1 text-[28px] leading-[34px] font-bold tabular-nums text-[#0F172A]">
            {loading ? "—" : `${minutesPct}%`}
          </div>
          <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-[#E2E8F0]">
            <div className="h-full bg-[#0F766E]" style={{ width: `${minutesPct}%` }} />
          </div>
        </div>
      </div>

      {/* Middle Row: Call volume (2fr) + Live activity (1fr) */}
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)] lg:col-span-2">
          <div className="mb-2.5 flex items-center gap-2 text-[15px] font-semibold">
            <span>Call volume</span>
            <span className="rounded-full bg-[#EEF2FF] px-2.5 py-0.5 text-xs font-semibold text-[#4F46E5]">
              AI
            </span>
            <span className="rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-xs font-semibold text-[#15803D]">
              Human
            </span>
          </div>
          <svg
            viewBox="0 0 560 170"
            className="h-[170px] w-full"
            role="img"
            aria-label="AI vs human call volume"
          >
            <g stroke="#E2E8F0">
              <path d="M0 40H560M0 90H560M0 140H560" />
            </g>
            <path
              d="M0 150L70 120L140 100L210 80L280 70L350 50L420 62L490 40L560 34V160H0Z"
              fill="#4F46E5"
              fillOpacity="0.15"
              stroke="#4F46E5"
              strokeWidth="2"
            />
            <path
              d="M0 155L70 148L140 140L210 132L280 128L350 118L420 120L490 110L560 108V160H0Z"
              fill="#0F766E"
              fillOpacity="0.2"
              stroke="#0F766E"
              strokeWidth="2"
            />
          </svg>
        </div>

        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <div className="mb-2.5 flex items-center justify-between text-[15px] font-semibold">
            <span>Live activity</span>
            <Link href="/contact-center" className="text-xs font-semibold text-[#0F766E] hover:underline">
              Open queue
            </Link>
          </div>
          <div className="divide-y divide-[#E2E8F0] text-sm">
            {recentCalls.length > 0 ? (
              recentCalls.slice(0, 4).map((c) => (
                <div key={c.id} className="flex items-center gap-2 py-2">
                  <span className="rounded-full bg-[#E0F2FE] px-2 py-0.5 text-xs font-semibold text-[#0369A1]">
                    {c.handler_type || "Call"}
                  </span>
                  <span className="truncate font-mono text-xs">
                    {c.caller_e164 || c.callee_e164 || "Unknown"} · {formatDuration(c.duration_seconds)}
                  </span>
                </div>
              ))
            ) : (
              <>
                <div className="flex items-center gap-2 py-2">
                  <span className="rounded-full bg-[#E0F2FE] px-2 py-0.5 text-xs font-semibold text-[#0369A1]">
                    Ready
                  </span>
                  <span className="text-xs text-[#475569]">
                    Configure a Bangladesh IPTSP trunk in{" "}
                    <Link href="/settings/telephony" className="font-semibold text-[#0F766E] underline">
                      Telephony
                    </Link>
                  </span>
                </div>
                <div className="flex items-center gap-2 py-2">
                  <span className="rounded-full bg-[#EEF2FF] px-2 py-0.5 text-xs font-semibold text-[#4F46E5]">
                    AI Agent
                  </span>
                  <span className="text-xs text-[#475569]">
                    Build a Bangla/English voice agent in{" "}
                    <Link href="/agents" className="font-semibold text-[#0F766E] underline">
                      Agent Studio
                    </Link>
                  </span>
                </div>
                <div className="flex items-center gap-2 py-2">
                  <span className="rounded-full bg-[#DCFCE7] px-2 py-0.5 text-xs font-semibold text-[#15803D]">
                    KB
                  </span>
                  <span className="text-xs text-[#475569]">
                    Upload PDFs or FAQs in{" "}
                    <Link href="/knowledge-base" className="font-semibold text-[#0F766E] underline">
                      Knowledge Base
                    </Link>
                  </span>
                </div>
                <div className="flex items-center gap-2 py-2">
                  <span className="rounded-full bg-[#FEF3C7] px-2 py-0.5 text-xs font-semibold text-[#B45309]">
                    Softphone
                  </span>
                  <span className="text-xs text-[#475569]">
                    Answer live escalations in{" "}
                    <Link href="/contact-center" className="font-semibold text-[#0F766E] underline">
                      Contact Center
                    </Link>
                  </span>
                </div>
              </>
            )}
          </div>
        </div>
      </div>

      {/* Bottom Row: Outcomes & sentiment (1fr) + Recent calls (1.4fr) */}
      <div className="grid gap-4 lg:grid-cols-12">
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)] lg:col-span-5">
          <div className="mb-3 text-[15px] font-semibold">Outcomes &amp; sentiment</div>
          <div className="flex items-center gap-6">
            <svg viewBox="0 0 42 42" width="130" height="130" role="img" aria-label="Outcomes donut">
              <circle cx="21" cy="21" r="15.9" fill="none" stroke="#E2E8F0" strokeWidth="6" />
              <circle
                cx="21"
                cy="21"
                r="15.9"
                fill="none"
                stroke="#4F46E5"
                strokeWidth="6"
                strokeDasharray={`${donutAi} ${100 - donutAi}`}
                transform="rotate(-90 21 21)"
              />
              <circle
                cx="21"
                cy="21"
                r="15.9"
                fill="none"
                stroke="#0F766E"
                strokeWidth="6"
                strokeDasharray={`${donutHuman} ${100 - donutHuman}`}
                strokeDashoffset={-donutAi}
                transform="rotate(-90 21 21)"
              />
              <circle
                cx="21"
                cy="21"
                r="15.9"
                fill="none"
                stroke="#B91C1C"
                strokeWidth="6"
                strokeDasharray={`${donutAbandoned} ${100 - donutAbandoned}`}
                strokeDashoffset={-(donutAi + donutHuman)}
                transform="rotate(-90 21 21)"
              />
            </svg>
            <div className="flex flex-col gap-2.5">
              <span className="inline-flex items-center gap-2 rounded-full bg-[#EEF2FF] px-3 py-1 text-xs font-semibold text-[#4F46E5]">
                AI resolved ({donutAi}%)
              </span>
              <span className="inline-flex items-center gap-2 rounded-full bg-[#DCFCE7] px-3 py-1 text-xs font-semibold text-[#15803D]">
                Human resolved ({donutHuman}%)
              </span>
              <span className="inline-flex items-center gap-2 rounded-full bg-[#FEE2E2] px-3 py-1 text-xs font-semibold text-[#B91C1C]">
                Abandoned ({donutAbandoned}%)
              </span>
            </div>
          </div>
        </div>

        <div className="overflow-hidden rounded-[10px] border border-[#E2E8F0] bg-white shadow-[0_1px_2px_rgba(15,23,42,0.04)] lg:col-span-7">
          <div className="flex items-center justify-between px-4 pt-4 pb-2.5">
            <span className="text-[15px] font-semibold">Recent calls</span>
            <Link href="/calls" className="text-xs font-semibold text-[#0F766E] hover:underline">
              View all
            </Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-sm">
              <thead>
                <tr className="bg-[#F1F5F9] text-left text-xs font-semibold text-[#475569]">
                  <th className="px-3 py-2">Caller</th>
                  <th className="px-3 py-2">Handler</th>
                  <th className="px-3 py-2">Time</th>
                  <th className="px-3 py-2">Outcome</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E2E8F0]">
                {recentCalls.length === 0 ? (
                  <tr>
                    <td colSpan={4} className="px-3 py-8 text-center text-xs text-[#475569]">
                      No calls recorded yet. Once calls arrive via SIP or WebRTC, they appear here in real time.
                    </td>
                  </tr>
                ) : (
                  recentCalls.map((call) => (
                    <tr key={call.id} className="hover:bg-[#F8FAFC]">
                      <td className="px-3 py-2.5 font-mono text-[13px]">
                        {call.caller_e164 || call.callee_e164 || "—"}
                      </td>
                      <td className="px-3 py-2.5">{call.agent_name || call.handler_type || "AI"}</td>
                      <td className="px-3 py-2.5 font-mono text-[13px]">
                        {formatDuration(call.duration_seconds)}
                      </td>
                      <td className="px-3 py-2.5">
                        <span
                          className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                            call.sentiment === "negative"
                              ? "bg-[#FEE2E2] text-[#B91C1C]"
                              : call.sentiment === "neutral"
                              ? "bg-[#FEF3C7] text-[#B45309]"
                              : "bg-[#DCFCE7] text-[#15803D]"
                          }`}
                        >
                          {call.outcome || call.status || "Resolved"}
                        </span>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
