import { fireEvent, render, screen } from "@testing-library/react";
import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import SuperAdminPage from "../(workspace)/superadmin/page";

const mocks = vi.hoisted(() => ({
  callpilotFetch: vi.fn(),
}));

vi.mock("@/lib/callpilotApi", () => ({
  callpilotFetch: mocks.callpilotFetch,
}));

describe("CallPilot SuperAdminPage", () => {
  beforeEach(() => {
    mocks.callpilotFetch.mockReset();
  });

  it("loads system health cards and tenant rows and supports inspecting a tenant", async () => {
    mocks.callpilotFetch.mockImplementation(async (path: string) => {
      if (path === "/api/v1/superadmin/health") {
        return { fastapi: "OK", voice_workers: "Online", arq_queue_depth: 0, freeswitch_trunks: 2, postgres: "OK" };
      }
      if (path === "/api/v1/superadmin/tenants") {
        return [
          { id: 1, name: "Meghna Bank", plan: "Enterprise", status: "active", active_calls: 4 },
        ];
      }
      return {};
    });

    render(<SuperAdminPage />);

    expect(await screen.findByText("Meghna Bank")).toBeDefined();
    expect(screen.getByText("2 trunks")).toBeDefined();

    fireEvent.click(screen.getByRole("button", { name: "Inspect" }));
    expect(screen.getByText(/Inspecting tenant/i)).toBeDefined();
    expect(screen.getByText(/ID #1/)).toBeDefined();
  });

  it("surfaces error banner when superadmin access is denied", async () => {
    mocks.callpilotFetch.mockRejectedValue(new Error("Super Admin access required"));
    render(<SuperAdminPage />);
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("Super Admin access required");
  });
});
