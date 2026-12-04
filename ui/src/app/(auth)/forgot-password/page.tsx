"use client";

import Link from "next/link";
import React, { useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/v1/auth/forgot-password`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim() }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        setError(data?.detail || "Unable to process password reset.");
        return;
      }
      setSubmitted(true);
    } catch {
      setError("Network error while requesting password reset.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid min-h-screen place-items-center bg-[#F8FAFC] p-6 text-[#0F172A]">
      <div className="w-full max-w-[420px] space-y-4 rounded-[10px] border border-[#E2E8F0] bg-white p-7 shadow-sm">
        <div className="grid h-9 w-9 place-items-center rounded-lg bg-[#0F766E] font-bold text-white">
          C
        </div>
        <h1 className="text-[22px] font-semibold tracking-tight">Reset password</h1>

        {submitted ? (
          <div className="space-y-4">
            <div className="rounded-lg border border-[#BBF7D0] bg-[#DCFCE7] p-3 text-sm text-[#15803D]">
              If an account exists for <span className="font-semibold">{email}</span>, reset
              instructions have been prepared.
            </div>
            <Link
              href="/login"
              className="block w-full rounded-lg bg-[#0F766E] px-4 py-2.5 text-center text-sm font-semibold text-white hover:bg-[#115E59]"
            >
              Back to Sign in
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <p className="text-sm text-[#475569]">
              Enter your work email and we will prepare a single-use password reset token.
            </p>
            {error && (
              <div
                role="alert"
                className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] px-3 py-2 text-sm text-[#B91C1C]"
              >
                {error}
              </div>
            )}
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
            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-lg bg-[#0F766E] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#115E59] disabled:opacity-60"
            >
              {loading ? "Sending…" : "Send reset link"}
            </button>
            <p className="text-center text-sm text-[#475569]">
              <Link href="/login" className="font-medium text-[#0F766E] hover:underline">
                Return to Sign in
              </Link>
            </p>
          </form>
        )}
      </div>
    </div>
  );
}
