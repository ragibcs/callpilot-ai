import { render, screen, fireEvent } from "@testing-library/react";
import React from "react";
import { describe, expect, it, vi } from "vitest";

import { SipProvider, useSipSoftphone } from "@/components/softphone/SipProvider";

vi.mock("next/navigation", () => ({
  usePathname: () => "/crm/customers",
}));

function TestHarness() {
  const { callState, muted, simulateIncoming, answerCall, toggleMute } = useSipSoftphone();
  return (
    <div>
      <span data-testid="state">{callState}</span>
      <span data-testid="muted">{String(muted)}</span>
      <button
        type="button"
        onClick={() =>
          simulateIncoming({
            callUuid: "call-1",
            callerE164: "+8801712345678",
            aiSummary: "bKash refund inquiry",
          })
        }
      >
        Ring
      </button>
      <button type="button" onClick={answerCall}>
        Answer
      </button>
      <button type="button" onClick={toggleMute}>
        MuteBtn
      </button>
    </div>
  );
}

describe("SipProvider persistent softphone", () => {
  it("keeps live call docked when navigated away from /contact-center and supports Alt+M", () => {
    render(
      <SipProvider>
        <TestHarness />
      </SipProvider>
    );
    fireEvent.click(screen.getByText("Ring"));
    expect(screen.getByTestId("state").textContent).toBe("ringing");
    fireEvent.click(screen.getByText("Answer"));
    expect(screen.getByTestId("state").textContent).toBe("active");
    expect(screen.getByRole("region", { name: "Active call controls" })).toBeTruthy();

    fireEvent.keyDown(window, { key: "m", altKey: true });
    expect(screen.getByTestId("muted").textContent).toBe("true");
  });
});
