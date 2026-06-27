# RustDesk Server (OSS)

Self-hosted [RustDesk](https://rustdesk.com) remote-desktop infrastructure — your
own rendezvous + relay instead of RustDesk's public servers.

- `hbbs` — ID / rendezvous server (registration, heartbeat, NAT hole-punching).
- `hbbr` — relay server (used when a direct P2P connection can't be made).

## Setup

1. Add `TZ` and `DATA_ROOT` to the root `./.env` (see root `.env.example`), and the
   RustDesk vars from this folder's `.env.example`.
2. `docker compose up -d`
3. Grab the **public key** for clients (generated on first start):
   ```bash
   cat "${DATA_ROOT}/rustdesk/id_ed25519.pub"
   ```

## Client config

In the RustDesk app → **Settings → Network → ID/Relay Server**:

| Field | Value |
| --- | --- |
| ID Server | this host (hostname or IP) |
| Relay Server | leave blank (auto-handed via `-r`, or set the same host) |
| API Server | leave blank (Pro-only, OSS has none) |
| Key | contents of `id_ed25519.pub` |

## Ports

| Service | Port | Proto | Purpose |
| --- | --- | --- | --- |
| hbbs | 21115 | tcp | NAT type test |
| hbbs | 21116 | tcp | TCP hole punching + connection |
| hbbs | 21116 | **udp** | ID registration & heartbeat (**required**) |
| hbbs | 21118 | tcp | web-client websocket (optional) |
| hbbr | 21117 | tcp | relay |
| hbbr | 21119 | tcp | web-client websocket (optional) |

## Why `network_mode: host`

RustDesk needs the client's **real source IP** and **UDP 21116** for NAT-type
detection / hole punching. A bridge network with published ports SNATs the source
IP and breaks direct P2P, so both services run with `network_mode: host`
(Linux hosts only). On Docker Desktop (Mac/Windows) host mode is unavailable —
swap to explicit `ports:` if you must, accepting weaker NAT traversal.

## Notes

- **No web UI** — OSS has no admin console (that's RustDesk Pro). Configure via clients.
- **No reverse proxy** — RustDesk is raw TCP/UDP, not HTTP; Traefik is not involved.
- **Keep it off the public internet** — OSS has no server-side auth; reach it over a
  VPN (WireGuard/Twingate) rather than port-forwarding.
- **Back up the keypair** (`${DATA_ROOT}/rustdesk/id_ed25519*`) — losing it forces
  every client to re-key.
