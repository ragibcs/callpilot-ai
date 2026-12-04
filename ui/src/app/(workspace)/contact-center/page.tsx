"use client";

import React, { useState } from "react";

import { useSipSoftphone } from "@/components/softphone/SipProvider";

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

  const [agentStatus, setAgentStatus] = useState<"READY" | "NOT_READY" | "ACW" | "LOGGED_OUT">(
    "READY"
  );
  const [disposition, setDisposition] = useState("resolved");
  const [wrapNotes, setWrapNotes] = useState("");
  const [leftTab, setLeftTab] = useState<"queue" | "supervisor">("queue");

  return (
    <div className="grid gap-4 xl:grid-cols-12">
      {/* Left 25% (3 cols): Queue & Agent Status / Supervisor Floor */}
      <section className="space-y-4 rounded-[10px] border border-[#E2E8F0] bg-white p-4 xl:col-span-3">
        <div className="flex items-center justify-between">
          <h2 className="text-[15px] font-semibold">Agent Presence</h2>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-xs font-semibold text-[#15803D]">
            <span className="h-1.5 w-1.5 rounded-full bg-current" />
            {agentStatus}
          </span>
        </div>

        <select
          aria-label="Agent presence status"
          value={agentStatus}
          onChange={(e) => setAgentStatus(e.target.value as typeof agentStatus)}
          className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm"
        >
          <option value="READY">Ready (Receiving Calls)</option>
          <option value="NOT_READY">Break / Not Ready</option>
          <option value="ACW">After-Call Work (ACW)</option>
          <option value="LOGGED_OUT">Offline</option>
        </select>

        <div className="flex gap-1 rounded-lg bg-[#F1F5F9] p-1 text-xs font-semibold">
          <button
            type="button"
            onClick={() => setLeftTab("queue")}
            className={`flex-1 rounded-md py-1.5 ${
              leftTab === "queue" ? "bg-white text-[#0F766E] shadow-xs" : "text-[#475569]"
            }`}
          >
            Live Queue
          </button>
          <button
            type="button"
            onClick={() => setLeftTab("supervisor")}
            className={`flex-1 rounded-md py-1.5 ${
              leftTab === "supervisor" ? "bg-white text-[#0F766E] shadow-xs" : "text-[#475569]"
            }`}
          >
            Floor Monitor
          </button>
        </div>

        {leftTab === "queue" ? (
          <div className="rounded-lg border border-dashed border-[#CBD5E1] p-4 text-center text-xs text-[#475569]">
            Waiting for incoming or AI-escalated calls…
          </div>
        ) : (
          <div className="space-y-2 text-xs text-[#475569]">
            <p>Supervisor Listen / Whisper / Barge controls appear for active team calls.</p>
          </div>
        )}
      </section>

      {/* Center 45% (5 cols): Active Call Stage, Pinned AI Summary, Bangla Transcript & ACW */}
      <section className="flex flex-col gap-4 rounded-[10px] border border-[#E2E8F0] bg-white p-4 xl:col-span-5">
        <div className="flex items-center justify-between border-b border-[#E2E8F0] pb-3">
          <div>
            <h1 className="text-lg font-semibold">
              {activeCall ? activeCall.customerName || activeCall.callerE164 : "Live Call Stage"}
            </h1>
            {activeCall && (
              <div className="font-mono text-xs text-[#475569]">{activeCall.callerE164}</div>
            )}
          </div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#FEE2E2] px-2.5 py-0.5 text-xs font-semibold text-[#B91C1C]">
            <span className="h-2 w-2 rounded-full bg-current" />
            REC Disclosure Active
          </span>
        </div>

        {activeCall?.aiSummary && (
          <div className="rounded-lg border border-[#C7D2FE] bg-[#EEF2FF] p-3">
            <div className="text-xs font-semibold text-[#4F46E5]">
              Pinned AI Handoff Summary
            </div>
            <p className="mt-1 text-sm leading-[1.6] text-[#0F172A]">{activeCall.aiSummary}</p>
          </div>
        )}

        <div className="flex flex-wrap gap-2">
          {callState === "ringing" && (
            <button
              type="button"
              onClick={answerCall}
              className="rounded-lg bg-[#15803D] px-3.5 py-2 text-xs font-semibold text-white"
            >
              Answer (Alt+A)
            </button>
          )}
          <button
            type="button"
            onClick={toggleMute}
            disabled={callState !== "active" && callState !== "hold"}
            className="rounded-lg border border-[#CBD5E1] px-3 py-2 text-xs font-semibold disabled:opacity-40"
          >
            {muted ? "Unmute (Alt+M)" : "Mute (Alt+M)"}
          </button>
          <button
            type="button"
            onClick={toggleHold}
            disabled={callState !== "active" && callState !== "hold"}
            className="rounded-lg border border-[#CBD5E1] px-3 py-2 text-xs font-semibold disabled:opacity-40"
          >
            {callState === "hold" ? "Resume (Alt+H)" : "Hold (Alt+H)"}
          </button>
          <button
            type="button"
            onClick={endCall}
            disabled={callState !== "active" && callState !== "hold"}
            className="rounded-lg bg-[#B91C1C] px-3 py-2 text-xs font-semibold text-white disabled:opacity-40"
          >
            End Call (Alt+E)
          </button>
        </div>

        <div
          aria-live="polite"
          className="flex-1 space-y-2 rounded-lg bg-[#F8FAFC] p-3 text-sm leading-[1.6]"
        >
          {activeCall?.transcript?.length ? (
            activeCall.transcript.map((line, i) => (
              <div key={i} className="rounded-lg border border-[#E2E8F0] bg-white p-2.5">
                <div className="text-[11px] font-semibold text-[#475569]">{line.speaker}</div>
                <div className="leading-[1.6]">{line.text}</div>
              </div>
            ))
          ) : (
            <div className="py-12 text-center text-xs text-[#475569]">
              Live Bangla / English / Banglish transcript will stream here during an active call.
            </div>
          )}
        </div>

        {callState === "acw" && (
          <div className="space-y-3 rounded-lg border border-[#FDE68A] bg-[#FEF3C7]/40 p-3">
            <div className="text-xs font-semibold text-[#B45309]">After-Call Work (ACW) Wrap-Up</div>
            <select
              value={disposition}
              onChange={(e) => setDisposition(e.target.value)}
              className="w-full rounded-lg border border-[#CBD5E1] bg-white px-2.5 py-1.5 text-sm"
            >
              <option value="resolved">Resolved</option>
              <option value="callback_scheduled">Callback Scheduled</option>
              <option value="escalated">Escalated to Ticket</option>
              <option value="dnd_requested">DND Opt-Out Requested</option>
            </select>
            <textarea
              rows={2}
              value={wrapNotes}
              onChange={(e) => setWrapNotes(e.target.value)}
              placeholder="Wrap-up notes…"
              className="w-full rounded-lg border border-[#CBD5E1] bg-white p-2 text-sm"
            />
            <button
              type="button"
              onClick={completeWrapUp}
              className="rounded-lg bg-[#0F766E] px-4 py-1.5 text-xs font-semibold text-white"
            >
              Complete Wrap-Up
            </button>
          </div>
        )}
      </section>

      {/* Right 30% (4 cols): CRM Screen-Pop & Notes */}
      <section className="space-y-4 rounded-[10px] border border-[#E2E8F0] bg-white p-4 xl:col-span-4">
        <h2 className="text-[15px] font-semibold">CRM Screen-Pop</h2>
        {activeCall ? (
          <div className="space-y-3 text-sm">
            <div className="rounded-lg border border-[#E2E8F0] p-3">
              <div className="font-semibold">{activeCall.customerName || "Returning Caller"}</div>
              <div className="font-mono text-xs text-[#475569]">{activeCall.callerE164}</div>
              <div className="mt-2 flex gap-1.5">
                <span className="rounded-full bg-[#DCFCE7] px-2 py-0.5 text-[11px] font-semibold text-[#15803D]">
                  Consent Verified
                </span>
                <span className="rounded-full bg-[#EEF2FF] px-2 py-0.5 text-[11px] font-semibold text-[#4F46E5]">
                  {activeCall.sentiment || "neutral"}
                </span>
              </div>
            </div>
          </div>
        ) : (
          <div className="rounded-lg border border-dashed border-[#CBD5E1] p-6 text-center text-xs text-[#475569]">
            Customer profile, recent calls, open tickets, and PDPA consent status appear
            automatically on incoming calls.
          </div>
        )}
      </section>
    </div>
  );
}
