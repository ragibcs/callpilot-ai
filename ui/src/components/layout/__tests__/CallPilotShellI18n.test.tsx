import { fireEvent, render, screen } from "@testing-library/react";
import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import WorkspaceLayout from "@/app/(workspace)/layout";
import { CallPilotAppShell } from "@/components/layout/CallPilotAppShell";
import { SipProvider, useSipSoftphone } from "@/components/softphone/SipProvider";
import { I18nProvider } from "@/lib/i18n";

vi.mock("next/navigation", () => ({
  usePathname: () => "/dashboard",
  useRouter: () => ({ push: vi.fn() }),
}));

function SoftphoneProbe() {
  const { callState, answerCall } = useSipSoftphone();
  return (
    <div>
      <span data-testid="sip-state">{callState}</span>
      <button type="button" onClick={answerCall}>
        ProbeAnswer
      </button>
    </div>
  );
}

describe("CallPilot Shell i18n, WCAG landmarks, and Workspace SipProvider", () => {
  beforeEach(() => {
    const store = new Map<string, string>();
    Object.defineProperty(window, "localStorage", {
      value: {
        getItem: (k: string) => store.get(k) ?? null,
        setItem: (k: string, v: string) => {
          store.set(k, v);
        },
        removeItem: (k: string) => {
          store.delete(k);
        },
        clear: () => {
          store.clear();
        },
      },
      configurable: true,
    });
    document.documentElement.lang = "en";
  });

  it("toggles EN/BN locale cleanly with persistence and WCAG landmarks", () => {
    render(
      <I18nProvider>
        <CallPilotAppShell role="ORG_ADMIN" organizationName="Dhaka FinTech">
          <div>Workspace Body</div>
        </CallPilotAppShell>
      </I18nProvider>
    );

    expect(screen.getByText("Skip to main content")).toBeTruthy();
    expect(screen.getByText("Live Contact Center")).toBeTruthy();
    expect(screen.getByRole("main").getAttribute("id")).toBe("main-content");

    const toggleBtn = screen.getByRole("button", {
      name: /Toggle workspace language/i,
    });
    fireEvent.click(toggleBtn);

    expect(document.documentElement.lang).toBe("bn");
    expect(window.localStorage.getItem("callpilot.locale")).toBe("bn");
    expect(screen.getByText("লাইভ কন্টাক্ট সেন্টার")).toBeTruthy();
    expect(screen.getByText("মূল অংশে যান")).toBeTruthy();
  });

  it("mounts SipProvider inside (workspace) layout and deduplicates nested providers", () => {
    render(
      <SipProvider>
        <WorkspaceLayout>
          <SoftphoneProbe />
        </WorkspaceLayout>
      </SipProvider>
    );
    expect(screen.getByTestId("sip-state").textContent).toBe("idle");
    fireEvent.click(screen.getByText("ProbeAnswer"));
    expect(screen.getByTestId("sip-state").textContent).toBe("active");
  });
});
