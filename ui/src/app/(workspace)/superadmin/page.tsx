"use client";

import Link from "next/link";
import React, { useEffect, useState } from "react";

import { callpilotFetch } from "@/lib/callpilotApi";

interface HealthSummary {
  fastapi?: string;
  voice_workers?: string;
  arq_queue_depth?: number;
  freeswitch_trunks?: number;
  postgres?: string;
}

interface TenantRow {
  id: number;
  name: string;
  plan?: string;
  status?: string;
  active_calls?: number;
}

export default function SuperAdminPage() {
  const [health, setHealth] = useState<HealthSummary | null>(null);
  const [tenants, setTenants] = useState<TenantRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [inspected, setInspected] = useState<TenantRow | null>(null);

  useEffect(() => {
    let active = true;
    Promise.allSettled([
      callpilotFetch<HealthSummary>("/api/v1/superadmin/health"),
      callpilotFetch<TenantRow[] | { items?: TenantRow[] }>("/api/v1/superadmin/tenants"),
    ])
      .then(([hRes, tRes]) => {
        if (!active) return;
        if (hRes.status === "fulfilled") setHealth(hRes.value);
        else setError(hRes.reason instanceof Error ? hRes.reason.message : "Super Admin access required");
        if (tRes.status === "fulfilled") {
          setTenants(Array.isArray(tRes.value) ? tRes.value : tRes.value.items ?? []);
        }
      })
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-4">
      {/* Dark Banner — matches SuperAdmin.dc.html */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-[#0F172A] px-3.5 py-2.5 text-sm font-semibold text-white">
        <span>Super Admin Mode · changes affect tenants</span>
        <Link
          href="/settings/environment"
          className="rounded-md bg-[#0F766E] px-3 py-1 text-xs font-semibold text-white hover:bg-[#115E59]"
        >
          Manage .env Settings
        </Link>
      </div>

      <h1 className="text-[24px] leading-[32px] font-semibold tracking-[-0.01em]">
        System health
      </h1>

      {error && (
        <div role="alert" className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] p-3 text-sm text-[#B91C1C]">
          {error}
        </div>
      )}

      {/* 5 System Health Cards — matches SuperAdmin.dc.html */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4">
          <div className="text-xs font-medium text-[#475569]">FastAPI</div>
          <div className="mt-1 text-[20px] font-bold">{loading ? "—" : health?.fastapi || "OK"}</div>
          <span className="mt-1.5 inline-flex rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-xs font-semibold text-[#15803D]">
            Healthy
          </span>
        </div>
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4">
          <div className="text-xs font-medium text-[#475569]">Voice workers</div>
          <div className="mt-1 text-[20px] font-bold">
            {loading ? "—" : health?.voice_workers || "Online"}
          </div>
          <span className="mt-1.5 inline-flex rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-xs font-semibold text-[#15803D]">
            Healthy
          </span>
        </div>
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4">
          <div className="text-xs font-medium text-[#475569]">ARQ queue</div>
          <div className="mt-1 text-[20px] font-bold tabular-nums">
            {loading ? "—" : health?.arq_queue_depth ?? 0}
          </div>
          <span
            className={`mt-1.5 inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${
              (health?.arq_queue_depth ?? 0) > 100
                ? "bg-[#FEF3C7] text-[#B45309]"
                : "bg-[#DCFCE7] text-[#15803D]"
            }`}
          >
            {(health?.arq_queue_depth ?? 0) > 100 ? "Elevated" : "Healthy"}
          </span>
        </div>
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4">
          <div className="text-xs font-medium text-[#475569]">FreeSWITCH</div>
          <div className="mt-1 text-[20px] font-bold">
            {loading ? "—" : `${health?.freeswitch_trunks ?? 0} trunks`}
          </div>
          <span className="mt-1.5 inline-flex rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-xs font-semibold text-[#15803D]">
            Healthy
          </span>
        </div>
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4">
          <div className="text-xs font-medium text-[#475569]">Postgres</div>
          <div className="mt-1 text-[20px] font-bold">{loading ? "—" : health?.postgres || "OK"}</div>
          <span className="mt-1.5 inline-flex rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-xs font-semibold text-[#15803D]">
            Healthy
          </span>
        </div>
      </div>

      {/* Organizations Table — matches SuperAdmin.dc.html */}
      <div className="overflow-hidden rounded-[10px] border border-[#E2E8F0] bg-white shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
        <div className="px-4 pt-4 pb-2.5 text-[15px] font-semibold">Organizations</div>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="bg-[#F1F5F9] text-left text-xs font-semibold text-[#475569]">
                <th className="px-3 py-2">Tenant</th>
                <th className="px-3 py-2">Plan</th>
                <th className="px-3 py-2">Status</th>
                <th className="px-3 py-2">Calls now</th>
                <th className="px-3 py-2" />
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {tenants.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-3 py-8 text-center text-xs text-[#475569]">
                    {loading ? "Loading organizations…" : "No tenant organizations found."}
                  </td>
                </tr>
              ) : (
                tenants.map((t) => (
                  <tr key={t.id} className="hover:bg-[#F8FAFC]">
                    <td className="px-3 py-2.5 font-medium">{t.name}</td>
                    <td className="px-3 py-2.5">{t.plan || "Enterprise"}</td>
                    <td className="px-3 py-2.5">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                          t.status === "past_due"
                            ? "bg-[#FEF3C7] text-[#B45309]"
                            : t.status === "trial"
                            ? "bg-[#E0F2FE] text-[#0369A1]"
                            : "bg-[#DCFCE7] text-[#15803D]"
                        }`}
                      >
                        {t.status || "Active"}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 font-mono">{t.active_calls ?? 0}</td>
                    <td className="px-3 py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => setInspected(t)}
                        className="text-xs font-semibold text-[#0F766E] hover:underline"
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {inspected && (
        <div className="flex items-center justify-between rounded-[10px] border border-[#CBD5E1] bg-white p-4">
          <div className="text-sm">
            Inspecting tenant <b>{inspected.name}</b> (ID #{inspected.id}) · Plan:{" "}
            <b>{inspected.plan || "Enterprise"}</b>
          </div>
          <button
            type="button"
            onClick={() => setInspected(null)}
            className="rounded-lg border border-[#CBD5E1] px-3 py-1 text-xs font-semibold"
          >
            Close
          </button>
        </div>
      )}
    </div>
  );
}
