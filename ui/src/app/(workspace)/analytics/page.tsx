"use client";

import React from "react";

export default function AnalyticsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Analytics & Reporting</h1>
        <p className="text-sm text-[#475569]">
          AI containment rate, human Average Handling Time (AHT), queue SLA, and campaign funnels
          (Asia/Dhaka).
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: "AI Resolution Rate", value: "0%", accent: "text-[#4F46E5]" },
          { label: "Human AHT", value: "00:00", accent: "text-[#0F172A]" },
          { label: "Queue SLA (<30s)", value: "—", accent: "text-[#15803D]" },
          { label: "Median AI Latency", value: "—", accent: "text-[#0F766E]" },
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
