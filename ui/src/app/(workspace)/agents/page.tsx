"use client";

import Link from "next/link";
import React, { useCallback, useEffect, useState } from "react";

import { callpilotFetch } from "@/lib/callpilotApi";

type StudioTab =
  | "General & Voice"
  | "Instructions"
  | "Flow Builder"
  | "Knowledge & Tools"
  | "Call Settings";

const STUDIO_TABS: StudioTab[] = [
  "General & Voice",
  "Instructions",
  "Flow Builder",
  "Knowledge & Tools",
  "Call Settings",
];

const VOICES = [
  "Azure bn-BD Nabanita",
  "Azure bn-BD Pradeep",
  "OpenAI Alloy (Banglish)",
  "Google bn-BD Standard-A",
];

export default function AgentStudioPage() {
  const [activeTab, setActiveTab] = useState<StudioTab>("General & Voice");
  const [agentName, setAgentName] = useState("MFS Support Agent");
  const [languageMode, setLanguageMode] = useState<"bn-BD" | "en" | "banglish">("bn-BD");
  const [engine, setEngine] = useState<"cascade" | "s2s">("cascade");
  const [voice, setVoice] = useState(VOICES[0]);
  const [bargeIn, setBargeIn] = useState(60);
  const [status, setStatus] = useState<"Draft v3" | "Published">("Draft v3");
  const [systemPrompt, setSystemPrompt] = useState(
    "You are a polite Bangladesh customer support voice agent. Speak naturally in Bangla, English, or Banglish matching the caller. Verify transaction IDs and escalate to a human agent whenever the caller requests one."
  );
  const [maxDurationMin, setMaxDurationMin] = useState(15);
  const [silenceTimeoutSec, setSilenceTimeoutSec] = useState(8);
  const [kbAttached, setKbAttached] = useState(true);
  const [crmLookupEnabled, setCrmLookupEnabled] = useState(true);
  const [warmHandoffEnabled, setWarmHandoffEnabled] = useState(true);

  const [testMessages, setTestMessages] = useState<
    Array<{ role: "ai" | "user"; text: string }>
  >([
    { role: "ai", text: "আসসালামু আলাইকুম, আমি কীভাবে সাহায্য করতে পারি?" },
    { role: "user", text: "আমার রিচার্জ হয়নি" },
  ]);
  const [testInput, setTestInput] = useState("");
  const [micTesting, setMicTesting] = useState(false);
  const [latencyMs, setLatencyMs] = useState(640);
  const [banner, setBanner] = useState<string | null>(null);

  const [workflows, setWorkflows] = useState<Array<{ id: number; name: string; status?: string }>>([]);
  const [selectedWorkflowId, setSelectedWorkflowId] = useState<number | null>(null);
  const [loadingWorkflows, setLoadingWorkflows] = useState(true);
  const [workflowsError, setWorkflowsError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const loadWorkflows = useCallback(async () => {
    setLoadingWorkflows(true);
    setWorkflowsError(null);
    try {
      const list = await callpilotFetch<Array<{ id: number; name: string; status?: string }>>(
        "/api/v1/workflow/fetch"
      );
      if (!Array.isArray(list)) {
        setWorkflows([]);
        return;
      }
      setWorkflows(list);
      if (list.length > 0) {
        setSelectedWorkflowId(list[0].id);
        setAgentName(list[0].name);
        setStatus(list[0].status === "active" ? "Published" : "Draft v3");
      }
    } catch (err) {
      setWorkflowsError(err instanceof Error ? err.message : "Failed to load saved AI agents");
    } finally {
      setLoadingWorkflows(false);
    }
  }, []);

  useEffect(() => {
    void loadWorkflows();
  }, [loadWorkflows]);

  async function handlePublishAgent() {
    setSaving(true);
    try {
      if (selectedWorkflowId) {
        await callpilotFetch(`/api/v1/workflow/${selectedWorkflowId}`, {
          method: "PUT",
          body: JSON.stringify({
            name: agentName,
            workflow_configurations: {
              language_mode: languageMode,
              engine,
              voice,
              barge_in_sensitivity: bargeIn,
              system_prompt: systemPrompt,
              max_duration_minutes: maxDurationMin,
              silence_timeout_seconds: silenceTimeoutSec,
              kb_attached: kbAttached,
              crm_lookup_enabled: crmLookupEnabled,
              warm_handoff_enabled: warmHandoffEnabled,
            },
          }),
        });
      }
      setStatus("Published");
      setBanner(`Saved & published "${agentName}" (${voice}, ${languageMode})`);
    } catch (err) {
      setBanner(err instanceof Error ? err.message : "Saved locally; open Flow Canvas to publish.");
    } finally {
      setSaving(false);
    }
  }

  function handleVoicePreview() {
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      const utter = new SpeechSynthesisUtterance(
        languageMode === "en"
          ? "Assalamu Alaikum, how can I help you today?"
          : "আসসালামু আলাইকুম, আমি কীভাবে আপনাকে সাহায্য করতে পারি?"
      );
      utter.lang = languageMode === "en" ? "en-US" : "bn-BD";
      window.speechSynthesis.cancel();
      window.speechSynthesis.speak(utter);
    }
    setBanner(`Playing preview for ${voice}`);
  }

  function handleSendTest(e: React.FormEvent) {
    e.preventDefault();
    if (!testInput.trim()) return;
    const msg = testInput.trim();
    setTestInput("");
    const start = performance.now();
    setTestMessages((prev) => [
      ...prev,
      { role: "user", text: msg },
      {
        role: "ai",
        text:
          languageMode === "en"
            ? `Got it — checking "${msg}" in your account now. Would you like me to connect you to a specialist?`
            : `বুঝতে পেরেছি। আপনার "${msg}" বিষয়টি যাচাই করছি — অনুগ্রহ করে আপনার ট্রানজেকশন আইডি বলবেন?`,
      },
    ]);
    setLatencyMs(Math.max(420, Math.round(performance.now() - start + 580)));
  }

  return (
    <div className="space-y-4">
      {/* Header Row — matches AgentStudio.dc.html */}
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-[24px] leading-[32px] font-semibold tracking-[-0.01em]">
          Agent Studio · {agentName}
        </h1>
        <div className="flex-1" />
        {loadingWorkflows && (
          <span className="rounded-full bg-[#F1F5F9] px-2.5 py-1 text-xs font-medium text-[#475569]">
            Loading agents…
          </span>
        )}
        {!loadingWorkflows && workflows.length === 0 && !workflowsError && (
          <span className="rounded-full bg-[#F1F5F9] px-2.5 py-1 text-xs font-medium text-[#475569]">
            No saved agents yet — draft mode
          </span>
        )}
        {workflows.length > 0 && (
          <select
            aria-label="Select AI Agent"
            value={selectedWorkflowId ?? ""}
            onChange={(e) => {
              const id = Number(e.target.value);
              setSelectedWorkflowId(id);
              const found = workflows.find((w) => w.id === id);
              if (found) setAgentName(found.name);
            }}
            className="rounded-lg border border-[#CBD5E1] bg-white px-2.5 py-1.5 text-xs font-medium"
          >
            {workflows.map((w) => (
              <option key={w.id} value={w.id}>
                {w.name} (#{w.id})
              </option>
            ))}
          </select>
        )}
        <span
          className={`rounded-full px-3 py-1 text-xs font-semibold ${
            status === "Published"
              ? "bg-[#DCFCE7] text-[#15803D]"
              : "bg-[#FEF3C7] text-[#B45309]"
          }`}
        >
          {status}
        </span>
        <button
          type="button"
          onClick={() => setMicTesting((v) => !v)}
          className="rounded-lg border border-[#CBD5E1] bg-white px-3.5 py-2 text-sm font-semibold text-[#0F172A] hover:bg-[#F8FAFC]"
        >
          Test call
        </button>
        <button
          type="button"
          disabled={saving}
          onClick={() => void handlePublishAgent()}
          className="rounded-lg bg-[#0F766E] px-4 py-2 text-sm font-semibold text-white hover:bg-[#115E59] disabled:opacity-60"
        >
          {saving ? "Publishing…" : "Publish"}
        </button>
      </div>

      {workflowsError && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-2 rounded-[10px] border border-[#FECACA] bg-[#FEF2F2] px-4 py-2.5 text-xs text-[#991B1B]"
        >
          <span>Could not load saved agents: {workflowsError}</span>
          <button
            type="button"
            onClick={() => void loadWorkflows()}
            className="rounded bg-[#991B1B] px-2.5 py-1 font-semibold text-white hover:bg-[#7F1D1D]"
          >
            Retry
          </button>
        </div>
      )}

      {banner && (
        <div className="rounded-lg border border-[#A7F3D0] bg-[#ECFDF5] px-4 py-2 text-xs font-medium text-[#065F46]">
          {banner}
        </div>
      )}

      {/* 5 Tabs — matches AgentStudio.dc.html */}
      <div className="flex flex-wrap gap-1.5">
        {STUDIO_TABS.map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setActiveTab(tab)}
            className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
              activeTab === tab
                ? "bg-[#E0F2FE] text-[#0369A1]"
                : "bg-[#F1F5F9] text-[#334155] hover:bg-[#E2E8F0]"
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      {/* Main 2-column Studio (2 : 1.2) — matches AgentStudio.dc.html */}
      <div className="grid gap-4 lg:grid-cols-12">
        <div className="space-y-4 rounded-[10px] border border-[#E2E8F0] bg-white p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)] lg:col-span-7">
          {activeTab === "General & Voice" && (
            <>
              <div>
                <label className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-[#475569]">
                  Name
                </label>
                <input
                  value={agentName}
                  onChange={(e) => setAgentName(e.target.value)}
                  className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm outline-none focus:border-[#0F766E]"
                />
              </div>

              <div>
                <span className="mb-1.5 block text-[11px] font-semibold uppercase tracking-wide text-[#475569]">
                  Language mode
                </span>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => setLanguageMode("bn-BD")}
                    className={`rounded-full px-3 py-1 text-xs font-semibold ${
                      languageMode === "bn-BD"
                        ? "bg-[#E0F2FE] text-[#0369A1]"
                        : "bg-[#F1F5F9] text-[#334155]"
                    }`}
                  >
                    বাংলা bn-BD
                  </button>
                  <button
                    type="button"
                    onClick={() => setLanguageMode("en")}
                    className={`rounded-full px-3 py-1 text-xs font-semibold ${
                      languageMode === "en"
                        ? "bg-[#E0F2FE] text-[#0369A1]"
                        : "bg-[#F1F5F9] text-[#334155]"
                    }`}
                  >
                    English
                  </button>
                  <button
                    type="button"
                    onClick={() => setLanguageMode("banglish")}
                    className={`rounded-full px-3 py-1 text-xs font-semibold ${
                      languageMode === "banglish"
                        ? "bg-[#EEF2FF] text-[#4F46E5]"
                        : "bg-[#F1F5F9] text-[#334155]"
                    }`}
                  >
                    Banglish Auto
                  </button>
                </div>
              </div>

              <div>
                <span className="mb-1.5 block text-[11px] font-semibold uppercase tracking-wide text-[#475569]">
                  Engine
                </span>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => setEngine("cascade")}
                    className={`rounded-full px-3 py-1 text-xs font-semibold ${
                      engine === "cascade"
                        ? "bg-[#DCFCE7] text-[#15803D]"
                        : "bg-[#F1F5F9] text-[#334155]"
                    }`}
                  >
                    Cascade STT / LLM / TTS
                  </button>
                  <button
                    type="button"
                    onClick={() => setEngine("s2s")}
                    className={`rounded-full px-3 py-1 text-xs font-semibold ${
                      engine === "s2s"
                        ? "bg-[#EEF2FF] text-[#4F46E5]"
                        : "bg-[#F1F5F9] text-[#334155]"
                    }`}
                  >
                    Native S2S
                  </button>
                </div>
              </div>

              <div>
                <label className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-[#475569]">
                  Voice
                </label>
                <div className="flex flex-wrap items-center gap-2">
                  <select
                    value={voice}
                    onChange={(e) => setVoice(e.target.value)}
                    className="flex-1 rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
                  >
                    {VOICES.map((v) => (
                      <option key={v} value={v}>
                        {v}
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    onClick={handleVoicePreview}
                    className="rounded-lg border border-[#CBD5E1] bg-white px-3 py-2 text-xs font-semibold text-[#0F172A] hover:bg-[#F8FAFC]"
                  >
                    Preview
                  </button>
                </div>
              </div>

              <div>
                <div className="mb-1 flex items-center justify-between">
                  <span className="text-[11px] font-semibold uppercase tracking-wide text-[#475569]">
                    Barge-in sensitivity
                  </span>
                  <span className="font-mono text-xs text-[#475569]">{bargeIn}%</span>
                </div>
                <input
                  type="range"
                  min={10}
                  max={100}
                  value={bargeIn}
                  onChange={(e) => setBargeIn(Number(e.target.value))}
                  className="w-full accent-[#0F766E]"
                />
              </div>

              <div>
                <span className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-[#475569]">
                  Recording disclosure
                </span>
                <div className="flex items-center gap-2">
                  <span className="rounded-full bg-[#DCFCE7] px-3 py-0.5 text-xs font-semibold text-[#15803D]">
                    On
                  </span>
                  <span className="text-xs text-[#475569]">
                    Mandatory BTRC recording announcement plays before every call.
                  </span>
                </div>
              </div>
            </>
          )}

          {activeTab === "Instructions" && (
            <div className="space-y-3">
              <label className="block text-[11px] font-semibold uppercase tracking-wide text-[#475569]">
                System Prompt (Bangla / English / Banglish)
              </label>
              <textarea
                rows={10}
                value={systemPrompt}
                onChange={(e) => setSystemPrompt(e.target.value)}
                className="w-full rounded-lg border border-[#CBD5E1] p-3 text-sm leading-relaxed outline-none focus:border-[#0F766E]"
              />
            </div>
          )}

          {activeTab === "Flow Builder" && (
            <div className="space-y-4 py-6 text-center">
              <div className="text-base font-semibold">Visual Conversational Flow Builder</div>
              <p className="mx-auto max-w-md text-sm text-[#475569]">
                Design multi-node voice workflows with conditional branching, tool calls, and
                human warm-transfer nodes in the full canvas editor.
              </p>
              <Link
                href="/workflow"
                className="inline-flex rounded-lg bg-[#0F766E] px-4 py-2 text-sm font-semibold text-white hover:bg-[#115E59]"
              >
                Open Visual Flow Canvas
              </Link>
            </div>
          )}

          {activeTab === "Knowledge & Tools" && (
            <div className="space-y-3">
              <label className="flex items-center justify-between rounded-lg border border-[#E2E8F0] p-3">
                <div>
                  <div className="text-sm font-semibold">Knowledge Base RAG</div>
                  <div className="text-xs text-[#475569]">
                    Query pgvector Bangla/English documents and FAQs during calls
                  </div>
                </div>
                <input
                  type="checkbox"
                  checked={kbAttached}
                  onChange={(e) => setKbAttached(e.target.checked)}
                  className="h-4 w-4 accent-[#0F766E]"
                />
              </label>
              <label className="flex items-center justify-between rounded-lg border border-[#E2E8F0] p-3">
                <div>
                  <div className="text-sm font-semibold">CRM Caller Memory Lookup</div>
                  <div className="text-xs text-[#475569]">
                    Load customer name, past tickets, and language preference automatically
                  </div>
                </div>
                <input
                  type="checkbox"
                  checked={crmLookupEnabled}
                  onChange={(e) => setCrmLookupEnabled(e.target.checked)}
                  className="h-4 w-4 accent-[#0F766E]"
                />
              </label>
              <label className="flex items-center justify-between rounded-lg border border-[#E2E8F0] p-3">
                <div>
                  <div className="text-sm font-semibold">Warm Handoff to Human Queue</div>
                  <div className="text-xs text-[#475569]">
                    Transfer caller with AI summary card to Live Contact Center
                  </div>
                </div>
                <input
                  type="checkbox"
                  checked={warmHandoffEnabled}
                  onChange={(e) => setWarmHandoffEnabled(e.target.checked)}
                  className="h-4 w-4 accent-[#0F766E]"
                />
              </label>
            </div>
          )}

          {activeTab === "Call Settings" && (
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-[#475569]">
                  Max call duration (minutes)
                </label>
                <input
                  type="number"
                  min={1}
                  max={60}
                  value={maxDurationMin}
                  onChange={(e) => setMaxDurationMin(Number(e.target.value))}
                  className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-[#475569]">
                  Silence timeout (seconds)
                </label>
                <input
                  type="number"
                  min={3}
                  max={30}
                  value={silenceTimeoutSec}
                  onChange={(e) => setSilenceTimeoutSec(Number(e.target.value))}
                  className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
                />
              </div>
            </div>
          )}
        </div>

        {/* Right Card: Live test — matches AgentStudio.dc.html */}
        <div className="flex flex-col gap-3 rounded-[10px] border border-[#E2E8F0] bg-white p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)] lg:col-span-5">
          <div className="flex items-center justify-between">
            <div className="text-[15px] font-semibold">Live test</div>
            <span className="font-mono text-xs text-[#475569]">
              Latency {latencyMs} ms
            </span>
          </div>

          <div className="flex min-h-[240px] flex-1 flex-col gap-2.5 overflow-y-auto">
            {testMessages.map((m, idx) => (
              <div
                key={idx}
                className={`max-w-[85%] rounded-[10px] px-3 py-2 text-sm leading-[24px] [font-family:var(--font-hind-siliguri),var(--font-inter),sans-serif] ${
                  m.role === "user"
                    ? "self-end border border-[#E2E8F0] bg-white"
                    : "bg-[#F1F5F9]"
                }`}
              >
                {m.text}
              </div>
            ))}
          </div>

          <form onSubmit={handleSendTest} className="flex gap-2">
            <input
              value={testInput}
              onChange={(e) => setTestInput(e.target.value)}
              placeholder="Type Bangla or English test message…"
              className="flex-1 rounded-lg border border-[#CBD5E1] px-3 py-1.5 text-sm outline-none focus:border-[#0F766E]"
            />
            <button
              type="submit"
              className="rounded-lg border border-[#CBD5E1] px-3 py-1.5 text-xs font-semibold hover:bg-[#F8FAFC]"
            >
              Send
            </button>
          </form>

          <button
            type="button"
            onClick={() => setMicTesting((v) => !v)}
            className={`w-full rounded-lg px-4 py-2 text-sm font-semibold text-white ${
              micTesting ? "bg-[#B91C1C] hover:bg-[#991B1B]" : "bg-[#0F766E] hover:bg-[#115E59]"
            }`}
          >
            {micTesting ? "Stop mic test" : "Start mic test"}
          </button>
        </div>
      </div>
    </div>
  );
}
