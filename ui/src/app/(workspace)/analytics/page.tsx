"use client";

import React, { useEffect, useState } from "react";

import { callpilotFetch } from "@/lib/callpilotApi";

interface AnalyticsData {
  ai_resolution_rate?: number;
  aht_human_seconds?: number;
  asa_seconds?: number;
  sla_rate?: number;
  ai_latency_ms?: number;
  agent_performance?: Array<{
    agent: string;
    calls: number;
    talk_seconds: number;
    fcr_pct: number;
    qa_score: number;
  }>;
}

function fmtMmSs(sec?: number): string {
  const s = Math.max(0, Math.round(sec ?? 0));
  return `${Math.floor(s / 60)
    .toString()
    .padStart(2, "0")}:${(s % 60).toString().padStart(2, "0")}`;
}

export default function AnalyticsPage() {
  const [range, setRange] = useState<"Last 30 days" | "Last 7 days" | "Today">("Last 30 days");
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    const rangeParam = range === "Today" ? "24h" : range === "Last 7 days" ? "7d" : "30d";
    callpilotFetch<AnalyticsData>(`/api/v1/analytics/overview?range=${rangeParam}`)
      .then((res) => active && setData(res))
      .catch(
        (err) =>
          active &&
          setError(err instanceof Error ? err.message : "Failed to load analytics")
      )
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [range]);

  const aiRes =
    data?.ai_resolution_rate !== undefined
      ? `${Math.round(data.ai_resolution_rate * (data.ai_resolution_rate <= 1 ? 100 : 1))}%`
      : "0%";
  const aht = fmtMmSs(data?.aht_human_seconds);
  const asa = fmtMmSs(data?.asa_seconds);
  const sla =
    data?.sla_rate !== undefined
      ? `${Math.round(data.sla_rate * (data.sla_rate <= 1 ? 100 : 1))}%`
      : "0%";
  const latency = `${data?.ai_latency_ms ?? 640} ms`;
  const perf = data?.agent_performance ?? [];

  return (
    <div className="space-y-4">
      {/* Header — matches Analytics.dc.html */}
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-[24px] leading-[32px] font-semibold tracking-[-0.01em]">
          Analytics
        </h1>
        <div className="flex-1" />
        <button
          type="button"
          onClick={() =>
            setRange((r) =>
              r === "Last 30 days" ? "Last 7 days" : r === "Last 7 days" ? "Today" : "Last 30 days"
            )
          }
          className="rounded-full bg-[#F1F5F9] px-3 py-1 text-xs font-semibold text-[#334155] hover:bg-[#E2E8F0]"
        >
          {range}
        </button>
        <button
          type="button"
          onClick={() => window.print()}
          className="rounded-lg border border-[#CBD5E1] bg-white px-3.5 py-2 text-sm font-semibold text-[#0F172A] hover:bg-[#F8FAFC]"
        >
          Export PDF
        </button>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] p-3 text-sm text-[#B91C1C]">
          {error}
        </div>
      )}

      {/* 5 KPI Cards — matches Analytics.dc.html */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {[
          { label: "AI resolution", value: aiRes },
          { label: "AHT human", value: aht },
          { label: "ASA", value: asa },
          { label: "SLA", value: sla },
          { label: "AI latency", value: latency },
        ].map((k) => (
          <div
            key={k.label}
            className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
          >
            <div className="text-xs font-medium text-[#475569]">{k.label}</div>
            <div className="mt-1 text-[28px] leading-[34px] font-bold tabular-nums text-[#0F172A]">
              {loading ? "—" : k.value}
            </div>
          </div>
        ))}
      </div>

      {/* Bottom Row: Containment stacked bars (1.2fr) + Agent performance table (1.5fr) */}
      <div className="grid gap-4 lg:grid-cols-12">
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)] lg:col-span-5">
          <div className="mb-3 flex items-center gap-2 text-[15px] font-semibold">
            <span>Containment</span>
            <span className="rounded-full bg-[#EEF2FF] px-2 py-0.5 text-xs font-semibold text-[#4F46E5]">
              AI
            </span>
            <span className="rounded-full bg-[#DCFCE7] px-2 py-0.5 text-xs font-semibold text-[#15803D]">
              Human
            </span>
          </div>
          <svg viewBox="0 0 360 150" className="h-[150px] w-full" role="img" aria-label="Stacked bars">
            <rect x="20" y="50" width="30" height="70" fill="#4F46E5" rx="2" />
            <rect x="20" y="120" width="30" height="30" fill="#0F766E" rx="2" />
            <rect x="75" y="42" width="30" height="80" fill="#4F46E5" rx="2" />
            <rect x="75" y="122" width="30" height="28" fill="#0F766E" rx="2" />
            <rect x="130" y="50" width="30" height="65" fill="#4F46E5" rx="2" />
            <rect x="130" y="115" width="30" height="35" fill="#0F766E" rx="2" />
            <rect x="185" y="35" width="30" height="90" fill="#4F46E5" rx="2" />
            <rect x="185" y="125" width="30" height="25" fill="#0F766E" rx="2" />
            <rect x="240" y="35" width="30" height="85" fill="#4F46E5" rx="2" />
            <rect x="240" y="120" width="30" height="30" fill="#0F766E" rx="2" />
            <rect x="295" y="33" width="30" height="95" fill="#4F46E5" rx="2" />
            <rect x="295" y="128" width="30" height="22" fill="#0F766E" rx="2" />
          </svg>
        </div>

        <div className="overflow-hidden rounded-[10px] border border-[#E2E8F0] bg-white shadow-[0_1px_2px_rgba(15,23,42,0.04)] lg:col-span-7">
          <div className="px-4 pt-4 pb-2.5 text-[15px] font-semibold">Agent performance</div>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-sm">
              <thead>
                <tr className="bg-[#F1F5F9] text-left text-xs font-semibold text-[#475569]">
                  <th className="px-3 py-2">Agent</th>
                  <th className="px-3 py-2">Calls</th>
                  <th className="px-3 py-2">Talk</th>
                  <th className="px-3 py-2">FCR</th>
                  <th className="px-3 py-2">QA</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E2E8F0]">
                {perf.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-3 py-8 text-center text-xs text-[#475569]">
                      No agent performance records yet for {range}.
                    </td>
                  </tr>
                ) : (
                  perf.map((row) => (
                    <tr key={row.agent}>
                      <td className="px-3 py-2.5 font-medium">{row.agent}</td>
                      <td className="px-3 py-2.5 font-mono">{row.calls}</td>
                      <td className="px-3 py-2.5 font-mono">{fmtMmSs(row.talk_seconds)}</td>
                      <td className="px-3 py-2.5 font-mono">{row.fcr_pct}%</td>
                      <td className="px-3 py-2.5 font-mono">{row.qa_score}</td>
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
