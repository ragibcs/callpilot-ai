"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { type Invitation, Registerer, SessionState, UserAgent } from "sip.js";

import { callpilotFetch } from "@/lib/callpilotApi";

export type SoftphoneCallState = "idle" | "ringing" | "active" | "hold" | "acw";

export interface ActiveCallSession {
  callUuid: string;
  callerE164: string;
  customerName?: string;
  queueName?: string;
  aiSummary?: string;
  transcript?: Array<{ speaker: string; text: string }>;
  sentiment?: "positive" | "neutral" | "negative";
  startedAt?: number;
}

interface SipContextValue {
  callState: SoftphoneCallState;
  activeCall: ActiveCallSession | null;
  muted: boolean;
  wssConnected: boolean;
  registerSip: (config: { wssUrl: string; sipUri: string; password: string }) => Promise<void>;
  simulateIncoming: (session: ActiveCallSession) => void;
  answerCall: () => void;
  toggleMute: () => void;
  toggleHold: () => void;
  endCall: () => void;
  completeWrapUp: () => void;
}

const SipContext = createContext<SipContextValue | null>(null);

export function SipProvider({ children }: { children: React.ReactNode }) {
  const existingContext = useContext(SipContext);
  if (existingContext) {
    return <>{children}</>;
  }
  return <SipProviderInner>{children}</SipProviderInner>;
}

function SipProviderInner({ children }: { children: React.ReactNode }) {
  const pathname = usePathname() || "";
  const [callState, setCallState] = useState<SoftphoneCallState>("idle");
  const [activeCall, setActiveCall] = useState<ActiveCallSession | null>(null);
  const [muted, setMuted] = useState(false);
  const [wssConnected, setWssConnected] = useState(false);

  const uaRef = useRef<UserAgent | null>(null);
  const invitationRef = useRef<Invitation | null>(null);
  const remoteAudioRef = useRef<HTMLAudioElement | null>(null);

  const attachRemoteAudio = useCallback((invitation: Invitation) => {
    try {
      const sdh = invitation.sessionDescriptionHandler as
        | { peerConnection?: RTCPeerConnection }
        | undefined;
      const pc = sdh?.peerConnection;
      if (!pc || !remoteAudioRef.current) return;
      const stream = new MediaStream();
      pc.getReceivers().forEach((receiver) => {
        if (receiver.track) stream.addTrack(receiver.track);
      });
      remoteAudioRef.current.srcObject = stream;
      void remoteAudioRef.current.play().catch(() => {});
    } catch {
      // ignore audio attach errors in headless/test environments
    }
  }, []);

  const registerSip = useCallback(
    async ({ wssUrl, sipUri, password }: { wssUrl: string; sipUri: string; password: string }) => {
      const uri = UserAgent.makeURI(sipUri);
      if (!uri) throw new Error("Invalid SIP URI");
      const ua = new UserAgent({
        uri,
        authorizationPassword: password,
        transportOptions: { server: wssUrl },
        delegate: {
          onInvite: (invitation: Invitation) => {
            invitationRef.current = invitation;
            const caller = invitation.remoteIdentity.uri.user || "Unknown";
            setActiveCall({
              callUuid: invitation.id,
              callerE164: caller,
            });
            setCallState("ringing");
            invitation.stateChange.addListener((state) => {
              if (state === SessionState.Established) {
                attachRemoteAudio(invitation);
                setCallState("active");
              } else if (state === SessionState.Terminated) {
                if (remoteAudioRef.current) remoteAudioRef.current.srcObject = null;
                invitationRef.current = null;
                setCallState("acw");
              }
            });
          },
        },
      });
      await ua.start();
      const registerer = new Registerer(ua);
      await registerer.register();
      uaRef.current = ua;
      setWssConnected(true);
    },
    [attachRemoteAudio]
  );

  useEffect(() => {
    return () => {
      uaRef.current?.stop().catch(() => {});
    };
  }, []);

  const simulateIncoming = useCallback((session: ActiveCallSession) => {
    setActiveCall(session);
    setCallState("ringing");
  }, []);

  const answerCall = useCallback(() => {
    if (invitationRef.current) {
      invitationRef.current.accept().catch(() => {});
    }
    setActiveCall((prev) => (prev ? { ...prev, startedAt: Date.now() } : prev));
    setCallState("active");
  }, []);

  const toggleMute = useCallback(() => {
    setMuted((prev) => {
      const next = !prev;
      const sdh = invitationRef.current?.sessionDescriptionHandler as
        | { peerConnection?: RTCPeerConnection }
        | undefined;
      sdh?.peerConnection?.getSenders().forEach((sender) => {
        if (sender.track && sender.track.kind === "audio") {
          sender.track.enabled = !next;
        }
      });
      if (activeCall?.callUuid) {
        void callpilotFetch(`/api/v1/cc/calls/${activeCall.callUuid}/mute?mute=${next}`, {
          method: "POST",
        }).catch(() => {});
      }
      return next;
    });
  }, [activeCall?.callUuid]);

  const toggleHold = useCallback(() => {
    setCallState((s) => {
      const next = s === "active" ? "hold" : s === "hold" ? "active" : s;
      const onHold = next === "hold";
      const sdh = invitationRef.current?.sessionDescriptionHandler as
        | { peerConnection?: RTCPeerConnection }
        | undefined;
      sdh?.peerConnection?.getSenders().forEach((sender) => {
        if (sender.track && sender.track.kind === "audio") {
          sender.track.enabled = !onHold;
        }
      });
      if (activeCall?.callUuid && (next === "hold" || next === "active")) {
        void callpilotFetch(`/api/v1/cc/calls/${activeCall.callUuid}/hold?hold=${onHold}`, {
          method: "POST",
        }).catch(() => {});
      }
      return next;
    });
  }, [activeCall?.callUuid]);

  const endCall = useCallback(() => {
    if (invitationRef.current) {
      invitationRef.current.bye().catch(() => {});
      invitationRef.current = null;
    }
    setMuted(false);
    setCallState("acw");
  }, []);

  const completeWrapUp = useCallback(() => {
    setActiveCall(null);
    setCallState("idle");
  }, []);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (!e.altKey) return;
      const key = e.key.toLowerCase();
      if (key === "a" && callState === "ringing") {
        e.preventDefault();
        answerCall();
      } else if (key === "m" && (callState === "active" || callState === "hold")) {
        e.preventDefault();
        toggleMute();
      } else if (key === "h" && (callState === "active" || callState === "hold")) {
        e.preventDefault();
        toggleHold();
      } else if (key === "e" && (callState === "active" || callState === "hold")) {
        e.preventDefault();
        endCall();
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [answerCall, callState, endCall, toggleHold, toggleMute]);

  const showFloatingDock =
    activeCall !== null &&
    (callState === "active" || callState === "hold" || callState === "ringing") &&
    !pathname.startsWith("/contact-center");

  return (
    <SipContext.Provider
      value={{
        callState,
        activeCall,
        muted,
        wssConnected,
        registerSip,
        simulateIncoming,
        answerCall,
        toggleMute,
        toggleHold,
        endCall,
        completeWrapUp,
      }}
    >
      {children}
      <audio ref={remoteAudioRef} autoPlay playsInline className="hidden" />

      {showFloatingDock && activeCall && (
        <div
          role="region"
          aria-label="Active call controls"
          className="fixed bottom-4 right-4 z-50 flex items-center gap-3 rounded-xl border border-[#0F766E] bg-white px-4 py-2.5 shadow-lg"
        >
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#FEE2E2] px-2 py-0.5 text-xs font-semibold text-[#B91C1C]">
            <span className="h-2 w-2 rounded-full bg-[#B91C1C]" />
            REC
          </span>
          <div className="text-xs">
            <div className="font-mono font-semibold text-[#0F172A]">{activeCall.callerE164}</div>
            <div className="text-[#475569]">{callState === "hold" ? "On Hold" : "Live Call"}</div>
          </div>
          <button
            type="button"
            onClick={toggleMute}
            className="rounded-lg border border-[#CBD5E1] px-2.5 py-1 text-xs font-semibold"
          >
            {muted ? "Unmute" : "Mute"}
          </button>
          <button
            type="button"
            onClick={toggleHold}
            className="rounded-lg border border-[#CBD5E1] px-2.5 py-1 text-xs font-semibold"
          >
            {callState === "hold" ? "Resume" : "Hold"}
          </button>
          <Link
            href="/contact-center"
            className="rounded-lg bg-[#0F766E] px-2.5 py-1 text-xs font-semibold text-white"
          >
            Return to Call
          </Link>
          <button
            type="button"
            onClick={endCall}
            className="rounded-lg bg-[#B91C1C] px-2.5 py-1 text-xs font-semibold text-white"
          >
            End
          </button>
        </div>
      )}
    </SipContext.Provider>
  );
}

export function useSipSoftphone(): SipContextValue {
  const ctx = useContext(SipContext);
  if (!ctx) throw new Error("useSipSoftphone must be used within SipProvider");
  return ctx;
}
