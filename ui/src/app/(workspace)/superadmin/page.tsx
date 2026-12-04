"use client";

import React from "react";

export default function SuperAdminConsolePage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between rounded-xl bg-[#0F172A] px-5 py-3 text-white">
        <div className="flex items-center gap-2.5">
          <span className="rounded-full bg-[#4F46E5] px-2.5 py-0.5 text-xs font-semibold">
            Super Admin Mode
          </span>
          <span className="text-sm">
            Platform-wide tenant governance — every impersonation and suspension is audit-logged.
          </span>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: "FastAPI Control Plane", status: "Healthy" },
          { label: "FreeSWITCH ESL Edge", status: "Configured" },
          { label: "PostgreSQL 17 + pgvector", status: "RLS Active" },
          { label: "External MPS", status: "Disabled" },
        ].map((svc) => (
          <div
            key={svc.label}
            className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-xs"
          >
            <div className="text-xs font-medium text-[#475569]">{svc.label}</div>
            <span className="mt-2 inline-flex items-center gap-1.5 rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-xs font-semibold text-[#15803D]">
              <span className="h-1.5 w-1.5 rounded-full bg-current" />
              {svc.status}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
