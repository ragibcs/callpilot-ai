"use client";

import React from "react";

const PLANS = [
  { name: "Starter", bdt: "৳14,900", usd: "$125", minutes: "2,000 mins", seats: "5 seats" },
  { name: "Growth", bdt: "৳39,900", usd: "$335", minutes: "8,000 mins", seats: "20 seats" },
  { name: "Enterprise", bdt: "৳119,000", usd: "$995", minutes: "30,000 mins", seats: "100 seats" },
];

export default function SettingsBillingPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Billing & Subscriptions</h1>
        <p className="text-sm text-[#475569]">
          BDT (৳) primary billing with 15% VAT / Mushak-6.3 invoices via SSLCommerz & bKash
          Tokenized Checkout.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        {PLANS.map((plan) => (
          <div
            key={plan.name}
            className="flex flex-col justify-between rounded-[10px] border border-[#E2E8F0] bg-white p-5 shadow-xs"
          >
            <div>
              <h2 className="text-base font-semibold">{plan.name}</h2>
              <div className="mt-2 flex items-baseline gap-2">
                <span className="text-2xl font-bold tabular-nums text-[#0F766E]">{plan.bdt}</span>
                <span className="text-xs text-[#475569]">/mo ({plan.usd} USD)</span>
              </div>
              <p className="mt-2 text-xs text-[#475569]">
                {plan.minutes} · {plan.seats}
              </p>
            </div>
            <div className="mt-4 flex gap-2">
              <button
                type="button"
                className="flex-1 rounded-lg bg-[#0F766E] px-3 py-2 text-xs font-semibold text-white"
              >
                Pay via SSLCommerz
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
    </div>
  );
}
