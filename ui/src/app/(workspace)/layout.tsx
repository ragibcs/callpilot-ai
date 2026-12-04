"use client";

import React, { useEffect, useState } from "react";

import { CallPilotAppShell } from "@/components/layout/CallPilotAppShell";
import { SipProvider } from "@/components/softphone/SipProvider";
import type { CallPilotRole } from "@/lib/rbac";

interface StoredUser {
  email?: string;
  name?: string;
  organization_name?: string;
  role?: CallPilotRole;
}

export default function WorkspaceLayout({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<StoredUser | null>(null);

  useEffect(() => {
    try {
      const raw =
        window.localStorage.getItem("callpilot_user") ||
        window.sessionStorage.getItem("callpilot_user");
      if (raw) {
        setUser(JSON.parse(raw));
      }
    } catch {
      // ignore malformed storage
    }
  }, []);

  const initials = (user?.name || user?.email || "CP").slice(0, 2).toUpperCase();

  return (
    <SipProvider>
      <CallPilotAppShell
        role={user?.role ?? "ORG_ADMIN"}
        organizationName={user?.organization_name || "CallPilot Workspace"}
        userInitials={initials}
      >
        {children}
      </CallPilotAppShell>
    </SipProvider>
  );
}
