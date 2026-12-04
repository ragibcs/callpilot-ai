"use client";

import Link from "next/link";
import React from "react";

export default function CallPilotDashboardPage() {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
          <p className="text-sm text-[#475569]">
            Real-time overview of AI voice agents, human queues, and BTRC-compliant call activity.
          </p>
        </div>
        <Link
          href="/workflow"
          className="rounded-lg bg-[#0F766E] px-4 py-2 text-sm font-semibold text-white hover:bg-[#115E59]"
        >
          Create AI Agent
        </Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        {[
          { label: "Total Calls", value: "0", tone: "text-[#0F172A]" },
          { label: "AI-Resolved", value: "0%", tone: "text-[#4F46E5]" },
          { label: "Human-Handled", value: "0", tone: "text-[#0F172A]" },
          { label: "Missed / Abandoned", value: "0", tone: "text-[#B91C1C]" },
          { label: "Active Now", value: "0", tone: "text-[#15803D]" },
          { label: "Minutes vs Plan", value: "0%", tone: "text-[#0F172A]" },
        ].map((kpi) => (
          <div
            key={kpi.label}
            className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-xs"
          >
            <div className="text-xs font-medium text-[#475569]">{kpi.label}</div>
            <div className={`mt-1 text-[28px] leading-[34px] font-bold tabular-nums ${kpi.tone}`}>
              {kpi.value}
            </div>
          </div>
        ))}
      </div>

      <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-8 text-center shadow-xs">
        <h2 className="text-base font-semibold">No call activity yet</h2>
        <p className="mx-auto mt-1 max-w-md text-sm text-[#475569]">
          Connect a Bangladesh IPTSP SIP trunk in Phase 2 or create your first Bangla/English AI
          agent to start receiving live call metrics here.
        </p>
      </div>
    </div>
  );
}
