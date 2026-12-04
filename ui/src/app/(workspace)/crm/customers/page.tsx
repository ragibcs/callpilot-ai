"use client";

import React, { useCallback, useEffect, useState } from "react";

import { callpilotFetch } from "@/lib/callpilotApi";

interface CustomerRow {
  id: number;
  phone_e164: string;
  name?: string;
  email?: string;
  language_pref: string;
  tags: string[];
}

export default function CRMCustomersPage() {
  const [customers, setCustomers] = useState<CustomerRow[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [phone, setPhone] = useState("");
  const [name, setName] = useState("");
  const [saving, setSaving] = useState(false);

  const loadCustomers = useCallback(async (q: string) => {
    setLoading(true);
    setError(null);
    try {
      const qs = q.trim() ? `?search=${encodeURIComponent(q.trim())}` : "";
      setCustomers(await callpilotFetch<CustomerRow[]>(`/api/v1/crm/customers${qs}`));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load customers.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadCustomers(search);
  }, [loadCustomers, search]);

  async function handleAddCustomer(e: React.FormEvent) {
    e.preventDefault();
    if (!phone.trim()) return;
    setSaving(true);
    setError(null);
    try {
      await callpilotFetch("/api/v1/crm/customers", {
        method: "POST",
        body: JSON.stringify({ phone: phone.trim(), name: name.trim() || undefined }),
      });
      setPhone("");
      setName("");
      await loadCustomers(search);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save customer.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">CRM — Customers & Tickets</h1>
          <p className="text-sm text-[#475569]">
            Multi-tenant customer profiles, E.164 (+880) caller memory, and support tickets.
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

      <form
        onSubmit={handleAddCustomer}
        className="flex flex-wrap items-end gap-3 rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-xs"
      >
        <label className="flex-1 min-w-[180px] space-y-1 text-xs font-medium">
          <span>Phone (+880 or 017…)</span>
          <input
            required
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="+8801712345678"
            className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 font-mono text-sm"
          />
        </label>
        <label className="flex-1 min-w-[180px] space-y-1 text-xs font-medium">
          <span>Customer Name</span>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Rahim Uddin"
            className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
          />
        </label>
        <button
          type="submit"
          disabled={saving}
          className="rounded-lg bg-[#0F766E] px-4 py-2 text-sm font-semibold text-white hover:bg-[#115E59] disabled:opacity-60"
        >
          {saving ? "Saving…" : "Add Customer"}
        </button>
      </form>

      {error && (
        <div role="alert" className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] p-3 text-sm text-[#B91C1C]">
          {error}
        </div>
      )}

      <div className="rounded-[10px] border border-[#E2E8F0] bg-white shadow-xs">
        {loading ? (
          <div className="p-6 text-sm text-[#475569]">Loading customers…</div>
        ) : customers.length === 0 ? (
          <div className="p-8 text-center text-sm text-[#475569]">
            No customer records found. Add a customer above or wait for inbound calls.
          </div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="bg-[#F1F5F9] text-xs font-semibold text-[#475569]">
              <tr>
                <th className="px-4 py-2">Name</th>
                <th className="px-4 py-2">Phone (E.164)</th>
                <th className="px-4 py-2">Language</th>
                <th className="px-4 py-2">Tags</th>
              </tr>
            </thead>
            <tbody>
              {customers.map((c) => (
                <tr key={c.id} className="border-t border-[#E2E8F0]">
                  <td className="px-4 py-2.5 font-medium">{c.name || "Unnamed Caller"}</td>
                  <td className="px-4 py-2.5 font-mono text-xs">{c.phone_e164}</td>
                  <td className="px-4 py-2.5">{c.language_pref}</td>
                  <td className="px-4 py-2.5 text-xs text-[#475569]">
                    {c.tags?.length ? c.tags.join(", ") : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
