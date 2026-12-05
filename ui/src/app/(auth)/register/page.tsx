"use client";

import Link from "next/link";
import React, { useState } from "react";

const API_BASE =
  process.env.NEXT_PUBLIC_BACKEND_URL ||
  (typeof window !== "undefined" ? "" : "http://localhost:8000");

export default function RegisterPage() {
  const [organizationName, setOrganizationName] = useState("");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/v1/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: email.trim(),
          password,
          name: name.trim() || undefined,
          organization_name: organizationName.trim() || undefined,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setError(data?.detail || "Registration failed.");
        return;
      }
      await fetch("/api/auth/session", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: data.token, user: data.user }),
      });
      if (typeof window !== "undefined") {
        window.localStorage.setItem("callpilot_token", data.token);
        window.localStorage.setItem("callpilot_user", JSON.stringify(data.user));
      }
      window.location.href = "/dashboard";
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
        <h1 className="text-4xl font-bold tracking-tight">Launch in minutes</h1>
        <p className="max-w-md text-lg leading-relaxed text-teal-50">
          Set up multi-tenant Bangla, English & Banglish AI voice agents with BTRC-ready CDR
          retention and human agent handoff.
        </p>
      </div>

      <div className="grid flex-1 place-items-center p-6">
        <form
          onSubmit={handleSubmit}
          className="w-full max-w-[420px] space-y-4 rounded-[10px] border border-[#E2E8F0] bg-white p-7 shadow-sm"
        >
          <h2 className="text-[22px] font-semibold tracking-tight">Create organization</h2>

          {error && (
            <div
              role="alert"
              className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] px-3 py-2 text-sm font-medium text-[#B91C1C]"
            >
              {error}
            </div>
          )}

          <label className="block space-y-1 text-sm font-medium">
            <span>Organization name</span>
            <input
              type="text"
              required
              value={organizationName}
              onChange={(e) => setOrganizationName(e.target.value)}
              placeholder="Meghna Bank PLC"
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm focus:border-[#0F766E] focus:outline-none"
            />
          </label>

          <label className="block space-y-1 text-sm font-medium">
            <span>Full name</span>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Nasrin Ahmed"
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm focus:border-[#0F766E] focus:outline-none"
            />
          </label>

          <label className="block space-y-1 text-sm font-medium">
            <span>Work email</span>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="nasrin@meghnabank.com.bd"
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm focus:border-[#0F766E] focus:outline-none"
            />
          </label>

          <label className="block space-y-1 text-sm font-medium">
            <span>Password (min 8 chars)</span>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm focus:border-[#0F766E] focus:outline-none"
            />
          </label>

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-[#0F766E] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#115E59] disabled:opacity-60"
          >
            {loading ? "Creating workspace…" : "Create account"}
          </button>

          <p className="text-center text-sm text-[#475569]">
            Already have an account?{" "}
            <Link href="/login" className="font-semibold text-[#0F766E] hover:underline">
              Sign in
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
}
