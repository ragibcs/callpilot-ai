# Third-Party Open-Source Notices

CallPilot AI incorporates and builds upon permissive open-source software components in accordance with their respective licenses:

- **FreeSWITCH** (`v1.11.4`, Mozilla Public License 1.1) and **`mod_audio_stream`** (MIT License) for SIP/WebRTC media handling and bidirectional audio streaming.
- **FreeSWITCH Lua Dialplan & Sound Config Adaptations** (Apache License 2.0), adapted for CallPilot AI's standalone Postgres-backed ESL and disclosure workflow.
- **Pipecat Framework** (BSD-2-Clause License) for real-time voice agent pipelines.
- **Caller Memory, Call Insights, FAQ Mining & Slot Logic** (MIT License), ported cleanly to Python services in `api/services/`.
- **Workflow & Campaign Orchestration Foundation** (Apache License 2.0 / BSD permissive components), substantially refactored and hardened for multi-tenant PG17 RLS and Bangladesh compliance.
- **Coturn** (`4.8.0`, BSD-3-Clause License) for STUN/TURN WebRTC NAT traversal.
- **PostgreSQL 17 + pgvector**, **Redis 7**, **MinIO**, **Next.js 15**, **React 19**, and **sip.js** under their respective open-source licenses.
