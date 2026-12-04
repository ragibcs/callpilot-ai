"use client";

import { useRouter } from "next/navigation";
import React, { useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";

const STEPS = [
  "Organization Profile",
  "Language & AI Preset",
  "Telephony Setup",
  "Invite Team",
] as const;

export default function OnboardingPage() {
  const router = useRouter();
  const [step, setStep] = useState(0);
  const [orgName, setOrgName] = useState("");
  const [industry, setIndustry] = useState("Bank / MFS");
  const [timezone, setTimezone] = useState("Asia/Dhaka");
  const [language, setLanguage] = useState("bn-BD");
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState<"SUPERVISOR" | "AGENT" | "ANALYST">("AGENT");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function finishOnboarding() {
    setError(null);
    setSaving(true);
    try {
      const token =
        typeof window !== "undefined"
          ? window.localStorage.getItem("callpilot_token") ||
            window.sessionStorage.getItem("callpilot_token")
          : null;
      const headers: Record<string, string> = {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      };

      const res = await fetch(`${API_BASE}/api/v1/org/onboarding`, {
        method: "PATCH",
        headers,
        body: JSON.stringify({
          name: orgName.trim() || "My Organization",
          industry,
          timezone,
          default_language: language,
          mark_completed: true,
        }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        setError(data?.detail || "Could not save organization settings.");
        return;
      }

      if (inviteEmail.trim()) {
        await fetch(`${API_BASE}/api/v1/org/members`, {
          method: "POST",
          headers,
          body: JSON.stringify({
            email: inviteEmail.trim(),
            role: inviteRole,
          }),
        });
      }

      router.push("/dashboard");
    } catch {
      setError("Unable to reach CallPilot AI server.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="grid min-h-screen place-items-center bg-[#F8FAFC] p-6 text-[#0F172A]">
      <div className="w-full max-w-[720px] space-y-6 rounded-[10px] border border-[#E2E8F0] bg-white p-8 shadow-sm">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="grid h-8 w-8 place-items-center rounded-lg bg-[#0F766E] font-bold text-white">
              C
            </div>
            <span className="text-lg font-semibold">CallPilot AI Onboarding</span>
          </div>
          <span className="text-xs font-medium text-[#475569]">
            Step {step + 1} of {STEPS.length}
          </span>
        </div>

        <ol className="grid grid-cols-4 gap-2">
          {STEPS.map((label, idx) => (
            <li
              key={label}
              className={`rounded-lg border px-3 py-2 text-xs font-semibold ${
                idx === step
                  ? "border-[#0F766E] bg-[#F0FDFA] text-[#0F766E]"
                  : idx < step
                  ? "border-[#BBF7D0] bg-[#DCFCE7] text-[#15803D]"
                  : "border-[#E2E8F0] bg-[#F8FAFC] text-[#475569]"
              }`}
            >
              {idx + 1}. {label}
            </li>
          ))}
        </ol>

        {error && (
          <div
            role="alert"
            className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] px-3 py-2 text-sm text-[#B91C1C]"
          >
            {error}
          </div>
        )}

        {step === 0 && (
          <div className="space-y-4">
            <label className="block space-y-1 text-sm font-medium">
              <span>Company / Organization Name</span>
              <input
                type="text"
                value={orgName}
                onChange={(e) => setOrgName(e.target.value)}
                placeholder="Meghna Bank PLC"
                className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
              />
            </label>
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="block space-y-1 text-sm font-medium">
                <span>Industry</span>
                <select
                  value={industry}
                  onChange={(e) => setIndustry(e.target.value)}
                  className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
                >
                  <option>Bank / MFS</option>
                  <option>Telecom</option>
                  <option>E-commerce</option>
                  <option>Hospital / Clinic</option>
                  <option>SME / Support</option>
                </select>
              </label>
              <label className="block space-y-1 text-sm font-medium">
                <span>Default Timezone</span>
                <select
                  value={timezone}
                  onChange={(e) => setTimezone(e.target.value)}
                  className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
                >
                  <option value="Asia/Dhaka">Asia/Dhaka (BST, UTC+6)</option>
                  <option value="UTC">UTC</option>
                </select>
              </label>
            </div>
          </div>
        )}

        {step === 1 && (
          <div className="space-y-3">
            <p className="text-sm text-[#475569]">
              Choose the default voice language preset for your AI agents.
            </p>
            <div className="grid gap-3 sm:grid-cols-3">
              {[
                { id: "bn-BD", title: "Bangla (bn-BD)", desc: "Azure Nabanita / Pradeep + Deepgram Nova-3" },
                { id: "banglish", title: "Banglish Auto", desc: "Gemini Live native code-switching" },
                { id: "en-US", title: "English", desc: "Global English low-latency preset" },
              ].map((preset) => (
                <button
                  key={preset.id}
                  type="button"
                  onClick={() => setLanguage(preset.id)}
                  className={`rounded-xl border p-4 text-left transition-colors ${
                    language === preset.id
                      ? "border-[#0F766E] bg-[#F0FDFA]"
                      : "border-[#E2E8F0] hover:bg-[#F8FAFC]"
                  }`}
                >
                  <div className="text-sm font-semibold">{preset.title}</div>
                  <div className="mt-1 text-xs text-[#475569]">{preset.desc}</div>
                </button>
              ))}
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="space-y-3 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4">
            <div className="text-sm font-semibold">Bangladesh IPTSP SIP Trunk Setup</div>
            <p className="text-sm text-[#475569]">
              You can configure your BTRC-licensed IPTSP SIP trunk and +880 DIDs in{" "}
              <span className="font-medium text-[#0F172A]">Settings → Telephony</span> right after
              onboarding, or test immediately via browser WebRTC.
            </p>
          </div>
        )}

        {step === 3 && (
          <div className="space-y-4">
            <p className="text-sm text-[#475569]">
              Optionally invite your first Supervisor, Agent, or Analyst (you can invite more later).
            </p>
            <div className="grid gap-3 sm:grid-cols-3">
              <input
                type="email"
                value={inviteEmail}
                onChange={(e) => setInviteEmail(e.target.value)}
                placeholder="karim@meghnabank.com.bd"
                className="sm:col-span-2 rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
              />
              <select
                value={inviteRole}
                onChange={(e) => setInviteRole(e.target.value as "SUPERVISOR" | "AGENT" | "ANALYST")}
                className="rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
              >
                <option value="AGENT">AGENT</option>
                <option value="SUPERVISOR">SUPERVISOR</option>
                <option value="ANALYST">ANALYST</option>
              </select>
            </div>
          </div>
        )}

        <div className="flex items-center justify-between border-t border-[#E2E8F0] pt-4">
          <button
            type="button"
            disabled={step === 0}
            onClick={() => setStep((s) => Math.max(0, s - 1))}
            className="rounded-lg border border-[#CBD5E1] bg-white px-4 py-2 text-sm font-semibold text-[#0F172A] disabled:opacity-40"
          >
            Back
          </button>

          {step < STEPS.length - 1 ? (
            <button
              type="button"
              onClick={() => setStep((s) => s + 1)}
              className="rounded-lg bg-[#0F766E] px-5 py-2 text-sm font-semibold text-white hover:bg-[#115E59]"
            >
              Continue
            </button>
          ) : (
            <button
              type="button"
              disabled={saving}
              onClick={finishOnboarding}
              className="rounded-lg bg-[#0F766E] px-5 py-2 text-sm font-semibold text-white hover:bg-[#115E59] disabled:opacity-60"
            >
              {saving ? "Finishing…" : "Finish & Open Dashboard"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
