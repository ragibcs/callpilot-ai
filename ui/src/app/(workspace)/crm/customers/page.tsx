"use client";

import React, { useCallback, useEffect, useState } from "react";

import { callpilotFetch } from "@/lib/callpilotApi";

interface CustomerRow {
  id: number;
  name?: string;
  phone_e164: string;
  language?: string;
  tier?: string;
  consent_granted?: boolean;
  dnd_registered?: boolean;
  notes?: string;
}

export default function CRMCustomersPage() {
  const [customers, setCustomers] = useState<CustomerRow[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [activityTab, setActivityTab] = useState<"all" | "calls" | "tickets" | "notes">("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showAdd, setShowAdd] = useState(false);
  const [newName, setNewName] = useState("");
  const [newPhone, setNewPhone] = useState("+88017");
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  const loadCustomers = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await callpilotFetch<CustomerRow[] | { items?: CustomerRow[] }>(
        "/api/v1/crm/customers"
      );
      const list = Array.isArray(data) ? data : data.items ?? [];
      setCustomers(list);
      if (list.length > 0 && selectedId === null) {
        setSelectedId(list[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load customers");
    } finally {
      setLoading(false);
    }
  }, [selectedId]);

  useEffect(() => {
    void loadCustomers();
  }, [loadCustomers]);

  const selected = customers.find((c) => c.id === selectedId) ?? customers[0] ?? null;

  async function handleAddCustomer(e: React.FormEvent) {
    e.preventDefault();
    if (!newPhone.trim()) return;
    setError(null);
    try {
      const created = await callpilotFetch<CustomerRow>("/api/v1/crm/customers", {
        method: "POST",
        body: JSON.stringify({
          name: newName.trim() || "Customer",
          phone_e164: newPhone.trim(),
          language: "bn",
          consent_granted: true,
        }),
      });
      setNewName("");
      setNewPhone("+88017");
      setShowAdd(false);
      await loadCustomers();
      if (created?.id) setSelectedId(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create customer");
    }
  }

  async function handleAnonymize(id: number) {
    setActionMsg(null);
    try {
      await callpilotFetch(`/api/v1/crm/customers/${id}/anonymize`, { method: "POST" });
      setActionMsg("Customer PII anonymized under Bangladesh PDPA.");
      await loadCustomers();
    } catch (err) {
      setError(err instanceof Error ? err.message : "PDPA anonymization failed");
    }
  }

  function handleExportCsv() {
    const header = "id,name,phone_e164,language,consent_granted,dnd_registered\n";
    const rows = customers
      .map(
        (c) =>
          `${c.id},"${(c.name || "").replace(/"/g, '""')}",${c.phone_e164},${c.language || "bn"},${
            c.consent_granted ? "true" : "false"
          },${c.dnd_registered ? "true" : "false"}`
      )
      .join("\n");
    const blob = new Blob([header + rows], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "callpilot-crm-customers.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-4">
      {/* Header — matches CRM.dc.html */}
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-[24px] leading-[32px] font-semibold tracking-[-0.01em] [font-family:var(--font-hind-siliguri),var(--font-inter),sans-serif]">
          Customer {selected ? `· ${selected.name || selected.phone_e164}` : "Directory"}
        </h1>
        <div className="flex-1" />
        {customers.length > 1 && (
          <select
            aria-label="Select customer"
            value={selected?.id ?? ""}
            onChange={(e) => setSelectedId(Number(e.target.value))}
            className="rounded-lg border border-[#CBD5E1] bg-white px-3 py-1.5 text-sm"
          >
            {customers.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name || c.phone_e164} ({c.phone_e164})
              </option>
            ))}
          </select>
        )}
        <button
          type="button"
          onClick={() => setShowAdd((v) => !v)}
          className="rounded-lg bg-[#0F766E] px-3.5 py-2 text-sm font-semibold text-white hover:bg-[#115E59]"
        >
          Add Customer
        </button>
        <button
          type="button"
          onClick={handleExportCsv}
          className="rounded-lg border border-[#CBD5E1] bg-white px-3.5 py-2 text-sm font-semibold text-[#0F172A] hover:bg-[#F8FAFC]"
        >
          Export
        </button>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] p-3 text-sm text-[#B91C1C]">
          {error}
        </div>
      )}
      {actionMsg && (
        <div className="rounded-lg border border-[#A7F3D0] bg-[#ECFDF5] p-3 text-sm text-[#065F46]">
          {actionMsg}
        </div>
      )}

      {showAdd && (
        <form
          onSubmit={handleAddCustomer}
          className="flex flex-wrap items-end gap-3 rounded-[10px] border border-[#E2E8F0] bg-white p-4"
        >
          <div className="flex-1">
            <label className="mb-1 block text-xs font-semibold text-[#475569]">Name</label>
            <input
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="রহিম উদ্দিন"
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
            />
          </div>
          <div className="flex-1">
            <label className="mb-1 block text-xs font-semibold text-[#475569]">
              Phone (E.164 +880…)
            </label>
            <input
              value={newPhone}
              onChange={(e) => setNewPhone(e.target.value)}
              placeholder="+8801712345678"
              required
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 font-mono text-sm"
            />
          </div>
          <button
            type="submit"
            className="rounded-lg bg-[#0F766E] px-4 py-2 text-sm font-semibold text-white"
          >
            Save
          </button>
        </form>
      )}

      {loading ? (
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-6 text-sm text-[#475569]">
          Loading CRM customers…
        </div>
      ) : !selected ? (
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-8 text-center text-sm text-[#475569]">
          No CRM customers yet. Click <b>Add Customer</b> or receive an inbound call to auto-create caller memory profiles.
        </div>
      ) : (
        /* 2-Column Split (320px profile + flex-1 activity) — matches CRM.dc.html */
        <div className="flex flex-col gap-4 lg:flex-row">
          <div className="flex w-full flex-none flex-col gap-3 rounded-[10px] border border-[#E2E8F0] bg-white p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)] lg:w-[320px]">
            <div className="grid h-12 w-12 place-items-center rounded-lg bg-[#0F766E] text-lg font-bold text-white">
              {(selected.name || "C").slice(0, 1)}
            </div>
            <div className="text-[18px] font-bold [font-family:var(--font-hind-siliguri),sans-serif]">
              {selected.name || "Unnamed Caller"}
            </div>
            <div className="font-mono text-[13px] text-[#334155]">{selected.phone_e164}</div>
            <div className="flex flex-wrap gap-1.5">
              <span className="rounded-full bg-[#F1F5F9] px-2.5 py-0.5 text-xs font-semibold text-[#334155]">
                {selected.tier || "Standard"}
              </span>
              <span
                className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                  selected.consent_granted !== false
                    ? "bg-[#DCFCE7] text-[#15803D]"
                    : "bg-[#FEE2E2] text-[#B91C1C]"
                }`}
              >
                {selected.consent_granted !== false ? "Consent ✓" : "No Consent"}
              </span>
              <span className="rounded-full bg-[#E0F2FE] px-2.5 py-0.5 text-xs font-semibold text-[#0369A1]">
                {selected.language === "en" ? "English" : "বাংলা"}
              </span>
            </div>
            <div>
              <span className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-[#475569]">
                DND
              </span>
              <span
                className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                  selected.dnd_registered
                    ? "bg-[#FEE2E2] text-[#B91C1C]"
                    : "bg-[#DCFCE7] text-[#15803D]"
                }`}
              >
                {selected.dnd_registered ? "Registered (Do Not Call)" : "Not registered"}
              </span>
            </div>
            <button
              type="button"
              onClick={() => void handleAnonymize(selected.id)}
              className="mt-2 rounded-lg border border-[#CBD5E1] bg-white px-3.5 py-2 text-sm font-semibold text-[#0F172A] hover:border-[#B91C1C] hover:text-[#B91C1C]"
            >
              Anonymize (PDPA)
            </button>
          </div>

          <div className="flex min-w-0 flex-1 flex-col gap-3 rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
            <div className="flex flex-wrap gap-1.5">
              {(
                [
                  { id: "all", label: "All activity" },
                  { id: "calls", label: "Calls" },
                  { id: "tickets", label: "Tickets" },
                  { id: "notes", label: "Notes" },
                ] as const
              ).map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setActivityTab(t.id)}
                  className={`rounded-full px-3 py-1 text-xs font-semibold ${
                    activityTab === t.id
                      ? "bg-[#E0F2FE] text-[#0369A1]"
                      : "bg-[#F1F5F9] text-[#334155]"
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>

            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-sm">
                <thead>
                  <tr className="bg-[#F1F5F9] text-left text-xs font-semibold text-[#475569]">
                    <th className="px-3 py-2">When</th>
                    <th className="px-3 py-2">Type</th>
                    <th className="px-3 py-2">Detail</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E2E8F0]">
                  <tr>
                    <td colSpan={3} className="px-3 py-8 text-center text-xs text-[#475569]">
                      Activity timeline (calls, tickets, and AI caller memory notes) for{" "}
                      <span className="font-mono">{selected.phone_e164}</span> will populate automatically as calls occur.
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
