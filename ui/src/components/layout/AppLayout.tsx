"use client";

import { AlertTriangle, RefreshCw } from "lucide-react";
import { usePathname } from "next/navigation";
import React, { ReactNode, useCallback, useEffect, useState } from "react";

import { CallPilotAppShell } from "@/components/layout/CallPilotAppShell";
import { SipProvider } from "@/components/softphone/SipProvider";
import { Button } from "@/components/ui/button";
import { useAppConfig } from "@/context/AppConfigContext";
import type { CallPilotRole } from "@/lib/rbac";

interface StoredUser {
  id?: number | string;
  email?: string;
  name?: string;
  organization_id?: number | null;
  organization_name?: string | null;
  role?: CallPilotRole;
}

function BackendStatusBanner() {
  const { config, loading, refresh } = useAppConfig();

  if (!config || config.backendStatus === "reachable") {
    return null;
  }

  const backendUrl =
    config.backendUrl && config.backendUrl !== "unknown"
      ? config.backendUrl
      : "the configured backend";
  const message =
    config.backendMessage || `Backend is not reachable at ${backendUrl}.`;

  return (
    <div
      role="alert"
      className="border-b border-amber-300 bg-amber-50 px-4 py-3 text-amber-950 dark:border-amber-900/60 dark:bg-amber-950/30 dark:text-amber-100"
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex min-w-0 items-start gap-3">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" />
          <div className="min-w-0">
            <p className="text-sm font-semibold">Backend connection failed</p>
            <p className="break-words text-sm">{message}</p>
          </div>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => void refresh()}
          disabled={loading}
          className="h-8 shrink-0 border-amber-400 bg-transparent text-amber-950 hover:bg-amber-100 dark:border-amber-700 dark:text-amber-100 dark:hover:bg-amber-900/40"
        >
          <RefreshCw className="h-4 w-4" />
          Retry
        </Button>
      </div>
    </div>
  );
}

const AUTH_OR_PUBLIC_PREFIXES = [
  "/auth",
  "/login",
  "/register",
  "/forgot-password",
  "/onboarding",
  "/handler",
  "/get-service-key",
  "/after-sign-in",
];

function isShelllessRoute(pathname: string): boolean {
  if (pathname === "/" || pathname === "/connect") return true;
  return AUTH_OR_PUBLIC_PREFIXES.some(
    (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`)
  );
}

interface AppLayoutProps {
  children: ReactNode;
}

const AppLayout: React.FC<AppLayoutProps> = ({ children }) => {
  const pathname = usePathname() || "/";
  const [user, setUser] = useState<StoredUser | null>(null);
  const hideShell = isShelllessRoute(pathname);

  useEffect(() => {
    if (hideShell) return;
    let cancelled = false;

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

    async function hydrateSession() {
      try {
        const res = await fetch("/api/auth/oss", { cache: "no-store" });
        if (!res.ok) return;
        const data = (await res.json()) as { token?: string; user?: StoredUser };
        if (!data.token || cancelled) return;

        window.localStorage.setItem("callpilot_token", data.token);

        const meRes = await fetch("/api/v1/auth/me", {
          headers: { Authorization: `Bearer ${data.token}` },
          cache: "no-store",
        });
        const freshUser = meRes.ok
          ? ((await meRes.json()) as StoredUser)
          : data.user;

        if (freshUser && !cancelled) {
          window.localStorage.setItem("callpilot_user", JSON.stringify(freshUser));
          setUser(freshUser);
        }
      } catch {
        // non-fatal; keep cached user
      }
    }

    void hydrateSession();
    return () => {
      cancelled = true;
    };
  }, [hideShell]);

  const handleSignOut = useCallback(async () => {
    try {
      await fetch("/api/auth/logout", { method: "POST" });
    } catch {
      // ignore
    }
    try {
      window.localStorage.removeItem("callpilot_token");
      window.localStorage.removeItem("callpilot_user");
      window.sessionStorage.removeItem("callpilot_token");
      window.sessionStorage.removeItem("callpilot_user");
    } catch {
      // ignore
    }
    window.location.href = "/auth/login";
  }, []);

  if (hideShell) {
    return (
      <div className="min-h-screen">
        <BackendStatusBanner />
        <main className="min-h-screen">{children}</main>
      </div>
    );
  }

  const initials = (user?.name || user?.email || "CP").slice(0, 2).toUpperCase();
  const roleLabel = user?.role ? user.role.replace("_", " ") : "ORG ADMIN";

  return (
    <SipProvider>
      <div className="min-h-screen">
        <BackendStatusBanner />
        <CallPilotAppShell
          role={user?.role ?? "ORG_ADMIN"}
          organizationName={user?.organization_name || "CallPilot AI"}
          planLabel={roleLabel}
          userInitials={initials}
          userEmail={user?.email}
          onSignOut={handleSignOut}
        >
          {children}
        </CallPilotAppShell>
      </div>
    </SipProvider>
  );
};

export default AppLayout;
