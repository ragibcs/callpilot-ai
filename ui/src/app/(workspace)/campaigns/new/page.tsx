"use client";

import React, { useState } from "react";

const WIZARD_STEPS = [
  "Details & Agent",
  "Upload CSV / Excel",
  "Dialer & Calling Hours",
  "Review & Launch",
] as const;

export default function NewCampaignWizardPage() {
  const [step, setStep] = useState(0);
  const [name, setName] = useState("");
  const [startHour, setStartHour] = useState("09:00");
  const [endHour, setEndHour] = useState("20:00");

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">New Outbound Campaign</h1>
        <p className="text-sm text-[#475569]">
          Server-side DND registry, PDPA 2026 consent, and Asia/Dhaka calling hours are strictly
          enforced before dialing.
        </p>
      </div>

      <ol className="grid grid-cols-4 gap-2">
        {WIZARD_STEPS.map((label, idx) => (
          <li
            key={label}
            className={`rounded-lg border px-3 py-2 text-xs font-semibold ${
              idx === step
                ? "border-[#0F766E] bg-[#F0FDFA] text-[#0F766E]"
                : "border-[#E2E8F0] bg-white text-[#475569]"
            }`}
          >
            {idx + 1}. {label}
          </li>
        ))}
      </ol>

      <div className="space-y-4 rounded-[10px] border border-[#E2E8F0] bg-white p-6 shadow-xs">
        {step === 0 && (
          <label className="block space-y-1 text-sm font-medium">
            <span>Campaign Name</span>
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Eid COD Order Confirmation"
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
            />
          </label>
        )}
        {step === 1 && (
          <div className="rounded-lg border border-dashed border-[#CBD5E1] p-8 text-center text-sm text-[#475569]">
            Drop CSV or Excel (.xlsx) contact sheet — pre-flight automatically excludes DND and
            missing-consent numbers.
          </div>
        )}
        {step === 2 && (
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="block space-y-1 text-sm font-medium">
              <span>Calling Window Start (Asia/Dhaka)</span>
              <input
                type="time"
                value={startHour}
                onChange={(e) => setStartHour(e.target.value)}
                className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
              />
            </label>
            <label className="block space-y-1 text-sm font-medium">
              <span>Calling Window End (Asia/Dhaka)</span>
              <input
                type="time"
                value={endHour}
                onChange={(e) => setEndHour(e.target.value)}
                className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
              />
            </label>
          </div>
        )}
        {step === 3 && (
          <div className="space-y-2 text-sm">
            <div className="font-semibold">Pre-Flight Compliance Guard Active</div>
            <p className="text-[#475569]">
              Campaign <span className="font-medium text-[#0F172A]">{name || "Untitled"}</span>{" "}
              will dial between {startHour} and {endHour} Asia/Dhaka with mandatory DND & consent
              filtering.
            </p>
          </div>
        )}

        <div className="flex justify-between border-t border-[#E2E8F0] pt-4">
          <button
            type="button"
            disabled={step === 0}
            onClick={() => setStep((s) => Math.max(0, s - 1))}
            className="rounded-lg border border-[#CBD5E1] px-4 py-2 text-sm font-semibold disabled:opacity-40"
          >
            Back
          </button>
          <button
            type="button"
            onClick={() => setStep((s) => Math.min(WIZARD_STEPS.length - 1, s + 1))}
            className="rounded-lg bg-[#0F766E] px-4 py-2 text-sm font-semibold text-white"
          >
            {step === WIZARD_STEPS.length - 1 ? "Launch Campaign" : "Next"}
          </button>
        </div>
      </div>
    </div>
  );
}
