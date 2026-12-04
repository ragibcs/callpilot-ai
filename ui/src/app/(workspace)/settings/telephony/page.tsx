"use client";

import React, { useEffect, useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";

interface TrunkRow {
  id: number;
  name: string;
  provider_name: string;
  sip_host: string;
  sip_port: number;
  outbound_clid_e164?: string;
  max_channels: number;
  registration_status: string;
}

interface DIDRow {
  id: number;
  phone_e164: string;
  route_type: string;
  default_language: string;
  recording_enabled: boolean;
}

export default function SettingsTelephonyPage() {
  const [trunks, setTrunks] = useState<TrunkRow[]>([]);
  const [dids, setDids] = useState<DIDRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const token =
          typeof window !== "undefined"
            ? window.localStorage.getItem("callpilot_token") ||
              window.sessionStorage.getItem("callpilot_token")
            : null;
        const headers: Record<string, string> = token ? { Authorization: `Bearer ${token}` } : {};
        const [tRes, dRes] = await Promise.all([
          fetch(`${API_BASE}/api/v1/telephony/bd/trunks`, { headers }),
          fetch(`${API_BASE}/api/v1/telephony/bd/dids`, { headers }),
        ]);
        if (!tRes.ok || !dRes.ok) {
          throw new Error("Could not load telephony configuration.");
        }
        if (active) {
          setTrunks(await tRes.json());
          setDids(await dRes.json());
        }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Failed to load telephony.");
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Telephony & BD IPTSP Trunks</h1>
        <p className="text-sm text-[#475569]">
          Manage BTRC-licensed Bangladesh IPTSP SIP trunks, E.164 (+880) DIDs, and mandatory
          pre-call recording disclosure.
        </p>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-[#FECACA] bg-[#FEE2E2] p-3 text-sm text-[#B91C1C]">
          {error}
        </div>
      )}

      <section className="rounded-[10px] border border-[#E2E8F0] bg-white shadow-xs">
        <div className="flex items-center justify-between border-b border-[#E2E8F0] px-4 py-3">
          <h2 className="text-[15px] font-semibold">IPTSP SIP Trunks</h2>
          <span className="rounded-full bg-[#EEF2FF] px-2.5 py-0.5 text-xs font-semibold text-[#4F46E5]">
            AES-256-GCM Encrypted
          </span>
        </div>
        {loading ? (
          <div className="p-6 text-sm text-[#475569]">Loading SIP trunks…</div>
        ) : trunks.length === 0 ? (
          <div className="p-6 text-sm text-[#475569]">
            No IPTSP SIP trunks configured yet. Connect your BTRC-licensed IPTSP gateway to place
            and receive +880 calls.
          </div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="bg-[#F1F5F9] text-xs font-semibold text-[#475569]">
              <tr>
                <th className="px-4 py-2">Trunk</th>
                <th className="px-4 py-2">Provider</th>
                <th className="px-4 py-2">SIP Host</th>
                <th className="px-4 py-2">CLID</th>
                <th className="px-4 py-2">Channels</th>
                <th className="px-4 py-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {trunks.map((t) => (
                <tr key={t.id} className="border-t border-[#E2E8F0]">
                  <td className="px-4 py-2.5 font-medium">{t.name}</td>
                  <td className="px-4 py-2.5">{t.provider_name}</td>
                  <td className="px-4 py-2.5 font-mono text-xs">
                    {t.sip_host}:{t.sip_port}
                  </td>
                  <td className="px-4 py-2.5 font-mono text-xs">{t.outbound_clid_e164 || "—"}</td>
                  <td className="px-4 py-2.5 tabular-nums">{t.max_channels}</td>
                  <td className="px-4 py-2.5">
                    <span
                      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        t.registration_status === "REGISTERED"
                          ? "bg-[#DCFCE7] text-[#15803D]"
                          : "bg-[#FEE2E2] text-[#B91C1C]"
                      }`}
                    >
                      <span className="h-1.5 w-1.5 rounded-full bg-current" />
                      {t.registration_status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <section className="rounded-[10px] border border-[#E2E8F0] bg-white shadow-xs">
        <div className="border-b border-[#E2E8F0] px-4 py-3">
          <h2 className="text-[15px] font-semibold">Inbound DIDs (+880)</h2>
        </div>
        {loading ? (
          <div className="p-6 text-sm text-[#475569]">Loading DIDs…</div>
        ) : dids.length === 0 ? (
          <div className="p-6 text-sm text-[#475569]">
            No inbound DIDs assigned yet. Assign a +88096 or hotline DID to route to an AI Agent or
            Human Queue.
          </div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="bg-[#F1F5F9] text-xs font-semibold text-[#475569]">
              <tr>
                <th className="px-4 py-2">DID (E.164)</th>
                <th className="px-4 py-2">Route</th>
                <th className="px-4 py-2">Language</th>
                <th className="px-4 py-2">Recording Disclosure</th>
              </tr>
            </thead>
            <tbody>
              {dids.map((d) => (
                <tr key={d.id} className="border-t border-[#E2E8F0]">
                  <td className="px-4 py-2.5 font-mono text-xs">{d.phone_e164}</td>
                  <td className="px-4 py-2.5">{d.route_type}</td>
                  <td className="px-4 py-2.5">{d.default_language}</td>
                  <td className="px-4 py-2.5">
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-xs font-semibold text-[#15803D]">
                      <span className="h-1.5 w-1.5 rounded-full bg-current" />
                      {d.recording_enabled ? "REC Mandatory" : "Disabled"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}
