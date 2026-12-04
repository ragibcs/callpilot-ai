"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";

import { callpilotFetch } from "@/lib/callpilotApi";

interface EnvField {
  key: string;
  group: string;
  label: string;
  secret: boolean;
  description: string;
  is_set: boolean;
  value: string;
}

export default function SettingsEnvironmentPage() {
  const [fields, setFields] = useState<EnvField[]>([]);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [cleared, setCleared] = useState<Record<string, boolean>>({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedKeys, setSavedKeys] = useState<string[] | null>(null);

  const loadEnv = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await callpilotFetch<{ fields: EnvField[] }>("/api/v1/settings/env");
      setFields(data.fields);
      const initialDrafts: Record<string, string> = {};
      for (const f of data.fields) {
        if (!f.secret) {
          initialDrafts[f.key] = f.value;
        }
      }
      setDrafts(initialDrafts);
      setCleared({});
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load environment settings.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadEnv();
  }, [loadEnv]);

  const grouped = useMemo(() => {
    const map = new Map<string, EnvField[]>();
    for (const f of fields) {
      const list = map.get(f.group) || [];
      list.push(f);
      map.set(f.group, list);
    }
    return map;
  }, [fields]);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSavedKeys(null);

    const updates: Record<string, string | null> = {};
    for (const f of fields) {
      if (cleared[f.key]) {
        updates[f.key] = null;
        continue;
      }
      const nextVal = drafts[f.key];
      if (f.secret) {
        if (nextVal && nextVal.trim() !== "") {
          updates[f.key] = nextVal.trim();
        }
      } else if (nextVal !== undefined && nextVal !== f.value) {
        updates[f.key] = nextVal.trim();
      }
    }

    if (Object.keys(updates).length === 0) {
      setError("No changes to save.");
      return;
    }

    setSaving(true);
    try {
      const res = await callpilotFetch<{ updated_keys: string[]; fields: EnvField[] }>(
        "/api/v1/settings/env",
        {
          method: "PATCH",
          body: JSON.stringify({ updates }),
        }
      );
      setFields(res.fields);
      setSavedKeys(res.updated_keys);
      const resetDrafts: Record<string, string> = {};
      for (const f of res.fields) {
        if (!f.secret) resetDrafts[f.key] = f.value;
      }
      setDrafts(resetDrafts);
      setCleared({});
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update .env settings.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Environment Configuration (.env)</h1>
          <p className="text-sm text-[#475569]">
            Super Admin control for Voice AI providers, FreeSWITCH edge, and Bangladesh billing
            gateways. Secrets are write-only and never returned in plaintext.
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-[#0F172A] px-3 py-1 text-xs font-semibold text-white">
          <span className="h-2 w-2 rounded-full bg-[#4F46E5]" />
          SUPER_ADMIN Only · Audit Logged
        </span>
      </div>

      {error && (
        <div
          role="alert"
          className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] p-3 text-sm font-medium text-[#B91C1C]"
        >
          {error}
        </div>
      )}

      {savedKeys && (
        <div
          role="status"
          className="rounded-lg border border-[#BBF7D0] bg-[#DCFCE7] p-3 text-sm font-medium text-[#15803D]"
        >
          Saved to <span className="font-mono">.env</span> and synced live environment:{" "}
          <span className="font-mono">{savedKeys.join(", ")}</span>
        </div>
      )}

      {loading ? (
        <div className="rounded-[10px] border border-[#E2E8F0] bg-white p-6 text-sm text-[#475569]">
          Loading environment configuration…
        </div>
      ) : (
        <form onSubmit={handleSave} className="space-y-6">
          {Array.from(grouped.entries()).map(([groupName, groupFields]) => (
            <section
              key={groupName}
              className="rounded-[10px] border border-[#E2E8F0] bg-white shadow-xs"
            >
              <div className="border-b border-[#E2E8F0] px-5 py-3 text-[15px] font-semibold">
                {groupName}
              </div>
              <div className="divide-y divide-[#E2E8F0]">
                {groupFields.map((f) => (
                  <div
                    key={f.key}
                    className="grid items-center gap-3 px-5 py-3.5 md:grid-cols-12"
                  >
                    <div className="md:col-span-5">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-medium">{f.label}</span>
                        <span
                          className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                            f.is_set && !cleared[f.key]
                              ? "bg-[#DCFCE7] text-[#15803D]"
                              : "bg-[#FEF3C7] text-[#B45309]"
                          }`}
                        >
                          <span className="h-1.5 w-1.5 rounded-full bg-current" />
                          {cleared[f.key] ? "Will Clear" : f.is_set ? "Configured" : "Not Set"}
                        </span>
                      </div>
                      <div className="font-mono text-xs text-[#475569]">{f.key}</div>
                      {f.description && (
                        <div className="text-xs text-[#64748B]">{f.description}</div>
                      )}
                    </div>

                    <div className="flex items-center gap-2 md:col-span-7">
                      <input
                        type={f.secret ? "password" : "text"}
                        disabled={Boolean(cleared[f.key])}
                        value={drafts[f.key] ?? ""}
                        onChange={(e) =>
                          setDrafts((prev) => ({ ...prev, [f.key]: e.target.value }))
                        }
                        placeholder={
                          f.secret
                            ? f.is_set
                              ? "•••••••• (leave blank to keep current)"
                              : "Enter secret value"
                            : "Enter value"
                        }
                        className="flex-1 rounded-lg border border-[#CBD5E1] px-3 py-2 font-mono text-xs focus:border-[#0F766E] focus:outline-none disabled:bg-[#F1F5F9]"
                      />
                      {f.is_set && (
                        <button
                          type="button"
                          onClick={() =>
                            setCleared((prev) => ({ ...prev, [f.key]: !prev[f.key] }))
                          }
                          className="rounded-lg border border-[#CBD5E1] px-2.5 py-2 text-xs font-semibold text-[#475569] hover:bg-[#F1F5F9]"
                        >
                          {cleared[f.key] ? "Undo" : "Clear"}
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </section>
          ))}

          <div className="flex justify-end gap-3">
            <button
              type="button"
              onClick={loadEnv}
              className="rounded-lg border border-[#CBD5E1] bg-white px-4 py-2 text-sm font-semibold text-[#0F172A]"
            >
              Reset
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-[#0F766E] px-5 py-2 text-sm font-semibold text-white hover:bg-[#115E59] disabled:opacity-60"
            >
              {saving ? "Saving .env…" : "Save Environment Settings"}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
