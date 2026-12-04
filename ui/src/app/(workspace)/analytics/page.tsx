"use client";

import React, { useEffect, useState } from "react";

import { callpilotFetch } from "@/lib/callpilotApi";

interface OverviewMetrics {
  total_calls: number;
  ai_resolution_rate: number;
  avg_handling_time_seconds: number;
  missed_calls: number;
}

export default function AnalyticsPage() {
  const [metrics, setMetrics] = useState<OverviewMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    callpilotFetch<OverviewMetrics>("/api/v1/analytics/overview")
      .then((d) => active && setMetrics(d))
      .catch((err) => active && setError(err instanceof Error ? err.message : "Failed to load analytics."))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Analytics & Reporting</h1>
        <p className="text-sm text-[#475569]">
          AI containment rate, human Average Handling Time (AHT), and missed calls (Asia/Dhaka).
        </p>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] p-3 text-sm text-[#B91C1C]">
          {error}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: "Total Calls", value: loading ? "…" : String(metrics?.total_calls ?? 0), accent: "text-[#0F172A]" },
          {
            label: "AI Resolution Rate",
            value: loading ? "…" : `${metrics?.ai_resolution_rate ?? 0}%`,
            accent: "text-[#4F46E5]",
          },
          {
            label: "Avg Handling Time",
            value: loading ? "…" : `${metrics?.avg_handling_time_seconds ?? 0}s`,
            accent: "text-[#0F766E]",
          },
          { label: "Missed Calls", value: loading ? "…" : String(metrics?.missed_calls ?? 0), accent: "text-[#B91C1C]" },
        ].map((card) => (
          <div
            key={card.label}
            className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-xs"
          >
            <div className="text-xs font-medium text-[#475569]">{card.label}</div>
            <div className={`mt-1 text-2xl font-bold tabular-nums ${card.accent}`}>
              {card.value}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
