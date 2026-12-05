"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";

export type CallPilotLocale = "en" | "bn";

const STORAGE_KEY = "callpilot.locale";

const DICTIONARY = {
  en: {
    "shell.skipToMain": "Skip to main content",
    "shell.primaryNav": "Primary Navigation",
    "shell.collapse": "Collapse",
    "shell.expand": "Expand sidebar",
    "shell.searchPlaceholder": "Search phone, ticket, call…",
    "shell.searchModalPlaceholder":
      "Jump to screen, search +880 phone, ticket, or call…",
    "shell.closeSearch": "Close quick navigation",
    "shell.noNavMatches": "No matching workspace screens.",
    "shell.ready": "Ready",
    "shell.signOut": "Sign out",
    "group.Operations": "Operations",
    "group.AI & Automation": "AI & Automation",
    "group.Customers": "Customers",
    "group.Administration": "Administration",
    "group.Platform": "Platform",
    "nav.dashboard": "Dashboard",
    "nav.contact-center": "Live Contact Center",
    "nav.calls": "Call History",
    "nav.agents": "AI Agents",
    "nav.knowledge-base": "Knowledge Base",
    "nav.campaigns": "Campaigns",
    "nav.crm": "CRM",
    "nav.analytics": "Analytics",
    "nav.telephony": "Telephony & SIP",
    "nav.billing": "Billing & Usage",
    "nav.settings": "General Settings",
    "nav.superadmin": "Super Admin",
    "nav.environment": "Environment (.env)",
    "common.loading": "Loading workspace data…",
    "common.retry": "Retry",
    "common.empty": "No records found.",
    "common.error": "Failed to load workspace data.",
  },
  bn: {
    "shell.skipToMain": "মূল অংশে যান",
    "shell.primaryNav": "প্রধান নেভিগেশন",
    "shell.collapse": "ছোট করুন",
    "shell.expand": "সাইডবার বড় করুন",
    "shell.searchPlaceholder": "ফোন, টিকেট বা কল খুঁজুন…",
    "shell.searchModalPlaceholder":
      "পর্দায় যান, +880 নম্বর, টিকেট বা কল খুঁজুন…",
    "shell.closeSearch": "সার্চ বন্ধ করুন",
    "shell.noNavMatches": "কোনো মিল পাওয়া যায়নি।",
    "shell.ready": "প্রস্তুত",
    "shell.signOut": "সাইন আউট",
    "group.Operations": "অপারেশনস",
    "group.AI & Automation": "এআই ও অটোমেশন",
    "group.Customers": "গ্রাহক",
    "group.Administration": "প্রশাসন",
    "group.Platform": "প্ল্যাটফর্ম",
    "nav.dashboard": "ড্যাশবোর্ড",
    "nav.contact-center": "লাইভ কন্টাক্ট সেন্টার",
    "nav.calls": "কল ইতিহাস",
    "nav.agents": "এআই এজেন্ট",
    "nav.knowledge-base": "নলেজ বেস",
    "nav.campaigns": "ক্যাম্পেইন",
    "nav.crm": "সিআরএম",
    "nav.analytics": "অ্যানালিটিক্স",
    "nav.telephony": "টেলিফোনি ও সিপ",
    "nav.billing": "বিলিং ও ব্যবহার",
    "nav.settings": "সাধারণ সেটিংস",
    "nav.superadmin": "সুপার অ্যাডমিন",
    "nav.environment": "এনভায়রনমেন্ট (.env)",
    "common.loading": "তথ্য লোড হচ্ছে…",
    "common.retry": "আবার চেষ্টা করুন",
    "common.empty": "কোনো তথ্য পাওয়া যায়নি।",
    "common.error": "তথ্য লোড করতে সমস্যা হয়েছে।",
  },
} as const;

export type TranslationKey = keyof typeof DICTIONARY.en;

interface I18nContextValue {
  locale: CallPilotLocale;
  setLocale: (next: CallPilotLocale) => void;
  toggleLocale: () => void;
  t: (key: TranslationKey | string, fallback?: string) => string;
}

const I18nContext = createContext<I18nContextValue | null>(null);

export function I18nProvider({
  children,
  initialLocale = "en",
}: {
  children: React.ReactNode;
  initialLocale?: CallPilotLocale;
}) {
  const [locale, setLocaleState] = useState<CallPilotLocale>(initialLocale);

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(STORAGE_KEY);
      if (saved === "en" || saved === "bn") {
        setLocaleState(saved);
      }
    } catch {
      // Ignore storage errors in SSR/restricted browsers
    }
  }, []);

  useEffect(() => {
    try {
      document.documentElement.lang = locale;
      window.localStorage.setItem(STORAGE_KEY, locale);
    } catch {
      // Ignore storage/DOM errors
    }
  }, [locale]);

  const setLocale = useCallback((next: CallPilotLocale) => {
    setLocaleState(next);
  }, []);

  const toggleLocale = useCallback(() => {
    setLocaleState((prev) => (prev === "en" ? "bn" : "en"));
  }, []);

  const t = useCallback(
    (key: TranslationKey | string, fallback?: string): string => {
      const table = DICTIONARY[locale] as Record<string, string>;
      const enTable = DICTIONARY.en as Record<string, string>;
      return table[key] ?? enTable[key] ?? fallback ?? key;
    },
    [locale]
  );

  const value = useMemo(
    () => ({ locale, setLocale, toggleLocale, t }),
    [locale, setLocale, toggleLocale, t]
  );

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useCallPilotI18n(): I18nContextValue {
  const ctx = useContext(I18nContext);
  const [fallbackLocale, setFallbackLocale] = useState<CallPilotLocale>("en");

  if (ctx) return ctx;

  return {
    locale: fallbackLocale,
    setLocale: setFallbackLocale,
    toggleLocale: () => setFallbackLocale((l) => (l === "en" ? "bn" : "en")),
    t: (key: TranslationKey | string, fallback?: string) => {
      const table = DICTIONARY[fallbackLocale] as Record<string, string>;
      const enTable = DICTIONARY.en as Record<string, string>;
      return table[key] ?? enTable[key] ?? fallback ?? key;
    },
  };
}
