"use client";

import {
  BarChart3,
  BookOpen,
  Bot,
  CreditCard,
  Headphones,
  LayoutDashboard,
  LogOut,
  Megaphone,
  PanelLeftClose,
  PanelLeftOpen,
  Phone,
  PhoneCall,
  Search,
  Settings,
  Shield,
  SlidersHorizontal,
  Users,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import React, { useMemo, useState } from "react";

import { type CallPilotRole, getNavItemsForRole, type NavItem } from "@/lib/rbac";

const ICON_MAP: Record<string, React.ComponentType<{ className?: string }>> = {
  dashboard: LayoutDashboard,
  "contact-center": Headphones,
  calls: PhoneCall,
  agents: Bot,
  "knowledge-base": BookOpen,
  campaigns: Megaphone,
  crm: Users,
  analytics: BarChart3,
  settings: Settings,
  telephony: Phone,
  billing: CreditCard,
  superadmin: Shield,
  environment: SlidersHorizontal,
};

const GROUP_ORDER: NavItem["group"][] = [
  "Operations",
  "AI & Automation",
  "Customers",
  "Administration",
  "Platform",
];

export interface CallPilotAppShellProps {
  children: React.ReactNode;
  role?: CallPilotRole;
  organizationName?: string;
  planLabel?: string;
  userInitials?: string;
  userEmail?: string;
  queuedCallsCount?: number;
  onSignOut?: () => void;
}

export function CallPilotAppShell({
  children,
  role = "ORG_ADMIN",
  organizationName = "CallPilot Workspace",
  planLabel = "CallPilot AI",
  userInitials = "CP",
  userEmail,
  queuedCallsCount = 0,
  onSignOut,
}: CallPilotAppShellProps) {
  const pathname = usePathname() || "/dashboard";
  const [collapsed, setCollapsed] = useState(false);
  const [locale, setLocale] = useState<"EN" | "BN">("EN");

  const navItems = useMemo(() => getNavItemsForRole(role), [role]);
  const grouped = useMemo(() => {
    const map = new Map<NavItem["group"], NavItem[]>();
    for (const g of GROUP_ORDER) {
      const items = navItems.filter((item) => item.group === g);
      if (items.length > 0) map.set(g, items);
    }
    return map;
  }, [navItems]);

  const activeItem = navItems.find(
    (item) => pathname === item.href || pathname.startsWith(`${item.href}/`)
  );

  return (
    <div className="flex min-h-screen bg-[#F8FAFC] text-[#0F172A] dark:bg-[#0B1120] dark:text-[#F8FAFC]">
      <aside
        aria-label="Primary Navigation"
        className={`${
          collapsed ? "w-16" : "w-60"
        } flex flex-none flex-col border-r border-[#E2E8F0] bg-white p-3 transition-all dark:border-[#334155] dark:bg-[#111827]`}
      >
        <Link
          href="/dashboard"
          className="mb-3 flex items-center gap-2.5 rounded-[10px] border border-[#E2E8F0] p-2 hover:border-[#0F766E] dark:border-[#334155]"
        >
          <img
            src="/callpilot-mark.svg"
            alt="CallPilot AI"
            className="h-8 w-8 flex-none rounded-lg"
          />
          {!collapsed && (
            <div className="min-w-0 flex-1">
              <div className="truncate text-sm font-semibold text-[#0F172A] dark:text-[#F8FAFC]">
                {organizationName}
              </div>
              <span className="inline-block rounded-full bg-[#F0FDFA] px-2 text-[11px] font-semibold text-[#0F766E] dark:bg-[#0F766E]/20 dark:text-[#14B8A6]">
                {planLabel}
              </span>
            </div>
          )}
        </Link>

        <nav className="flex-1 space-y-3 overflow-y-auto">
          {Array.from(grouped.entries()).map(([groupName, items]) => (
            <div key={groupName}>
              {!collapsed && (
                <div className="px-2 pb-1 pt-2 text-[11px] font-semibold uppercase tracking-wider text-[#475569]">
                  {groupName}
                </div>
              )}
              <ul className="space-y-0.5">
                {items.map((item) => {
                  const Icon = ICON_MAP[item.id] ?? LayoutDashboard;
                  const isActive =
                    pathname === item.href || pathname.startsWith(`${item.href}/`);
                  return (
                    <li key={item.id}>
                      <Link
                        href={item.href}
                        className={`flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-[#0F766E] ${
                          isActive
                            ? "bg-[#F0FDFA] font-semibold text-[#0F766E] dark:bg-[#0F766E]/20 dark:text-[#14B8A6]"
                            : "text-[#334155] hover:bg-[#F1F5F9] dark:text-[#94A3B8] dark:hover:bg-[#1E293B]"
                        }`}
                      >
                        <Icon className="h-4 w-4 flex-none" />
                        {!collapsed && <span className="truncate">{item.label}</span>}
                        {!collapsed && item.id === "contact-center" && queuedCallsCount > 0 && (
                          <span className="ml-auto rounded-full bg-[#B91C1C] px-1.5 text-[11px] font-semibold text-white">
                            {queuedCallsCount}
                          </span>
                        )}
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </nav>

        <button
          type="button"
          onClick={() => setCollapsed((v) => !v)}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          className="mt-2 flex items-center justify-center gap-2 rounded-lg border border-[#E2E8F0] px-2.5 py-1.5 text-xs font-medium text-[#475569] hover:bg-[#F1F5F9] dark:border-[#334155] dark:text-[#94A3B8]"
        >
          {collapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
          {!collapsed && <span>Collapse</span>}
        </button>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 flex-none items-center gap-3 border-b border-[#E2E8F0] bg-white px-5 dark:border-[#334155] dark:bg-[#111827]">
          <div className="text-sm text-[#475569] dark:text-[#94A3B8]">
            {activeItem ? `${activeItem.group} / ${activeItem.label}` : "CallPilot AI"}
          </div>

          <button
            type="button"
            className="ml-3 hidden w-72 items-center justify-between rounded-lg border border-[#E2E8F0] bg-[#F1F5F9] px-3 py-1.5 text-xs text-[#475569] hover:border-[#0F766E] md:flex dark:border-[#334155] dark:bg-[#1E293B]"
          >
            <span className="flex items-center gap-2">
              <Search className="h-3.5 w-3.5" />
              Search phone, ticket, call…
            </span>
            <kbd className="font-mono text-[11px]">Ctrl K</kbd>
          </button>

          <div className="flex-1" />

          {(role === "AGENT" || role === "SUPERVISOR" || role === "ORG_ADMIN") && (
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#DCFCE7] px-2.5 py-1 text-xs font-semibold text-[#15803D]">
              <span className="h-2 w-2 rounded-full bg-[#15803D]" />
              Ready
            </span>
          )}

          <button
            type="button"
            onClick={() => setLocale((l) => (l === "EN" ? "BN" : "EN"))}
            className="rounded-full bg-[#F1F5F9] px-2.5 py-1 text-xs font-semibold text-[#334155] hover:bg-[#E2E8F0] dark:bg-[#1E293B] dark:text-[#F8FAFC]"
          >
            {locale === "EN" ? "EN | বাংলা" : "বাংলা | EN"}
          </button>

          <div
            title={userEmail ? `${userEmail} (${role})` : `Role: ${role}`}
            className="grid h-7 w-7 place-items-center rounded-lg bg-[#4F46E5] text-xs font-bold text-white"
          >
            {userInitials}
          </div>

          {onSignOut && (
            <button
              type="button"
              onClick={onSignOut}
              title="Sign out"
              aria-label="Sign out"
              className="inline-flex items-center gap-1 rounded-lg border border-[#E2E8F0] px-2 py-1 text-xs font-medium text-[#475569] hover:border-[#B91C1C] hover:text-[#B91C1C] dark:border-[#334155] dark:text-[#94A3B8]"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Sign out</span>
            </button>
          )}
        </header>

        <main className="flex-1 p-6">{children}</main>
      </div>
    </div>
  );
}
