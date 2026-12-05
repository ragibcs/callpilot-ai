export type CallPilotRole =
  | "SUPER_ADMIN"
  | "ORG_ADMIN"
  | "SUPERVISOR"
  | "AGENT"
  | "ANALYST";

export interface NavItem {
  id: string;
  label: string;
  href: string;
  group: "Operations" | "AI & Automation" | "Customers" | "Administration" | "Platform";
  roles: CallPilotRole[];
  badge?: string;
}

export const CALLPILOT_NAV_ITEMS: NavItem[] = [
  {
    id: "dashboard",
    label: "Dashboard",
    href: "/dashboard",
    group: "Operations",
    roles: ["SUPER_ADMIN", "ORG_ADMIN", "SUPERVISOR", "AGENT", "ANALYST"],
  },
  {
    id: "contact-center",
    label: "Live Contact Center",
    href: "/contact-center",
    group: "Operations",
    roles: ["SUPER_ADMIN", "ORG_ADMIN", "SUPERVISOR", "AGENT"],
  },
  {
    id: "calls",
    label: "Call History",
    href: "/calls",
    group: "Operations",
    roles: ["SUPER_ADMIN", "ORG_ADMIN", "SUPERVISOR", "AGENT", "ANALYST"],
  },
  {
    id: "agents",
    label: "AI Agents",
    href: "/workflow",
    group: "AI & Automation",
    roles: ["SUPER_ADMIN", "ORG_ADMIN", "SUPERVISOR", "ANALYST"],
  },
  {
    id: "knowledge-base",
    label: "Knowledge Base",
    href: "/knowledge-base",
    group: "AI & Automation",
    roles: ["SUPER_ADMIN", "ORG_ADMIN", "SUPERVISOR", "ANALYST"],
  },
  {
    id: "campaigns",
    label: "Campaigns",
    href: "/campaigns",
    group: "AI & Automation",
    roles: ["SUPER_ADMIN", "ORG_ADMIN", "SUPERVISOR", "ANALYST"],
  },
  {
    id: "crm",
    label: "CRM",
    href: "/crm/customers",
    group: "Customers",
    roles: ["SUPER_ADMIN", "ORG_ADMIN", "SUPERVISOR", "AGENT", "ANALYST"],
  },
  {
    id: "analytics",
    label: "Analytics",
    href: "/analytics",
    group: "Customers",
    roles: ["SUPER_ADMIN", "ORG_ADMIN", "SUPERVISOR", "AGENT", "ANALYST"],
  },
  {
    id: "telephony",
    label: "Telephony & SIP",
    href: "/settings/telephony",
    group: "Administration",
    roles: ["SUPER_ADMIN", "ORG_ADMIN"],
  },
  {
    id: "billing",
    label: "Billing & Usage",
    href: "/settings/billing",
    group: "Administration",
    roles: ["SUPER_ADMIN", "ORG_ADMIN"],
  },
  {
    id: "settings",
    label: "General Settings",
    href: "/settings",
    group: "Administration",
    roles: ["SUPER_ADMIN", "ORG_ADMIN"],
  },
  {
    id: "superadmin",
    label: "Super Admin",
    href: "/superadmin",
    group: "Platform",
    roles: ["SUPER_ADMIN"],
  },
  {
    id: "environment",
    label: "Environment (.env)",
    href: "/settings/environment",
    group: "Platform",
    roles: ["SUPER_ADMIN"],
  },
];

export function getNavItemsForRole(role: CallPilotRole): NavItem[] {
  return CALLPILOT_NAV_ITEMS.filter((item) => item.roles.includes(role));
}

export function canAccessRoute(role: CallPilotRole, pathname: string): boolean {
  const match = CALLPILOT_NAV_ITEMS.find(
    (item) => pathname === item.href || pathname.startsWith(`${item.href}/`)
  );
  if (!match) return true;
  return match.roles.includes(role);
}
