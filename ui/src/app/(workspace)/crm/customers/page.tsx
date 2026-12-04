"use client";

import React, { useState } from "react";

export default function CRMCustomersPage() {
  const [search, setSearch] = useState("");
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">CRM — Customers & Tickets</h1>
          <p className="text-sm text-[#475569]">
            Multi-tenant customer profiles, E.164 (+880) caller memory, PDPA 2026 consent badges,
            and support tickets.
          </p>
        </div>
        <input
          type="search"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search name or +880 phone…"
          className="w-64 rounded-lg border border-[#CBD5E1] bg-white px-3 py-2 text-sm"
        />
      </div>

      <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-8 text-center shadow-xs">
        <h2 className="text-base font-semibold">No customer records yet</h2>
        <p className="mx-auto mt-1 max-w-md text-sm text-[#475569]">
          Customers are created automatically when inbound calls arrive, when you import a CSV/Excel
          campaign, or when an agent creates a ticket from the Live Contact Center.
        </p>
      </div>
    </div>
  );
}
