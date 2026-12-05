<!-- SPDX-License-Identifier: Apache-2.0 -->

# CallPilot AI FreeSWITCH Telephony Image

FreeSWITCH **v1.11.4**, built from source for CallPilot AI's standalone SIP & WebRTC telephony edge (`telephony/freeswitch/`).

Nothing site-specific is baked into the image. Runtime ESL ports, passwords, RTP bounds, and disclosure WAV paths are injected cleanly at container start via `docker-entrypoint.sh`.

- Platforms: `linux/amd64` and `linux/arm64`
- FreeSWITCH: tag `v1.11.4` (sofia-sip and spandsp pinned)
- Extra module: `mod_audio_stream` with `libwsc` linked statically and `libspeexdsp` linked explicitly
- Disclosure audio: Bangla (`disclosure_bn.wav`) & English (`disclosure_en.wav`) pre-installed under `/usr/local/freeswitch/sounds/callpilot/`
- Base image: `debian:bookworm-slim`

## Quick Start (Standalone Mode)

```bash
docker run -d --name freeswitch \
  -e CALLPILOT_STANDALONE_FREESWITCH=true \
  -e FS_ESL_PORT=8021 \
  -e FS_ESL_PASSWORD="$(openssl rand -hex 16)" \
  -e AICC_RECORDINGS_DIR=/var/spool/callpilot/recordings \
  -p 5060:5060/udp -p 5060:5060/tcp -p 7443:7443/tcp \
  callpilot-freeswitch:latest
```
