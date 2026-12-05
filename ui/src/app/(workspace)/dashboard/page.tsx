"use client";

import {
  BarChart3,
  BookOpen,
  Bot,
  Headphones,
  Megaphone,
  Phone,
  RefreshCw,
  Users,
} from "lucide-react";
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
  avg_duration_seconds?: number;
  minutes_used?: number;
  minutes_limit?: number;
}

const QUICK_MODULES = [
  {
    title: "Live Contact Center",
    description: "Answer calls with the built-in WebRTC softphone, manage queues, and warm-transfer from AI.",
    href: "/contact-center",
    icon: Headphones,
    accent: "text-[#0F766E] bg-[#F0FDFA]",
  },
  {
    title: "AI Voice Agents",
    description: "Build Bangla, English, and Banglish conversational voice agents with custom prompts and tools.",
    href: "/workflow",
    icon: Bot,
    accent: "text-[#4F46E5] bg-[#EEF2FF]",
  },
  {
    title: "Bangladesh Telephony & SIP",
    description: "Configure IPTSP SIP trunks, DID routing, BTRC recording disclosure, and calling hours.",
    href: "/settings/telephony",
    icon: Phone,
    accent: "text-[#0F766E] bg-[#F0FDFA]",
  },
  {
    title: "Knowledge Base (RAG)",
    description: "Upload Bangla/English PDFs and FAQs so AI agents answer accurately with citations.",
    href: "/knowledge-base",
    icon: BookOpen,
    accent: "text-[#4F46E5] bg-[#EEF2FF]",
  },
  {
    title: "Outbound Campaigns",
    description: "Launch DND-compliant and PDPA-consented outbound AI calling campaigns in Asia/Dhaka hours.",
    href: "/campaigns/new",
    icon: Megaphone,
    accent: "text-[#0F766E] bg-[#F0FDFA]",
  },
  {
    title: "CRM & Caller Memory",
    description: "View unified customer profiles, E.164 numbers, call history, DND status, and tickets.",
    href: "/crm/customers",
    icon: Users,
    accent: "text-[#4F46E5] bg-[#EEF2FF]",
  },
];

export default function CallPilotDashboardPage() {
  const [metrics, setMetrics] = useState<OverviewMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadMetrics = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await callpilotFetch<OverviewMetrics>("/api/v1/analytics/overview");
      setMetrics(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard metrics");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadMetrics();
  }, [loadMetrics]);

  const totalCalls = metrics?.total_calls ?? 0;
  const aiRate =
    metrics?.ai_resolution_rate !== undefined
      ? `${Math.round(metrics.ai_resolution_rate * (metrics.ai_resolution_rate <= 1 ? 100 : 1))}%`
      : "0%";
  const humanHandled = metrics?.human_handled_calls ?? 0;
  const missedCalls = metrics?.missed_calls ?? 0;
  const activeNow = metrics?.active_calls ?? 0;
  const minutesPct =
    metrics?.minutes_limit && metrics.minutes_limit > 0
      ? `${Math.round(((metrics.minutes_used ?? 0) / metrics.minutes_limit) * 100)}%`
      : "0%";

  const kpis = [
    { label: "Total Calls", value: String(totalCalls), tone: "text-[#0F172A] dark:text-[#F8FAFC]" },
    { label: "AI-Resolved", value: aiRate, tone: "text-[#4F46E5]" },
    { label: "Human-Handled", value: String(humanHandled), tone: "text-[#0F172A] dark:text-[#F8FAFC]" },
    { label: "Missed / Abandoned", value: String(missedCalls), tone: "text-[#B91C1C]" },
    { label: "Active Now", value: String(activeNow), tone: "text-[#15803D]" },
    { label: "Minutes vs Plan", value: minutesPct, tone: "text-[#0F172A] dark:text-[#F8FAFC]" },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A] dark:text-[#F8FAFC]">
            CallPilot AI Dashboard
          </h1>
          <p className="text-sm text-[#475569] dark:text-[#94A3B8]">
            Real-time overview of Bangla/English AI voice agents, human contact center queues, and BTRC-compliant calls.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => void loadMetrics()}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-sm font-medium text-[#334155] hover:bg-[#F1F5F9] dark:border-[#334155] dark:bg-[#111827] dark:text-[#E2E8F0]"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
          <Link
            href="/contact-center"
            className="rounded-lg border border-[#0F766E] px-3.5 py-2 text-sm font-semibold text-[#0F766E] hover:bg-[#F0FDFA]"
          >
            Open Softphone
          </Link>
          <Link
            href="/workflow"
            className="rounded-lg bg-[#0F766E] px-4 py-2 text-sm font-semibold text-white hover:bg-[#115E59]"
          >
            Create AI Agent
          </Link>
        </div>
      </div>

      {error && (
        <div
          role="alert"
          className="flex items-center justify-between rounded-[10px] border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-950"
        >
          <span>Could not load live metrics: {error}</span>
          <button
            type="button"
            onClick={() => void loadMetrics()}
            className="font-semibold underline"
          >
            Retry
          </button>
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        {kpis.map((kpi) => (
          <div
            key={kpi.label}
            className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-xs dark:border-[#334155] dark:bg-[#111827]"
          >
            <div className="text-xs font-medium text-[#475569] dark:text-[#94A3B8]">
              {kpi.label}
            </div>
            <div
              className={`mt-1 text-[28px] leading-[34px] font-bold tabular-nums ${kpi.tone}`}
            >
              {loading ? "—" : kpi.value}
            </div>
          </div>
        ))}
      </div>

      <div>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-base font-semibold text-[#0F172A] dark:text-[#F8FAFC]">
            Workspace Modules
          </h2>
          <Link
            href="/analytics"
            className="inline-flex items-center gap-1 text-xs font-semibold text-[#0F766E] hover:underline"
          >
            <BarChart3 className="h-3.5 w-3.5" />
            View Full Analytics
          </Link>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {QUICK_MODULES.map((mod) => {
            const Icon = mod.icon;
            return (
              <Link
                key={mod.href}
                href={mod.href}
                className="group rounded-[10px] border border-[#E2E8F0] bg-white p-5 shadow-xs transition hover:border-[#0F766E] hover:shadow-sm dark:border-[#334155] dark:bg-[#111827]"
              >
                <div className="flex items-start gap-3">
                  <div className={`rounded-lg p-2.5 ${mod.accent}`}>
                    <Icon className="h-5 w-5" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <h3 className="text-sm font-semibold text-[#0F172A] group-hover:text-[#0F766E] dark:text-[#F8FAFC]">
                      {mod.title}
                    </h3>
                    <p className="mt-1 text-xs leading-relaxed text-[#475569] dark:text-[#94A3B8]">
                      {mod.description}
                    </p>
                  </div>
                </div>
              </Link>
            );
          })}
        </div>
      </div>
    </div>
  );
}
