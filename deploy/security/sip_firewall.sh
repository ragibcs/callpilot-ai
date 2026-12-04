#!/usr/bin/env bash
# CallPilot AI: Production SIP Firewall & IPTSP Allowlist (UFW / iptables template)
# Usage: IPTSP_ALLOWLIST="203.0.113.10 203.0.113.11" ./deploy/security/sip_firewall.sh

set -euo pipefail

IPTSP_ALLOWLIST="${IPTSP_ALLOWLIST:-}"
if [[ -z "$IPTSP_ALLOWLIST" ]]; then
  echo "ERROR: Set IPTSP_ALLOWLIST to space-separated licensed BD IPTSP SIP carrier IPs." >&2
  exit 1
fi

echo "Configuring SIP firewall rules (dry-run preview — apply with sudo on production host):"
echo "  - DENY public TCP/8021 (FreeSWITCH ESL — loopback/internal Docker network only)"
for ip in $IPTSP_ALLOWLIST; do
  echo "  - ALLOW UDP/TCP 5060 from IPTSP $ip"
done
echo "  - ALLOW TCP/7443 (SIP WSS for browser softphones)"
echo "  - ALLOW UDP/TCP 3478,443 (Coturn TURN/STUN)"
echo "  - ALLOW UDP 16384:32768 (RTP media)"
