import { cn } from "@/lib/utils";

// Reusable CallPilot AI logo & mark. Theme-aware by default.
export function BrandLogo({
  className,
  inverse = false,
  mark = false,
}: {
  className?: string;
  inverse?: boolean;
  mark?: boolean;
}) {
  if (mark) {
    return (
      // eslint-disable-next-line @next/next/no-img-element
      <img src="/callpilot-mark.svg" alt="CallPilot AI" className={cn("w-auto select-none", className)} />
    );
  }
  if (inverse) {
    return (
      // eslint-disable-next-line @next/next/no-img-element
      <img src="/callpilot-logo-inverse.svg" alt="CallPilot AI" className={cn("w-auto select-none", className)} />
    );
  }
  return (
    <>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src="/callpilot-logo.svg" alt="CallPilot AI" className={cn("block w-auto select-none dark:hidden", className)} />
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src="/callpilot-logo-inverse.svg" alt="CallPilot AI" className={cn("hidden w-auto select-none dark:block", className)} />
    </>
  );
}
