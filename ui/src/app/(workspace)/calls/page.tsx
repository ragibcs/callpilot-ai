"use client";

import React from "react";

export default function CallHistoryPage() {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Call History & Intelligence</h1>
          <p className="text-sm text-[#475569]">
            Audited recordings (180-day+ BTRC retention lock), synced Bangla/English transcripts,
            AI summaries, and sentiment.
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-[#DCFCE7] px-3 py-1 text-xs font-semibold text-[#15803D]">
          <span className="h-2 w-2 rounded-full bg-current" />
          180d+ BTRC Retention Locked
        </span>
      </div>

      <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-8 text-center shadow-xs">
        <h2 className="text-base font-semibold">No completed calls yet</h2>
        <p className="mx-auto mt-1 max-w-md text-sm text-[#475569]">
          Completed AI and human calls appear here within 60 seconds with audio waveform playback,
          Bangla/English transcript, summary, sentiment, and BTRC CDR export.
        </p>
      </div>
    </div>
  );
}
