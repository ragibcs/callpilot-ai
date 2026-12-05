"use client";

import Link from "next/link";
import React, { useEffect, useState } from "react";

import { callpilotFetch } from "@/lib/callpilotApi";

interface UsageSummary {
  plan_name?: string;
  monthly_bdt?: number;
  minutes_used?: number;
  minutes_limit?: number;
  seats_used?: number;
  seats_limit?: number;
}

interface InvoiceRow {
  id: number;
  invoice_number: string;
  issued_date?: string;
  amount_bdt: number;
  status: string;
}

const SETTINGS_TABS = [
  { label: "Organization", href: "/settings" },
  { label: "Telephony", href: "/settings/telephony" },
  { label: "Billing", href: "/settings/billing", active: true },
  { label: "Environment (.env)", href: "/settings/environment" },
];

export default function BillingSettingsPage() {
  const [usage, setUsage] = useState<UsageSummary | null>(null);
  const [invoices, setInvoices] = useState<InvoiceRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [checkoutMsg, setCheckoutMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.allSettled([
      callpilotFetch<UsageSummary>("/api/v1/billing/usage"),
      callpilotFetch<InvoiceRow[] | { items?: InvoiceRow[] }>("/api/v1/billing/invoices"),
    ])
      .then(([uRes, iRes]) => {
        if (!active) return;
        if (uRes.status === "fulfilled") setUsage(uRes.value);
        if (iRes.status === "fulfilled") {
          setInvoices(Array.isArray(iRes.value) ? iRes.value : iRes.value.items ?? []);
        }
      })
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  async function handleCheckout(gateway: "bkash" | "sslcommerz" | "card") {
    setError(null);
    setCheckoutMsg(null);
    try {
      const res = await callpilotFetch<{ checkout_url?: string; message?: string }>(
        "/api/v1/billing/checkout",
        {
          method: "POST",
          body: JSON.stringify({ gateway, plan_code: usage?.plan_name || "enterprise" }),
        }
      );
      if (res.checkout_url) {
        window.open(res.checkout_url, "_blank", "noopener,noreferrer");
      }
      setCheckoutMsg(res.message || `Initialized ${gateway.toUpperCase()} checkout session.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Checkout failed");
    }
  }

  const minutesPct =
    usage?.minutes_limit && usage.minutes_limit > 0
      ? Math.min(100, Math.round(((usage.minutes_used ?? 0) / usage.minutes_limit) * 100))
      : 0;
  const seatsUsed = usage?.seats_used ?? 1;
  const seatsLimit = usage?.seats_limit ?? 25;
  const seatsPct = Math.min(100, Math.round((seatsUsed / Math.max(1, seatsLimit)) * 100));

  return (
    <div className="space-y-4">
      <h1 className="text-[24px] leading-[32px] font-semibold tracking-[-0.01em]">
        Settings · Billing &amp; Usage
      </h1>

      {/* Sub-navigation pills — matches Billing.dc.html */}
      <div className="flex flex-wrap gap-1.5">
        {SETTINGS_TABS.map((t) => (
          <Link
            key={t.href}
            href={t.href}
            className={`rounded-full px-3 py-1 text-xs font-semibold ${
              t.active ? "bg-[#E0F2FE] text-[#0369A1]" : "bg-[#F1F5F9] text-[#334155] hover:bg-[#E2E8F0]"
            }`}
          >
            {t.label}
          </Link>
        ))}
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] p-3 text-sm text-[#B91C1C]">
          {error}
        </div>
      )}
      {checkoutMsg && (
        <div className="rounded-lg border border-[#A7F3D0] bg-[#ECFDF5] p-3 text-sm text-[#065F46]">
          {checkoutMsg}
        </div>
      )}

      {/* Plan + Usage Row — matches Billing.dc.html */}
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <div className="text-xs font-medium text-[#475569]">Plan</div>
          <div className="mt-1 text-[28px] leading-[34px] font-bold tabular-nums text-[#0F172A]">
            {loading ? "—" : `৳ ${(usage?.monthly_bdt ?? 45000).toLocaleString()}`}
            <span className="text-sm font-normal text-[#475569]">/mo</span>
          </div>
          <span className="mt-2 inline-flex rounded-full bg-[#EEF2FF] px-2.5 py-0.5 text-xs font-semibold text-[#4F46E5]">
            {usage?.plan_name || "Enterprise"}
          </span>
        </div>

        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)] lg:col-span-2">
          <div className="mb-3 text-[15px] font-semibold">Usage</div>
          <div className="text-[11px] font-semibold text-[#475569]">
            Voice minutes {minutesPct}%
          </div>
          <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-[#E2E8F0]">
            <div className="h-full bg-[#0F766E]" style={{ width: `${minutesPct}%` }} />
          </div>
          <div className="mt-3 text-[11px] font-semibold text-[#475569]">
            Seats {seatsUsed} / {seatsLimit}
          </div>
          <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-[#E2E8F0]">
            <div className="h-full bg-[#0F766E]" style={{ width: `${seatsPct}%` }} />
          </div>
        </div>
      </div>

      {/* Payment Gateway Buttons — matches Billing.dc.html */}
      <div className="flex flex-wrap gap-3 rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
        <button
          type="button"
          onClick={() => void handleCheckout("bkash")}
          className="rounded-lg border border-[#CBD5E1] bg-white px-4 py-2 text-sm font-semibold text-[#0F172A] hover:border-[#0F766E] hover:text-[#0F766E]"
        >
          bKash Auto-Pay
        </button>
        <button
          type="button"
          onClick={() => void handleCheckout("sslcommerz")}
          className="rounded-lg border border-[#CBD5E1] bg-white px-4 py-2 text-sm font-semibold text-[#0F172A] hover:border-[#0F766E] hover:text-[#0F766E]"
        >
          SSLCommerz
        </button>
        <button
          type="button"
          onClick={() => void handleCheckout("card")}
          className="rounded-lg border border-[#CBD5E1] bg-white px-4 py-2 text-sm font-semibold text-[#0F172A] hover:border-[#0F766E] hover:text-[#0F766E]"
        >
          Card
        </button>
      </div>

      {/* Invoices Table — matches Billing.dc.html */}
      <div className="overflow-hidden rounded-[10px] border border-[#E2E8F0] bg-white shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="bg-[#F1F5F9] text-left text-xs font-semibold text-[#475569]">
                <th className="px-3 py-2">Invoice</th>
                <th className="px-3 py-2">Date</th>
                <th className="px-3 py-2">Amount</th>
                <th className="px-3 py-2">Status</th>
                <th className="px-3 py-2" />
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {invoices.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-3 py-8 text-center text-xs text-[#475569]">
                    No invoices generated yet. Monthly Mushak-6.3 compliant VAT invoices appear here.
                  </td>
                </tr>
              ) : (
                invoices.map((inv) => (
                  <tr key={inv.id} className="hover:bg-[#F8FAFC]">
                    <td className="px-3 py-2.5 font-mono text-[13px]">{inv.invoice_number}</td>
                    <td className="px-3 py-2.5">{inv.issued_date || "—"}</td>
                    <td className="px-3 py-2.5 font-mono">৳ {inv.amount_bdt.toLocaleString()}</td>
                    <td className="px-3 py-2.5">
                      <span className="rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-xs font-semibold text-[#15803D]">
                        {inv.status}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => window.print()}
                        className="text-xs font-semibold text-[#0F766E] hover:underline"
                      >
                        Mushak PDF
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
