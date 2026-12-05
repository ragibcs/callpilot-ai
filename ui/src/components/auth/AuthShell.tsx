import type { ReactNode } from "react";

import { BrandLogo } from "@/components/BrandLogo";

const HIGHLIGHTS = [
  "Bangla · English · Banglish",
  "Human Agent Handoff",
  "DND & PDPA 2026 Ready",
];

export function AuthShell({
  children,
  enterpriseSlot,
}: {
  children: ReactNode;
  enterpriseSlot?: ReactNode;
}) {
  return (
    <div className="grid min-h-screen w-full bg-[#F8FAFC] dark:bg-[#0B1120] lg:grid-cols-[55%_45%]">
      <main className="flex min-h-screen flex-col overflow-y-auto">
        <div className="flex min-h-full items-center justify-center p-6 sm:p-10">
          <div className="w-full max-w-md space-y-6 rounded-2xl border border-[#E2E8F0] bg-white p-6 shadow-sm dark:border-[#334155] dark:bg-[#111827] sm:p-8">
            <div className="lg:hidden">
              <BrandLogo className="h-8" />
            </div>
            {children}
          </div>
        </div>
      </main>

      <aside className="relative hidden flex-col justify-between overflow-hidden border-l border-[#0F766E]/20 bg-[#0F766E] p-10 text-white lg:flex xl:p-14">
        <div
          aria-hidden
          className="pointer-events-none absolute -right-24 top-1/3 size-[28rem] rounded-full opacity-25 blur-3xl"
          style={{ background: "radial-gradient(circle, #4F46E5, transparent 70%)" }}
        />

        <div className="relative">
          <BrandLogo inverse className="h-9" />
        </div>

        <div className="relative max-w-md space-y-5">
          <h1 className="text-3xl font-semibold leading-tight tracking-tight text-white xl:text-4xl">
            AI voice agents &amp; human contact center for Bangladesh.
          </h1>
          <ul className="flex flex-wrap gap-2">
            {HIGHLIGHTS.map((point) => (
              <li
                key={point}
                className="rounded-full border border-white/20 bg-white/10 px-3 py-1 text-xs font-semibold text-teal-50"
              >
                {point}
              </li>
            ))}
          </ul>
        </div>

        <div className="relative mb-12 max-w-md space-y-3 rounded-xl border border-white/15 bg-black/15 p-5 xl:mb-16">
          <h2 className="text-sm font-semibold text-white">
            Built for banks, MFS, hospitals &amp; enterprise contact centers
          </h2>
          <p className="text-sm text-teal-100">
            Self-hosted multi-tenant deployment with Bangladesh IPTSP SIP trunking,
            mandatory recording disclosure, and 180-day+ BTRC CDR retention.
          </p>
          {enterpriseSlot}
        </div>
      </aside>
    </div>
  );
}
