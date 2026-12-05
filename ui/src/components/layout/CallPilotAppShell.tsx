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
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import React, { useEffect, useMemo, useState } from "react";

import { useCallPilotI18n } from "@/lib/i18n";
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
  telephony: Phone,
  billing: CreditCard,
  settings: Settings,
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
  wssLatencyMs?: number;
  onSignOut?: () => void;
}

function formatTimer(seconds: number): string {
  const m = Math.floor(seconds / 60)
    .toString()
    .padStart(2, "0");
  const s = (seconds % 60).toString().padStart(2, "0");
  return `${m}:${s}`;
}

export function CallPilotAppShell({
  children,
  role = "ORG_ADMIN",
  organizationName = "CallPilot AI",
  planLabel = "Enterprise",
  userInitials = "CP",
  userEmail,
  queuedCallsCount = 0,
  wssLatencyMs = 38,
  onSignOut,
}: CallPilotAppShellProps) {
  const pathname = usePathname() || "/dashboard";
  const router = useRouter();
  const [collapsed, setCollapsed] = useState(false);
  const { locale, toggleLocale, t } = useCallPilotI18n();
  const [readySeconds, setReadySeconds] = useState(0);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    const t = window.setInterval(() => setReadySeconds((s) => s + 1), 1000);
    return () => window.clearInterval(t);
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSearchOpen((v) => !v);
      } else if (e.key === "Escape") {
        setSearchOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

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

  const filteredNav = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return navItems;
    return navItems.filter(
      (i) =>
        i.label.toLowerCase().includes(q) ||
        i.group.toLowerCase().includes(q) ||
        i.href.toLowerCase().includes(q)
    );
  }, [navItems, searchQuery]);

  return (
    <div
      lang={locale}
      className={`flex min-h-screen bg-[#F8FAFC] text-[#0F172A] dark:bg-[#0B1120] dark:text-[#F8FAFC] ${
        locale === "bn" ? "leading-[1.6]" : ""
      }`}
    >
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-[#0F766E] focus:px-3 focus:py-2 focus:text-xs focus:font-semibold focus:text-white focus:shadow-lg"
      >
        {t("shell.skipToMain")}
      </a>
      {/* Sidebar — 220px matching Figma */}
      <aside
        aria-label={t("shell.primaryNav")}
        className={`${
          collapsed ? "w-16" : "w-[220px]"
        } flex flex-none flex-col border-r border-[#E2E8F0] bg-white p-3 transition-all dark:border-[#334155] dark:bg-[#111827]`}
      >
        <Link
          href="/dashboard"
          className="mb-2 flex items-center gap-2 rounded-[10px] border border-[#E2E8F0] p-2 hover:border-[#0F766E] dark:border-[#334155]"
        >
          <img
            src="/callpilot-mark.svg"
            alt="CallPilot AI"
            className="h-7 w-7 flex-none rounded-lg"
          />
          {!collapsed && (
            <div className="min-w-0 flex-1">
              <div className="truncate text-sm font-bold leading-tight text-[#0F172A] dark:text-[#F8FAFC]">
                {organizationName}
              </div>
              <span className="mt-0.5 inline-block rounded-full bg-[#EEF2FF] px-2 text-[11px] font-semibold text-[#4F46E5]">
                {planLabel}
              </span>
            </div>
          )}
        </Link>

        <nav className="flex-1 space-y-1 overflow-y-auto">
          {Array.from(grouped.entries()).map(([groupName, items]) => (
            <div key={groupName}>
              {!collapsed && (
                <div className="px-2 pb-1 pt-3 text-[11px] font-semibold uppercase tracking-[0.04em] text-[#475569]">
                  {t(`group.${groupName}`, groupName)}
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
                        className={`flex items-center gap-2 rounded-lg px-2 py-[7px] text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-[#0F766E] ${
                          isActive
                            ? "bg-[#F0FDFA] font-semibold text-[#0F766E] dark:bg-[#0F766E]/20 dark:text-[#14B8A6]"
                            : "text-[#334155] hover:bg-[#F1F5F9] dark:text-[#94A3B8] dark:hover:bg-[#1E293B]"
                        }`}
                      >
                        <Icon className="h-4 w-4 flex-none" />
                        {!collapsed && (
                          <span className="truncate">{t(`nav.${item.id}`, item.label)}</span>
                        )}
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
          aria-label={collapsed ? t("shell.expand") : t("shell.collapse")}
          className="mt-2 flex items-center justify-center gap-2 rounded-lg border border-[#E2E8F0] px-2.5 py-1.5 text-xs font-medium text-[#475569] hover:bg-[#F1F5F9] dark:border-[#334155] dark:text-[#94A3B8]"
        >
          {collapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
          {!collapsed && <span>{t("shell.collapse")}</span>}
        </button>
      </aside>

      {/* Main Column */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Topbar — 56px matching Figma */}
        <header className="flex h-14 flex-none items-center gap-3 border-b border-[#E2E8F0] bg-white px-5 dark:border-[#334155] dark:bg-[#111827]">
          <div className="truncate text-sm text-[#475569] dark:text-[#94A3B8]">
            {activeItem
              ? `${t(`group.${activeItem.group}`, activeItem.group)} / ${t(`nav.${activeItem.id}`, activeItem.label)}`
              : "CallPilot AI"}
          </div>

          <button
            type="button"
            onClick={() => setSearchOpen(true)}
            className="ml-2 hidden w-[280px] items-center justify-between rounded-lg border border-[#E2E8F0] bg-[#F1F5F9] px-3 py-1.5 text-xs text-[#475569] hover:border-[#0F766E] md:flex dark:border-[#334155] dark:bg-[#1E293B]"
          >
            <span className="flex items-center gap-2">
              <Search className="h-3.5 w-3.5" />
              {t("shell.searchPlaceholder")}
            </span>
            <kbd className="font-mono text-[11px]">Ctrl K</kbd>
          </button>

          <div className="flex-1" />

          {(role === "AGENT" ||
            role === "SUPERVISOR" ||
            role === "ORG_ADMIN" ||
            role === "SUPER_ADMIN") && (
            <Link
              href="/contact-center"
              className="hidden items-center gap-1.5 rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-xs font-semibold text-[#15803D] sm:inline-flex"
            >
              <span className="h-[7px] w-[7px] rounded-full bg-[#15803D]" />
              {t("shell.ready")} <span className="font-mono">{formatTimer(readySeconds)}</span>
            </Link>
          )}

          <span
            title="WebRTC / SIP signaling latency"
            className="hidden items-center gap-1.5 rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-xs font-semibold text-[#15803D] lg:inline-flex"
          >
            <span className="h-[7px] w-[7px] rounded-full bg-[#15803D]" />
            WSS {wssLatencyMs} ms
          </span>

          <button
            type="button"
            onClick={toggleLocale}
            aria-pressed={locale === "bn"}
            aria-label="Toggle workspace language between English and Bangla"
            className="rounded-full bg-[#F1F5F9] px-2.5 py-1 text-xs font-semibold text-[#334155] hover:bg-[#E2E8F0] dark:bg-[#1E293B] dark:text-[#F8FAFC]"
          >
            {locale === "en" ? "EN | বাংলা" : "বাংলা | EN"}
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
              title={t("shell.signOut")}
              aria-label={t("shell.signOut")}
              className="inline-flex items-center gap-1 rounded-lg border border-[#E2E8F0] px-2 py-1 text-xs font-medium text-[#475569] hover:border-[#B91C1C] hover:text-[#B91C1C] dark:border-[#334155] dark:text-[#94A3B8]"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span className="hidden xl:inline">{t("shell.signOut")}</span>
            </button>
          )}
        </header>

        <main
          id="main-content"
          tabIndex={-1}
          className={
            /^\/workflow\/\d+$/.test(pathname)
              ? "flex-1 p-0 focus:outline-none"
              : "flex-1 p-5 focus:outline-none md:p-6"
          }
        >
          {children}
        </main>
      </div>

      {/* Quick Command Search Modal (Ctrl+K) */}
      {searchOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Quick command navigation"
          className="fixed inset-0 z-50 flex items-start justify-center bg-slate-900/40 pt-24 backdrop-blur-[1px]"
          onClick={() => setSearchOpen(false)}
        >
          <div
            className="w-full max-w-lg rounded-[10px] border border-[#E2E8F0] bg-white p-4 shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center gap-2 border-b border-[#E2E8F0] pb-3">
              <Search className="h-4 w-4 text-[#475569]" />
              <input
                autoFocus
                aria-label={t("shell.searchModalPlaceholder")}
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={t("shell.searchModalPlaceholder")}
                className="flex-1 bg-transparent text-sm outline-none"
              />
              <button
                type="button"
                aria-label={t("shell.closeSearch")}
                onClick={() => setSearchOpen(false)}
                className="rounded p-1 text-[#475569] hover:bg-[#F1F5F9]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="mt-2 max-h-72 space-y-1 overflow-y-auto">
              {filteredNav.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    setSearchOpen(false);
                    setSearchQuery("");
                    router.push(item.href);
                  }}
                  className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-sm hover:bg-[#F0FDFA] hover:text-[#0F766E]"
                >
                  <span className="font-medium">{t(`nav.${item.id}`, item.label)}</span>
                  <span className="text-xs text-[#475569]">
                    {t(`group.${item.group}`, item.group)}
                  </span>
                </button>
              ))}
              {filteredNav.length === 0 && (
                <div className="px-3 py-6 text-center text-xs text-[#475569]">
                  {t("shell.noNavMatches")}{" "}
                  <Link
                    href="/calls"
                    onClick={() => setSearchOpen(false)}
                    className="font-semibold text-[#0F766E] underline"
                  >
                    {t("nav.calls")}
                  </Link>{" "}
                  /{" "}
                  <Link
                    href="/crm/customers"
                    onClick={() => setSearchOpen(false)}
                    className="font-semibold text-[#0F766E] underline"
                  >
                    {t("nav.crm")}
                  </Link>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
