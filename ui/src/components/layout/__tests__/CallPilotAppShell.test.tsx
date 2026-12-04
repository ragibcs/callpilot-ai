import { describe, expect, it } from "vitest";

import { canAccessRoute, getNavItemsForRole } from "@/lib/rbac";

describe("CallPilot AI 5-Role RBAC Navigation Matrix", () => {
  it("grants SUPER_ADMIN access to Super Admin and Settings", () => {
    const ids = getNavItemsForRole("SUPER_ADMIN").map((i) => i.id);
    expect(ids).toContain("superadmin");
    expect(ids).toContain("settings");
    expect(ids).toContain("contact-center");
  });

  it("hides Super Admin from ORG_ADMIN while keeping Settings", () => {
    const ids = getNavItemsForRole("ORG_ADMIN").map((i) => i.id);
    expect(ids).toContain("settings");
    expect(ids).not.toContain("superadmin");
    expect(canAccessRoute("ORG_ADMIN", "/superadmin")).toBe(false);
  });

  it("restricts AGENT to operational call-handling screens", () => {
    const ids = getNavItemsForRole("AGENT").map((i) => i.id);
    expect(ids).toEqual(["dashboard", "contact-center", "calls", "crm", "analytics"]);
    expect(canAccessRoute("AGENT", "/settings")).toBe(false);
    expect(canAccessRoute("AGENT", "/campaigns")).toBe(false);
  });

  it("keeps ANALYST read-only and hides Live Contact Center & Settings", () => {
    const ids = getNavItemsForRole("ANALYST").map((i) => i.id);
    expect(ids).not.toContain("contact-center");
    expect(ids).not.toContain("settings");
    expect(ids).toContain("analytics");
    expect(ids).toContain("calls");
  });
});
