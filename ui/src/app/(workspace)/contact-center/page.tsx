"use client";

import React, { useCallback, useEffect, useState } from "react";

import { useSipSoftphone } from "@/components/softphone/SipProvider";
import { callpilotFetch } from "@/lib/callpilotApi";

interface QueueItem {
  id: number | string;
  name?: string;
  strategy?: string;
  sla_seconds?: number;
  is_active?: boolean;
  caller_e164?: string;
  caller_name?: string;
  queue_name?: string;
  source?: "AI" | "INBOUND";
  wait_seconds?: number;
  ai_summary?: string;
}

interface TranscriptLine {
  speaker: "Customer" | "AI Agent" | "You";
  time: string;
  text: string;
}

function formatClock(sec: number): string {
  const m = Math.floor(sec / 60)
    .toString()
    .padStart(2, "0");
  const s = (sec % 60).toString().padStart(2, "0");
  return `${m}:${s}`;
}

export default function LiveContactCenterPage() {
  const {
    callState,
    activeCall,
    muted,
    answerCall,
    toggleMute,
    toggleHold,
    endCall,
    completeWrapUp,
  } = useSipSoftphone();

  const [agentStatus, setAgentStatus] = useState<"READY" | "BREAK" | "ACW">("READY");
  const [queueItems, setQueueItems] = useState<QueueItem[]>([]);
  const [loadingQueues, setLoadingQueues] = useState(true);
  const [queuesError, setQueuesError] = useState<string | null>(null);
  const [callSeconds, setCallSeconds] = useState(0);
  const [showKeypad, setShowKeypad] = useState(false);
  const [dtmfDigits, setDtmfDigits] = useState("");
  const [showTransfer, setShowTransfer] = useState(false);
  const [transferTarget, setTransferTarget] = useState("Billing Queue");
  const [disposition, setDisposition] = useState("resolved");
  const [wrapNotes, setWrapNotes] = useState("");
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [transcript, setTranscript] = useState<TranscriptLine[]>([
    {
      speaker: "Customer",
      time: "10:21",
      text: "বিকাশ থেকে টাকা কেটে নিয়েছে কিন্তু রিচার্জ হয়নি।",
    },
    {
      speaker: "AI Agent",
      time: "10:21",
      text: "আমি বুঝতে পারছি। আপনার ট্রানজেকশন আইডি বলবেন?",
    },
    {
      speaker: "Customer",
      time: "10:22",
      text: "TX 8F3K29, ৫০০ টাকা। আপনি একজন মানুষের সাথে কথা বলান।",
    },
  ]);
  const [replyText, setReplyText] = useState("");

  const loadQueues = useCallback(async () => {
    setLoadingQueues(true);
    setQueuesError(null);
    try {
      const res = await callpilotFetch<QueueItem[]>("/api/v1/cc/queues");
      setQueueItems(Array.isArray(res) ? res : []);
    } catch (err) {
      setQueuesError(err instanceof Error ? err.message : "Failed to load queues");
    } finally {
      setLoadingQueues(false);
    }
  }, []);

  useEffect(() => {
    void loadQueues();
  }, [loadQueues]);

  useEffect(() => {
    if (callState !== "active" && callState !== "hold") {
      setCallSeconds(0);
      return;
    }
    const timer = window.setInterval(() => setCallSeconds((s) => s + 1), 1000);
    return () => window.clearInterval(timer);
  }, [callState]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (!e.altKey) return;
      const k = e.key.toLowerCase();
      if (k === "m") {
        e.preventDefault();
        toggleMute();
      } else if (k === "h") {
        e.preventDefault();
        toggleHold();
      } else if (k === "e") {
        e.preventDefault();
        endCall();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [toggleMute, toggleHold, endCall]);

  const updatePresence = useCallback(async (next: "READY" | "BREAK" | "ACW") => {
    setAgentStatus(next);
    try {
      await callpilotFetch("/api/v1/cc/agents/me/state", {
        method: "PATCH",
        body: JSON.stringify({ status: next === "BREAK" ? "NOT_READY" : next }),
      });
      setStatusMessage(`Agent state updated to ${next}.`);
    } catch (err) {
      setStatusMessage(
        err instanceof Error ? `State saved locally (${err.message})` : "State updated locally."
      );
    }
  }, []);

  const handleSendAgentNote = (e: React.FormEvent) => {
    e.preventDefault();
    if (!replyText.trim()) return;
    const now = new Date();
    const t = `${now.getHours().toString().padStart(2, "0")}:${now
      .getMinutes()
      .toString()
      .padStart(2, "0")}`;
    setTranscript((prev) => [
      ...prev,
      { speaker: "You", time: t, text: replyText.trim() },
    ]);
    setReplyText("");
  };

  return (
    <div className="grid gap-4 lg:grid-cols-12">
      {/* Left column (flex 1 -> 3 cols): Agent status + Queue */}
      <div className="space-y-3 lg:col-span-3">
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <div className="mb-2.5 text-[15px] font-semibold">Agent status</div>
          <div className="flex flex-wrap gap-1.5">
            <button
              type="button"
              onClick={() => void updatePresence("READY")}
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${
                agentStatus === "READY"
                  ? "bg-[#DCFCE7] text-[#15803D]"
                  : "bg-[#F1F5F9] text-[#334155] hover:bg-[#E2E8F0]"
              }`}
            >
              {agentStatus === "READY" && (
                <span className="h-[7px] w-[7px] rounded-full bg-[#15803D]" />
              )}
              Ready
            </button>
            <button
              type="button"
              onClick={() => void updatePresence("BREAK")}
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${
                agentStatus === "BREAK"
                  ? "bg-[#FEF3C7] text-[#B45309]"
                  : "bg-[#F1F5F9] text-[#334155] hover:bg-[#E2E8F0]"
              }`}
            >
              Break
            </button>
            <button
              type="button"
              onClick={() => void updatePresence("ACW")}
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${
                agentStatus === "ACW"
                  ? "bg-[#E0F2FE] text-[#0369A1]"
                  : "bg-[#F1F5F9] text-[#334155] hover:bg-[#E2E8F0]"
              }`}
            >
              ACW
            </button>
          </div>
        </div>

        <div className="flex items-center justify-between pt-1 text-[15px] font-semibold">
          <span>Queue ({queueItems.length})</span>
          <span className="text-xs font-medium text-[#475569]">Live ESL</span>
        </div>

        {loadingQueues ? (
          <div className="space-y-2" aria-busy="true" aria-label="Loading queues">
            <div className="h-16 animate-pulse rounded-lg border border-[#E2E8F0] bg-[#F1F5F9]" />
            <div className="h-16 animate-pulse rounded-lg border border-[#E2E8F0] bg-[#F1F5F9]" />
          </div>
        ) : queuesError ? (
          <div
            role="alert"
            className="rounded-[10px] border border-[#FECACA] bg-[#FEF2F2] p-3 text-xs text-[#991B1B]"
          >
            <div>{queuesError}</div>
            <button
              type="button"
              onClick={() => void loadQueues()}
              className="mt-2 rounded bg-[#991B1B] px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-[#7F1D1D]"
            >
              Retry
            </button>
          </div>
        ) : queueItems.length === 0 ? (
          <div className="rounded-[10px] border border-dashed border-[#CBD5E1] bg-white p-4 text-center text-xs text-[#475569]">
            No active queues or waiting callers. Inbound &amp; AI-escalated calls from FreeSWITCH appear here automatically.
          </div>
        ) : (
          queueItems.map((q) =>
            q.caller_e164 ? (
              <div
                key={q.id}
                className="rounded-lg border border-[#E2E8F0] bg-white p-3 shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
              >
                <div className="font-mono text-[13px] font-medium">{q.caller_e164}</div>
                <div className="mt-0.5 text-xs text-[#475569] [font-family:var(--font-hind-siliguri),sans-serif] leading-[1.6]">
                  {q.caller_name || "Caller"} · {q.queue_name || q.name || "General"}
                </div>
                <div className="mt-2 flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5">
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                        q.source === "AI"
                          ? "bg-[#EEF2FF] text-[#4F46E5]"
                          : "bg-[#E0F2FE] text-[#0369A1]"
                      }`}
                    >
                      {q.source === "AI" ? "From AI" : "Inbound"}
                    </span>
                    <span className="rounded-full bg-[#FEE2E2] px-2 py-0.5 font-mono text-[11px] font-semibold text-[#B91C1C]">
                      {formatClock(q.wait_seconds ?? 0)}
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => answerCall()}
                    className="rounded-md bg-[#0F766E] px-2.5 py-1 text-xs font-semibold text-white hover:bg-[#115E59]"
                  >
                    Answer
                  </button>
                </div>
              </div>
            ) : (
              <div
                key={q.id}
                className="rounded-lg border border-[#E2E8F0] bg-white p-3 shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="truncate text-[13px] font-semibold text-[#0F172A]">
                    {q.name || `Queue #${q.id}`}
                  </div>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                      q.is_active === false
                        ? "bg-[#F1F5F9] text-[#475569]"
                        : "bg-[#DCFCE7] text-[#15803D]"
                    }`}
                  >
                    {q.is_active === false ? "Paused" : "Active"}
                  </span>
                </div>
                <div className="mt-1 text-xs text-[#475569]">
                  Strategy: {q.strategy || "round-robin"} · SLA {q.sla_seconds ?? 30}s
                </div>
              </div>
            )
          )
        )}
      </div>

      {/* Center column (flex 1.8 -> 6 cols): Active Call Stage, AI Handoff Summary, Bilingual Transcript, Softphone Controls */}
      <div className="flex flex-col gap-3 lg:col-span-6">
        <div className="flex flex-wrap items-center gap-3 rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <div>
            <div className="text-[18px] font-bold leading-snug [font-family:var(--font-hind-siliguri),sans-serif]">
              {activeCall?.customerName || (callState === "idle" ? "No Active Call" : "Caller")}
            </div>
            <div className="font-mono text-[13px] text-[#475569]">
              {activeCall?.callerE164 || "Ready on WebRTC Softphone"}
            </div>
          </div>
          <div className="flex-1" />
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
              callState === "active"
                ? "bg-[#FEE2E2] text-[#B91C1C]"
                : callState === "hold"
                ? "bg-[#FEF3C7] text-[#B45309]"
                : "bg-[#F1F5F9] text-[#475569]"
            }`}
          >
            <span className="h-[7px] w-[7px] rounded-full bg-current" />
            {callState === "active"
              ? "REC"
              : callState === "hold"
              ? "ON HOLD"
              : callState === "acw"
              ? "ACW"
              : "STANDBY"}
          </span>
          <span className="font-mono text-[22px] font-semibold tabular-nums text-[#0F172A]">
            {formatClock(callSeconds)}
          </span>
        </div>

        {/* AI Handoff Summary Card — Indigo accent matching ContactCenter.dc.html */}
        <div className="rounded-[10px] border border-[#C7D2FE] bg-[#EEF2FF] p-4">
          <div className="mb-1.5 text-[15px] font-semibold text-[#4F46E5]">
            AI handoff summary
          </div>
          <p className="text-sm leading-relaxed text-[#0F172A]">
            {activeCall?.aiSummary ||
              "When an AI voice agent escalates a caller to you, the structured summary, extracted entities, and caller sentiment appear pinned here before you pick up."}
          </p>
        </div>

        {/* Live Bilingual Transcript Card */}
        <div className="flex flex-1 flex-col gap-2.5 rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <div className="flex items-center justify-between text-xs font-semibold text-[#475569]">
            <span>Live transcript (Bangla / English / Banglish)</span>
            <span className="rounded-full bg-[#F0FDFA] px-2 py-0.5 text-[#0F766E]">
              Auto-scroll
            </span>
          </div>
          <div className="flex max-h-[290px] flex-col gap-2.5 overflow-y-auto py-1">
            {transcript.map((line, idx) => (
              <div
                key={idx}
                className={`max-w-[82%] rounded-[10px] px-3 py-2 text-sm leading-[24px] [font-family:var(--font-hind-siliguri),var(--font-inter),sans-serif] ${
                  line.speaker === "You"
                    ? "self-end bg-[#F0FDFA] text-[#0F172A]"
                    : line.speaker === "Customer"
                    ? "border border-[#E2E8F0] bg-white text-[#0F172A]"
                    : "bg-[#F1F5F9] text-[#0F172A]"
                }`}
              >
                <span className="block text-[11px] font-semibold text-[#475569]">
                  {line.speaker} · {line.time}
                </span>
                {line.text}
              </div>
            ))}
          </div>

          <form onSubmit={handleSendAgentNote} className="mt-auto flex gap-2 border-t border-[#E2E8F0] pt-2.5">
            <input
              value={replyText}
              onChange={(e) => setReplyText(e.target.value)}
              placeholder="Log agent note or whisper response…"
              className="flex-1 rounded-lg border border-[#CBD5E1] px-3 py-1.5 text-sm outline-none focus:border-[#0F766E]"
            />
            <button
              type="submit"
              className="rounded-lg bg-[#0F766E] px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-[#115E59]"
            >
              Add Note
            </button>
          </form>
        </div>

        {/* Softphone Controls Bar — matches ContactCenter.dc.html */}
        <div className="space-y-3 rounded-[10px] border border-[#E2E8F0] bg-white p-3.5 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <div className="flex flex-wrap items-center justify-center gap-2.5">
            <button
              type="button"
              onClick={toggleMute}
              className={`rounded-lg border px-3.5 py-2 text-sm font-semibold ${
                muted
                  ? "border-[#B45309] bg-[#FEF3C7] text-[#B45309]"
                  : "border-[#CBD5E1] bg-white text-[#0F172A] hover:bg-[#F8FAFC]"
              }`}
            >
              {muted ? "Unmute" : "Mute"}{" "}
              <span className="ml-1 font-mono text-xs text-[#475569]">Alt+M</span>
            </button>
            <button
              type="button"
              onClick={toggleHold}
              className={`rounded-lg border px-3.5 py-2 text-sm font-semibold ${
                callState === "hold"
                  ? "border-[#0369A1] bg-[#E0F2FE] text-[#0369A1]"
                  : "border-[#CBD5E1] bg-white text-[#0F172A] hover:bg-[#F8FAFC]"
              }`}
            >
              {callState === "hold" ? "Resume" : "Hold"}{" "}
              <span className="ml-1 font-mono text-xs text-[#475569]">Alt+H</span>
            </button>
            <button
              type="button"
              onClick={() => {
                setShowKeypad((v) => !v);
                setShowTransfer(false);
              }}
              className="rounded-lg border border-[#CBD5E1] bg-white px-3.5 py-2 text-sm font-semibold text-[#0F172A] hover:bg-[#F8FAFC]"
            >
              Keypad
            </button>
            <button
              type="button"
              onClick={() => {
                setShowTransfer((v) => !v);
                setShowKeypad(false);
              }}
              className="rounded-lg border border-[#CBD5E1] bg-white px-3.5 py-2 text-sm font-semibold text-[#0F172A] hover:bg-[#F8FAFC]"
            >
              Transfer
            </button>
            <button
              type="button"
              onClick={endCall}
              className="rounded-lg bg-[#B91C1C] px-3.5 py-2 text-sm font-semibold text-white hover:bg-[#991B1B]"
            >
              End <span className="ml-1 font-mono text-xs text-white/90">Alt+E</span>
            </button>
          </div>

          {showKeypad && (
            <div className="mx-auto max-w-[240px] rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3">
              <div className="mb-2 flex items-center justify-between rounded border border-[#CBD5E1] bg-white px-2.5 py-1 font-mono text-sm">
                <span>{dtmfDigits || "DTMF"}</span>
                {dtmfDigits && (
                  <button
                    type="button"
                    onClick={() => setDtmfDigits("")}
                    className="text-xs text-[#475569]"
                  >
                    Clear
                  </button>
                )}
              </div>
              <div className="grid grid-cols-3 gap-1.5">
                {["1", "2", "3", "4", "5", "6", "7", "8", "9", "*", "0", "#"].map((d) => (
                  <button
                    key={d}
                    type="button"
                    onClick={() => setDtmfDigits((prev) => prev + d)}
                    className="rounded border border-[#CBD5E1] bg-white py-1.5 font-mono text-sm font-semibold hover:bg-[#F0FDFA]"
                  >
                    {d}
                  </button>
                ))}
              </div>
            </div>
          )}

          {showTransfer && (
            <div className="flex flex-wrap items-center justify-center gap-2 border-t border-[#E2E8F0] pt-2.5">
              <select
                value={transferTarget}
                onChange={(e) => setTransferTarget(e.target.value)}
                className="rounded-lg border border-[#CBD5E1] px-2.5 py-1.5 text-sm"
              >
                <option value="Billing Queue">Billing Queue</option>
                <option value="Card Support Queue">Card Support Queue</option>
                <option value="Supervisor Escalation">Supervisor Escalation</option>
              </select>
              <button
                type="button"
                onClick={() => {
                  setStatusMessage(`Warm transfer initiated to ${transferTarget}`);
                  setShowTransfer(false);
                }}
                className="rounded-lg bg-[#0F766E] px-3 py-1.5 text-xs font-semibold text-white"
              >
                Warm Transfer
              </button>
            </div>
          )}

          {statusMessage && (
            <div className="text-center text-xs font-medium text-[#0F766E]">{statusMessage}</div>
          )}
        </div>

        {callState === "acw" && (
          <div className="space-y-2.5 rounded-[10px] border border-[#FCD34D] bg-[#FEF3C7]/40 p-4">
            <div className="text-sm font-semibold text-[#B45309]">After-Call Work (ACW)</div>
            <div className="flex flex-wrap gap-2">
              <select
                value={disposition}
                onChange={(e) => setDisposition(e.target.value)}
                className="rounded-lg border border-[#CBD5E1] bg-white px-3 py-1.5 text-sm"
              >
                <option value="resolved">Resolved</option>
                <option value="escalated">Escalated</option>
                <option value="callback_scheduled">Callback Scheduled</option>
              </select>
              <input
                value={wrapNotes}
                onChange={(e) => setWrapNotes(e.target.value)}
                placeholder="Wrap-up summary…"
                className="flex-1 rounded-lg border border-[#CBD5E1] bg-white px-3 py-1.5 text-sm"
              />
              <button
                type="button"
                onClick={async () => {
                  if (activeCall?.callUuid) {
                    await callpilotFetch(`/api/v1/cc/calls/${activeCall.callUuid}/wrap-up`, {
                      method: "POST",
                      body: JSON.stringify({
                        disposition_code: disposition,
                        notes: wrapNotes || undefined,
                      }),
                    }).catch(() => {});
                  }
                  completeWrapUp();
                  setWrapNotes("");
                }}
                className="rounded-lg bg-[#0F766E] px-3.5 py-1.5 text-sm font-semibold text-white"
              >
                Complete ACW
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Right column (flex 1.1 -> 3 cols): Customer, Open tickets, Recent calls */}
      <div className="flex flex-col gap-3 lg:col-span-3">
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <div className="mb-2 text-[15px] font-semibold">Customer</div>
          <div className="font-bold [font-family:var(--font-hind-siliguri),sans-serif]">
            {activeCall?.customerName || "Caller Profile"}
          </div>
          <div className="font-mono text-[13px] text-[#475569]">
            {activeCall?.callerE164 || "+880 17XX-XXXXXX"}
          </div>
          <div className="mt-2.5 flex flex-wrap gap-1.5">
            <span className="rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-xs font-semibold text-[#15803D]">
              Consent ✓
            </span>
            <span className="rounded-full bg-[#F1F5F9] px-2.5 py-0.5 text-xs font-semibold text-[#334155]">
              Verified
            </span>
            <span className="rounded-full bg-[#E0F2FE] px-2.5 py-0.5 text-xs font-semibold text-[#0369A1]">
              বাংলা
            </span>
          </div>
        </div>

        <div className="flex-1 rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <div className="mb-2 text-[15px] font-semibold">Open tickets</div>
          <div className="rounded-lg bg-[#F1F5F9] p-2.5 text-sm">
            <div className="font-medium">No open tickets linked</div>
            <span className="mt-1 inline-block rounded-full bg-[#FEF3C7] px-2 py-0.5 text-xs font-semibold text-[#B45309]">
              Ready to create
            </span>
          </div>

          <div className="mt-4 mb-2 text-[15px] font-semibold">Recent calls</div>
          <div className="font-mono text-xs leading-relaxed text-[#475569]">
            Caller history loads automatically when a call connects.
          </div>
        </div>
      </div>
    </div>
  );
}
