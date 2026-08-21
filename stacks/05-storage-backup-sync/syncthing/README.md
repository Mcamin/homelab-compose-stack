# Syncthing

## Purpose

Runs [Syncthing](https://syncthing.net/) as an always-on peer for decentralized,
encrypted file synchronization. Host directories below `${DATA_ROOT}/syncthing`
can be added as separate Syncthing folders without sharing unrelated data.

## Status

Prepared as a Compose mirror on 2026-08-21. It is **compose-untested** and the
corresponding private Swarm stack has not yet been deployment-verified.

## Setup

1. Copy the variables from `.env.example` into the repository root `.env`.
2. Create `${CONFIG_ROOT}/syncthing` and `${DATA_ROOT}/syncthing` with ownership
   matching the root `PUID` and `PGID` values.
3. Start the container and immediately configure a GUI username/password under
   **Actions -> Settings -> GUI**.
4. Add each synchronization root as a separate folder below `/data`.
5. Exchange device IDs only with approved peers and configure `.stignore`
   before the initial share.

The default GUI bind is `127.0.0.1`; keep it that way when managing locally.
For LAN access, bind to a specific trusted host address and firewall it. For
Traefik, enable the commented labels, provide authentication at the proxy, and
remove the direct GUI port if it is no longer needed.

## Ports

| Port | Protocol | Purpose |
| --- | --- | --- |
| `8384` | TCP/HTTP | Management GUI; localhost-only by default. |
| `22000` | TCP | Direct synchronization. |
| `22000` | UDP | QUIC synchronization. |
| `21027` | UDP | LAN discovery. |

Remote peers can normally connect through global discovery, NAT traversal and
encrypted relays. A public GUI URL is neither required nor recommended.

## Client and access notes

- Syncthing is synchronization, not backup; enable file versioning and maintain
  an independent backup.
- Use separate Syncthing folders for data with different device access rules.
- Do not synchronize a Git repository's `.git` directory between devices.
- Syncthing encrypts data in transit, but synchronized files are plaintext at
  rest on every trusted device.
- Avoid editing the same vault through both a network share and a synchronized
  local copy.

## Notes

- The persistent `/config` path contains the device certificate, identity and
  index; protect and back it up.
- Keep data-bearing image updates deliberate. Test upgrades and retain a config
  rollback before enabling update automation.
- The optional Traefik and update labels are intentionally commented.

## Rollback

Pause folders on all peers before stopping the hub so changes cannot propagate
during recovery:

```bash
docker compose down
```

The bind-mounted config and synchronized data remain available for reattachment.
Restore files from the independent backup only while every peer is paused.
