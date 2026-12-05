import type { ReactNode } from "react";

interface AuthShellProps {
  children: ReactNode;
  enterpriseSlot?: ReactNode;
}

export function AuthShell({ children }: AuthShellProps) {
  return (
    <div className="flex min-h-screen w-full bg-[#F8FAFC] text-[#0F172A]">
      {/* Left Brand Panel — matches Login.dc.html */}
      <aside className="hidden flex-1 flex-col justify-center gap-4 bg-[#0F766E] p-16 text-white lg:flex">
        <div className="grid h-11 w-11 place-items-center rounded-lg bg-white p-1.5 shadow-xs">
          <img
            src="/callpilot-mark.svg"
            alt="CallPilot AI"
            className="h-full w-full"
          />
        </div>
        <h1 className="text-[36px] leading-[44px] font-bold tracking-tight">
          CallPilot AI
        </h1>
        <p className="max-w-[420px] text-[18px] leading-[26px] text-white/95">
          AI voice agents and a human contact center for Bangladesh. Bangla,
          English and Banglish.
        </p>
        <div className="mt-1 flex flex-wrap gap-3">
          <span className="inline-flex items-center rounded-full bg-[#F1F5F9] px-3 py-1 text-xs font-semibold text-[#334155]">
            PDPA consent
          </span>
          <span className="inline-flex items-center rounded-full bg-[#F1F5F9] px-3 py-1 text-xs font-semibold text-[#334155]">
            DND-aware
          </span>
          <span className="inline-flex items-center rounded-full bg-[#F1F5F9] px-3 py-1 text-xs font-semibold text-[#334155]">
            REC disclosure
          </span>
        </div>
      </aside>

      {/* Right Auth Card — matches Login.dc.html */}
      <main className="flex flex-1 flex-col items-center justify-center bg-[#F8FAFC] px-6 py-10">
        <div className="mb-6 flex items-center gap-2.5 lg:hidden">
          <img
            src="/callpilot-mark.svg"
            alt="CallPilot AI"
            className="h-9 w-9 rounded-lg"
          />
          <span className="text-xl font-bold text-[#0F172A]">CallPilot AI</span>
        </div>
        <div className="w-full max-w-[420px] space-y-5 rounded-[10px] border border-[#E2E8F0] bg-white p-7 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          {children}
        </div>
      </main>
    </div>
  );
}
