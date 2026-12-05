import "./globals.css";

import { GoogleTagManager } from "@next/third-parties/google";
import type { Metadata } from "next";
import { Suspense } from "react";

import ChatwootWidget from "@/components/ChatwootWidget";
import { EventBanner } from "@/components/EventBanner";
import AppLayout from "@/components/layout/AppLayout";
import MetaPixel from "@/components/MetaPixel";
import PostHogIdentify from "@/components/PostHogIdentify";
import ReoProvider from "@/components/ReoProvider";
import { SentryErrorBoundary } from "@/components/SentryErrorBoundary";
import SpinLoader from "@/components/SpinLoader";
import { ThemeProvider } from "@/components/ThemeProvider";
import { Toaster } from "@/components/ui/sonner";
import { AppConfigProvider } from "@/context/AppConfigContext";
import { DograhAccountProvider } from "@/context/DograhAccountContext";
import { OnboardingProvider } from "@/context/OnboardingContext";
import { OrgConfigProvider } from "@/context/OrgConfigContext";
import { TelephonyConfigWarningsProvider } from "@/context/TelephonyConfigWarningsContext";
import { AuthProvider } from "@/lib/auth";
import { I18nProvider } from "@/lib/i18n";


export const metadata: Metadata = {
  title: "CallPilot AI — Contact Center & AI Voice SaaS",
  description:
    "Multi-tenant AI voice calling and human contact center SaaS for Bangladesh (Bangla, English, Banglish).",
};

export default function RootLayout({
  children
}: {
  children: React.ReactNode
}) {
  const gtmId = process.env.NEXT_PUBLIC_GTM_ID?.trim();
  const metaPixelId = process.env.NEXT_PUBLIC_META_PIXEL_ID?.trim();
  const reoClientId = process.env.NEXT_PUBLIC_REO_CLIENT_ID?.trim();
  // Dograh Cloud only. Self-hosted/OSS installs leave this blank and never
  // render the event bar — same gating shape as the Meta Pixel above.
  const showEventBanner = process.env.NEXT_PUBLIC_EVENT_BANNER?.trim() === "1";

  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          rel="stylesheet"
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Hind+Siliguri:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap"
        />
      </head>
      <body
        suppressHydrationWarning
        style={{
          ["--font-inter" as string]: "'Inter', sans-serif",
          ["--font-hind-siliguri" as string]: "'Hind Siliguri', sans-serif",
          ["--font-jetbrains-mono" as string]: "'JetBrains Mono', monospace",
        }}
        className="font-sans antialiased bg-[#F8FAFC] text-[#0F172A] dark:bg-[#0B1120] dark:text-[#F8FAFC]">
        {gtmId ? <GoogleTagManager gtmId={gtmId} /> : null}
        {metaPixelId ? <MetaPixel pixelId={metaPixelId} /> : null}
        <ThemeProvider attribute="class" defaultTheme="light" enableSystem={false} disableTransitionOnChange>
          <SentryErrorBoundary>
            {/* Above the app chrome on every route (auth pages included). It
                is sticky at top-0 and publishes --event-banner-h, which the
                header/sidebar offsets in AppLayout + globals.css consume. */}
            {showEventBanner ? <EventBanner /> : null}
            <AuthProvider>
              <I18nProvider>
                <AppConfigProvider>
                  <Suspense fallback={<SpinLoader />}>
                    <OrgConfigProvider>
                      <TelephonyConfigWarningsProvider>
                        <OnboardingProvider>
                          <DograhAccountProvider>
                            <PostHogIdentify />
                            {reoClientId ? <ReoProvider clientId={reoClientId} /> : null}
                            <AppLayout>
                              {children}
                            </AppLayout>
                            <Toaster />
                            <ChatwootWidget />
                          </DograhAccountProvider>
                        </OnboardingProvider>
                      </TelephonyConfigWarningsProvider>
                    </OrgConfigProvider>
                  </Suspense>
                </AppConfigProvider>
              </I18nProvider>
            </AuthProvider>
          </SentryErrorBoundary>
        </ThemeProvider>
      </body>
    </html>
  );
}
