"use client";

import Link from "next/link";
import React, { useState } from "react";

const API_BASE =
  process.env.NEXT_PUBLIC_BACKEND_URL ||
  (typeof window !== "undefined" ? "" : "http://localhost:8000");

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!email.trim() || !password) {
      setError("Please enter both your email and password.");
      return;
    }
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/v1/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim(), password }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setError(data?.detail || "Invalid email or password.");
        return;
      }
      await fetch("/api/auth/session", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: data.token, user: data.user }),
      });
      if (typeof window !== "undefined") {
        const storage = remember ? window.localStorage : window.sessionStorage;
        storage.setItem("callpilot_token", data.token);
        storage.setItem("callpilot_user", JSON.stringify(data.user));
      }
      window.location.href = data.user?.onboarding_completed ? "/dashboard" : "/dashboard";
    } catch {
      setError("Unable to reach CallPilot AI server. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen bg-[#F8FAFC] text-[#0F172A]">
      <div className="hidden flex-1 flex-col justify-center gap-4 bg-[#0F766E] p-16 text-white lg:flex">
        <div className="grid h-11 w-11 place-items-center rounded-lg bg-white p-1.5">
          <img src="/callpilot-mark.svg" alt="CallPilot AI" className="h-full w-full" />
        </div>
        <h1 className="text-4xl font-bold tracking-tight">CallPilot AI</h1>
        <p className="max-w-md text-lg leading-relaxed text-teal-50">
          AI voice agents and a human contact center for Bangladesh. Bangla, English, and Banglish.
        </p>
        <div className="flex flex-wrap gap-2 pt-2">
          <span className="rounded-full bg-white/15 px-3 py-1 text-xs font-semibold">
            PDPA consent
          </span>
          <span className="rounded-full bg-white/15 px-3 py-1 text-xs font-semibold">
            DND-aware
          </span>
          <span className="rounded-full bg-white/15 px-3 py-1 text-xs font-semibold">
            REC disclosure
          </span>
        </div>
      </div>

      <div className="grid flex-1 place-items-center p-6">
        <form
          onSubmit={handleSubmit}
          className="w-full max-w-[420px] space-y-4 rounded-[10px] border border-[#E2E8F0] bg-white p-7 shadow-sm"
        >
          <h2 className="text-[22px] font-semibold tracking-tight">Sign in</h2>

          {error && (
            <div
              role="alert"
              className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] px-3 py-2 text-sm font-medium text-[#B91C1C]"
            >
              {error}
            </div>
          )}

          <label className="block space-y-1 text-sm font-medium">
            <span>Email</span>
            <input
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="nasrin@meghnabank.com.bd"
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm focus:border-[#0F766E] focus:outline-none"
            />
          </label>

          <label className="block space-y-1 text-sm font-medium">
            <span>Password</span>
            <input
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm focus:border-[#0F766E] focus:outline-none"
            />
          </label>

          <div className="flex items-center justify-between text-sm">
            <label className="flex items-center gap-2 text-[#475569]">
              <input
                type="checkbox"
                checked={remember}
                onChange={(e) => setRemember(e.target.checked)}
                className="rounded border-[#CBD5E1] text-[#0F766E]"
              />
              Remember me
            </label>
            <Link href="/forgot-password" className="font-medium text-[#0F766E] hover:underline">
              Forgot password?
            </Link>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-[#0F766E] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#115E59] disabled:opacity-60"
          >
            {loading ? "Signing in…" : "Sign in"}
          </button>

          <p className="text-center text-sm text-[#475569]">
            New organization?{" "}
            <Link href="/register" className="font-semibold text-[#0F766E] hover:underline">
              Register
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
}
