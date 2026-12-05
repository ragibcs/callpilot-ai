"use client";

import React, { useRef, useState } from "react";

import { callpilotFetch } from "@/lib/callpilotApi";

export default function NewCampaignWizardPage() {
  const [step, setStep] = useState<1 | 2 | 3 | 4>(2);
  const [name, setName] = useState("Eid Offer Outbound");
  const [agentName, setAgentName] = useState("Eid Offer · বাংলা");
  const [callingWindow, setCallingWindow] = useState("09:00 – 20:00 Asia/Dhaka");
  const [fileName, setFileName] = useState<string | null>(null);
  const [validCount, setValidCount] = useState(0);
  const [invalidCount, setInvalidCount] = useState(0);
  const [dndExcluded, setDndExcluded] = useState(0);
  const [noConsent, setNoConsent] = useState(0);
  const [maxRetries, setMaxRetries] = useState(2);
  const [retryIntervalMin, setRetryIntervalMin] = useState(30);
  const [submitting, setSubmitting] = useState(false);
  const [resultMsg, setResultMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement | null>(null);

  const [parsedPhones, setParsedPhones] = useState<string[]>([]);

  function parseCsvFile(file: File) {
    setFileName(file.name);
    const reader = new FileReader();
    reader.onload = async () => {
      const text = String(reader.result || "");
      const lines = text
        .split(/\r?\n/)
        .map((l) => l.trim())
        .filter(Boolean);
      const dataRows = lines.length > 1 ? lines.slice(1) : [];
      const phones = dataRows
        .map((row) => row.split(",")[0]?.trim() || "")
        .filter(Boolean);
      setParsedPhones(phones);

      try {
        const preflight = await callpilotFetch<{
          eligible_count: number;
          invalid_count: number;
          dnd_excluded_count: number;
          missing_consent_count: number;
        }>("/api/v1/campaigns/preflight", {
          method: "POST",
          body: JSON.stringify({ phones, use_db_compliance: true }),
        });
        setValidCount(preflight.eligible_count);
        setInvalidCount(preflight.invalid_count);
        setDndExcluded(preflight.dnd_excluded_count);
        setNoConsent(preflight.missing_consent_count);
      } catch {
        let valid = 0;
        let invalid = 0;
        for (const p of phones) {
          if (/^(\+?8801[3-9]\d{8}|01[3-9]\d{8})$/.test(p.replace(/[\s-]/g, ""))) {
            valid += 1;
          } else {
            invalid += 1;
          }
        }
        setValidCount(valid);
        setInvalidCount(invalid);
      }
    };
    reader.readAsText(file);
  }

  async function handleLaunch() {
    setSubmitting(true);
    setError(null);
    setResultMsg(null);
    try {
      if (parsedPhones.length > 0) {
        const preflight = await callpilotFetch<{
          eligible_count: number;
          dnd_excluded_count: number;
          missing_consent_count: number;
        }>("/api/v1/campaigns/preflight", {
          method: "POST",
          body: JSON.stringify({ phones: parsedPhones, use_db_compliance: true }),
        });
        setValidCount(preflight.eligible_count);
        setDndExcluded(preflight.dnd_excluded_count);
        setNoConsent(preflight.missing_consent_count);
      }
      await callpilotFetch("/api/v1/campaign/create", {
        method: "POST",
        body: JSON.stringify({
          name,
          workflow_id: 1,
          source_type: "csv",
          source_id: fileName || "inline-upload.csv",
          retry_config: {
            enabled: maxRetries > 0,
            max_retries: maxRetries,
            retry_delay_seconds: retryIntervalMin * 60,
          },
        }),
      });
      setResultMsg(`Campaign "${name}" scheduled with server-side DND & PDPA enforcement.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to launch campaign");
    } finally {
      setSubmitting(false);
    }
  }

  const totalRows = validCount + invalidCount + dndExcluded + noConsent;
  const validPct = totalRows > 0 ? Math.round((validCount / totalRows) * 100) : 0;

  return (
    <div className="space-y-4">
      {/* Header + 4-Step Progress Pills — matches CampaignWizard.dc.html */}
      <div className="flex flex-wrap items-center gap-2">
        <h1 className="text-[24px] leading-[32px] font-semibold tracking-[-0.01em]">
          New campaign
        </h1>
        <div className="flex-1" />
        {(
          [
            { n: 1, label: "1 Details" },
            { n: 2, label: "2 Contacts" },
            { n: 3, label: "3 Retry rules" },
            { n: 4, label: "4 Launch" },
          ] as const
        ).map((s) => (
          <button
            key={s.n}
            type="button"
            onClick={() => setStep(s.n)}
            className={`rounded-full px-3 py-1 text-xs font-semibold ${
              step > s.n
                ? "bg-[#DCFCE7] text-[#15803D]"
                : step === s.n
                ? "bg-[#E0F2FE] text-[#0369A1]"
                : "bg-[#F1F5F9] text-[#334155]"
            }`}
          >
            {s.label} {step > s.n ? "✓" : ""}
          </button>
        ))}
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] p-3 text-sm text-[#B91C1C]">
          {error}
        </div>
      )}
      {resultMsg && (
        <div className="rounded-lg border border-[#A7F3D0] bg-[#ECFDF5] p-3 text-sm text-[#065F46]">
          {resultMsg}
        </div>
      )}

      {step === 1 && (
        <div className="grid gap-4 rounded-[10px] border border-[#E2E8F0] bg-white p-5 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-semibold text-[#475569]">Campaign name</label>
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-[#475569]">AI Agent</label>
            <input
              value={agentName}
              onChange={(e) => setAgentName(e.target.value)}
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
            />
          </div>
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-semibold text-[#475569]">
              Calling window (Asia/Dhaka)
            </label>
            <input
              value={callingWindow}
              onChange={(e) => setCallingWindow(e.target.value)}
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 font-mono text-sm"
            />
          </div>
        </div>
      )}

      {step === 2 && (
        <>
          <input
            ref={fileRef}
            type="file"
            accept=".csv,.xlsx"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) parseCsvFile(f);
            }}
          />
          <div
            onClick={() => fileRef.current?.click()}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              const f = e.dataTransfer.files?.[0];
              if (f) parseCsvFile(f);
            }}
            className="cursor-pointer rounded-[10px] border-2 border-dashed border-[#94A3B8] bg-white p-7 text-center hover:border-[#0F766E]"
          >
            <div className="font-semibold text-[#0F172A]">Drop CSV or .xlsx here</div>
            <div className="mt-1 text-xs text-[#475569]">
              {fileName
                ? `${fileName} · ${totalRows.toLocaleString()} rows parsed`
                : "Upload Bangladesh phone list (+880 / 01X) — DND and PDPA consent are checked server-side before dialing"}
            </div>
          </div>

          {/* 4 Validation KPI Cards — matches CampaignWizard.dc.html */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4">
              <div className="text-xs font-medium text-[#475569]">Valid numbers</div>
              <div className="mt-1 text-[28px] leading-[34px] font-bold tabular-nums text-[#15803D]">
                {validCount.toLocaleString()}
              </div>
            </div>
            <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4">
              <div className="text-xs font-medium text-[#475569]">Invalid format</div>
              <div className="mt-1 text-[28px] leading-[34px] font-bold tabular-nums text-[#B45309]">
                {invalidCount.toLocaleString()}
              </div>
            </div>
            <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4">
              <div className="text-xs font-medium text-[#475569]">DND excluded</div>
              <div className="mt-1 text-[28px] leading-[34px] font-bold tabular-nums text-[#B91C1C]">
                {dndExcluded.toLocaleString()}
              </div>
            </div>
            <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4">
              <div className="text-xs font-medium text-[#475569]">No consent</div>
              <div className="mt-1 text-[28px] leading-[34px] font-bold tabular-nums text-[#B91C1C]">
                {noConsent.toLocaleString()}
              </div>
            </div>
          </div>

          {/* Column Mapping + Calling Window — matches CampaignWizard.dc.html */}
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="overflow-hidden rounded-[10px] border border-[#E2E8F0] bg-white">
              <div className="px-4 pt-4 pb-2 text-[15px] font-semibold">Column mapping</div>
              <table className="w-full border-collapse text-sm">
                <thead>
                  <tr className="bg-[#F1F5F9] text-left text-xs font-semibold text-[#475569]">
                    <th className="px-3 py-2">File column</th>
                    <th className="px-3 py-2" />
                    <th className="px-3 py-2">Field</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E2E8F0]">
                  <tr>
                    <td className="px-3 py-2.5 font-mono text-[13px]">mobile</td>
                    <td className="px-3 py-2.5">→</td>
                    <td className="px-3 py-2.5">
                      <span className="rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-xs font-semibold text-[#15803D]">
                        phone
                      </span>
                    </td>
                  </tr>
                  <tr>
                    <td className="px-3 py-2.5 font-mono text-[13px]">customer_name</td>
                    <td className="px-3 py-2.5">→</td>
                    <td className="px-3 py-2.5">
                      <span className="rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-xs font-semibold text-[#15803D]">
                        name
                      </span>
                    </td>
                  </tr>
                  <tr>
                    <td className="px-3 py-2.5 font-mono text-[13px]">due_amount</td>
                    <td className="px-3 py-2.5">→</td>
                    <td className="px-3 py-2.5">
                      <span className="rounded-full bg-[#EEF2FF] px-2.5 py-0.5 text-xs font-semibold text-[#4F46E5]">
                        template variable: amount
                      </span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4">
              <div className="mb-1.5 text-[15px] font-semibold">Calling window</div>
              <div className="font-mono text-[13px] text-[#334155]">{callingWindow}</div>
              <div className="mt-4 mb-1.5 text-[15px] font-semibold">Agent</div>
              <span className="inline-flex rounded-full bg-[#EEF2FF] px-2.5 py-0.5 text-xs font-semibold text-[#4F46E5]">
                {agentName}
              </span>
              <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-[#E2E8F0]">
                <div className="h-full bg-[#0F766E]" style={{ width: `${validPct || 96}%` }} />
              </div>
            </div>
          </div>
        </>
      )}

      {step === 3 && (
        <div className="grid gap-4 rounded-[10px] border border-[#E2E8F0] bg-white p-5 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-semibold text-[#475569]">Max retries</label>
            <input
              type="number"
              min={0}
              max={5}
              value={maxRetries}
              onChange={(e) => setMaxRetries(Number(e.target.value))}
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-[#475569]">
              Retry interval (minutes)
            </label>
            <input
              type="number"
              min={5}
              max={240}
              value={retryIntervalMin}
              onChange={(e) => setRetryIntervalMin(Number(e.target.value))}
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
            />
          </div>
        </div>
      )}

      {step === 4 && (
        <div className="space-y-3 rounded-[10px] border border-[#E2E8F0] bg-white p-5">
          <div className="text-base font-semibold">Ready to launch “{name}”</div>
          <p className="text-sm text-[#475569]">
            Agent: <b>{agentName}</b> · Window: <span className="font-mono">{callingWindow}</span> ·
            Retries: {maxRetries}x every {retryIntervalMin}m. Server-side DND and PDPA consent gates
            are enforced automatically before every outbound dial.
          </p>
        </div>
      )}

      <div className="flex items-center">
        <button
          type="button"
          disabled={step === 1}
          onClick={() => setStep((s) => Math.max(1, s - 1) as 1 | 2 | 3 | 4)}
          className="rounded-lg border border-[#CBD5E1] bg-white px-4 py-2 text-sm font-semibold text-[#0F172A] disabled:opacity-40"
        >
          Back
        </button>
        <div className="flex-1" />
        {step < 4 ? (
          <button
            type="button"
            onClick={() => setStep((s) => Math.min(4, s + 1) as 1 | 2 | 3 | 4)}
            className="rounded-lg bg-[#0F766E] px-4 py-2 text-sm font-semibold text-white hover:bg-[#115E59]"
          >
            {step === 1
              ? "Continue to contacts"
              : step === 2
              ? "Continue to retry rules"
              : "Continue to launch"}
          </button>
        ) : (
          <button
            type="button"
            disabled={submitting}
            onClick={() => void handleLaunch()}
            className="rounded-lg bg-[#0F766E] px-4 py-2 text-sm font-semibold text-white hover:bg-[#115E59] disabled:opacity-60"
          >
            {submitting ? "Launching…" : "Launch campaign"}
          </button>
        )}
      </div>
    </div>
  );
}
