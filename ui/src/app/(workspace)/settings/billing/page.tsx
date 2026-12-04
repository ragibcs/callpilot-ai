"use client";

import React, { useEffect, useState } from "react";

import { callpilotFetch } from "@/lib/callpilotApi";

interface PlanItem {
  code: string;
  name: string;
  price_bdt: number;
  price_usd: number;
  included_minutes: number;
  max_seats: number;
  invoice_preview: { subtotal_bdt: number; vat_bdt: number; total_bdt: number };
}

interface InvoiceItem {
  id: number;
  invoice_number: string;
  subtotal_bdt: number;
  vat_bdt: number;
  total_bdt: number;
  status: string;
}

export default function SettingsBillingPage() {
  const [plans, setPlans] = useState<PlanItem[]>([]);
  const [invoices, setInvoices] = useState<InvoiceItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([
      callpilotFetch<PlanItem[]>("/api/v1/billing/plans"),
      callpilotFetch<InvoiceItem[]>("/api/v1/billing/invoices").catch(() => []),
    ])
      .then(([p, inv]) => {
        if (!active) return;
        setPlans(p);
        setInvoices(inv);
      })
      .catch((err) => active && setError(err instanceof Error ? err.message : "Failed to load billing."))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Billing & Subscriptions</h1>
        <p className="text-sm text-[#475569]">
          BDT (৳) primary billing with 15% VAT / Mushak-6.3 invoices via SSLCommerz & bKash
          Tokenized Checkout.
        </p>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] p-3 text-sm text-[#B91C1C]">
          {error}
        </div>
      )}

      {loading ? (
        <div className="text-sm text-[#475569]">Loading plans…</div>
      ) : (
        <div className="grid gap-4 md:grid-cols-3">
          {plans.map((plan) => (
            <div
              key={plan.code}
              className="flex flex-col justify-between rounded-[10px] border border-[#E2E8F0] bg-white p-5 shadow-xs"
            >
              <div>
                <h2 className="text-base font-semibold">{plan.name}</h2>
                <div className="mt-2 flex items-baseline gap-2">
                  <span className="text-2xl font-bold tabular-nums text-[#0F766E]">
                    ৳{plan.price_bdt.toLocaleString()}
                  </span>
                  <span className="text-xs text-[#475569]">/mo (${plan.price_usd} USD)</span>
                </div>
                <p className="mt-2 text-xs text-[#475569]">
                  {plan.included_minutes.toLocaleString()} mins · {plan.max_seats} seats · Total
                  incl. 15% VAT: ৳{plan.invoice_preview.total_bdt.toLocaleString()}
                </p>
              </div>
              <div className="mt-4 flex gap-2">
                <button
                  type="button"
                  className="flex-1 rounded-lg bg-[#0F766E] px-3 py-2 text-xs font-semibold text-white"
                >
                  SSLCommerz
                </button>
                <button
                  type="button"
                  className="flex-1 rounded-lg border border-[#CBD5E1] px-3 py-2 text-xs font-semibold"
                >
                  bKash Auto-Pay
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <section className="rounded-[10px] border border-[#E2E8F0] bg-white shadow-xs">
        <div className="border-b border-[#E2E8F0] px-4 py-3 text-[15px] font-semibold">
          Mushak-6.3 VAT Invoices
        </div>
        {invoices.length === 0 ? (
          <div className="p-6 text-sm text-[#475569]">No invoices issued yet.</div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="bg-[#F1F5F9] text-xs font-semibold text-[#475569]">
              <tr>
                <th className="px-4 py-2">Invoice #</th>
                <th className="px-4 py-2">Subtotal (BDT)</th>
                <th className="px-4 py-2">VAT 15%</th>
                <th className="px-4 py-2">Total (BDT)</th>
                <th className="px-4 py-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {invoices.map((inv) => (
                <tr key={inv.id} className="border-t border-[#E2E8F0]">
                  <td className="px-4 py-2.5 font-mono text-xs">{inv.invoice_number}</td>
                  <td className="px-4 py-2.5 tabular-nums">৳{inv.subtotal_bdt.toLocaleString()}</td>
                  <td className="px-4 py-2.5 tabular-nums">৳{inv.vat_bdt.toLocaleString()}</td>
                  <td className="px-4 py-2.5 font-semibold tabular-nums">
                    ৳{inv.total_bdt.toLocaleString()}
                  </td>
                  <td className="px-4 py-2.5">{inv.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}
