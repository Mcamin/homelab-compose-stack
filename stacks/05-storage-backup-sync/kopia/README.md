# Kopia

Fast, encrypted, deduplicated backups with a web dashboard (KopiaUI) and a
repository server that client agents on other machines can connect to.

## Overview

This stack runs `kopia server start` with TLS, serving:

- the **KopiaUI** dashboard (browse snapshots, restore, manage policies)
- the **repository server API** on port `51515` for remote client agents
- persistent repo config + generated TLS cert under `/app/config`
- optional Traefik labels (Kopia serves HTTPS itself — see note below)
- optional Diun update label

Cache and logs are kept as named volumes on purpose (regenerable, high-churn) so
they never get swept into your own backups.

## One-time setup (bootstrap the repository)

The server **reconnects** to an existing repository on start — you must create it
once first. Pick a backend and run it against the same config dir this stack mounts
(`${CONFIG_ROOT}/kopia/config`). Examples:

```bash
# Local filesystem repo:
docker run --rm -it \
  -e KOPIA_PASSWORD="$KOPIA_REPO_PASSWORD" \
  -v ${CONFIG_ROOT}/kopia/config:/app/config \
  -v /path/to/repo:/repo \
  kopia/kopia:0.21 repository create filesystem --path=/repo

# S3-compatible (e.g. Backblaze B2, iDrive e2, MinIO):
docker run --rm -it \
  -e KOPIA_PASSWORD="$KOPIA_REPO_PASSWORD" \
  -v ${CONFIG_ROOT}/kopia/config:/app/config \
  kopia/kopia:0.21 repository create s3 \
    --bucket=<bucket> --endpoint=<endpoint> \
    --access-key=<key> --secret-access-key=<secret>
```

The backend credentials are captured into the encrypted repo config during this
step — the running server then needs only `KOPIA_REPO_PASSWORD`.

## Run

1. Copy the variables from `.env.example` into the central `../../../.env` and set
   real passwords (all `change-me`).
2. Bootstrap the repository (above).
3. Add the paths you want to back up as read-only `/sources/...` mounts in
   `compose.yml`.
4. `docker compose up -d`, then open KopiaUI and define snapshot policies.

## Traefik note

Kopia terminates TLS itself with a **self-signed** cert (required for the agent
protocol). If proxying, Traefik must (a) talk to the backend over **HTTPS**
(`server.scheme=https`) and (b) use a `serversTransport` with
`insecureSkipVerify=true`. The commented labels in `compose.yml` show this.

## Client agents (other machines)

On another host, run Kopia in client mode against this server:
`--server-address`, `--server-cert-fingerprint`, plus the control username/password.
Point client snapshots at that host's own paths.

## Networks

- `shared` → repository-server API reachable by client agents
- `proxy` → reverse proxy exposure

## References

- Docs: https://kopia.io/docs/
- Image: `kopia/kopia`
