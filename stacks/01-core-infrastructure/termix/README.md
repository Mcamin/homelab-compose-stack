# Termix

Self-hosted SSH, SFTP, server management, and browser-based RDP/VNC/Telnet.

## Purpose

This stack provides:

- the Termix web UI and API
- encrypted storage for hosts, passwords, and SSH keys
- browser SSH and SFTP
- browser RDP/VNC/Telnet through Termix's built-in (native) remote-desktop engine
- a dedicated PostgreSQL sidecar for application state
- optional Traefik routing

Since Termix 26.10.2 the remote-desktop protocols are built into the Termix server, so no
`guacd` container is needed. The only exception is RD Gateway, which the native engine does not
support; see [External guacd](https://docs.termix.site/plugins/remote-desktop/#external-guacd-optional)
if you need it.

## Setup

1. Copy this stack's variables from `.env.example` into the central `../../../.env` and set
   `TERMIX_POSTGRES_PASSWORD` (`openssl rand -hex 32`).
2. Create the persistent and secret directories:

   ```bash
   sudo install -d -o 1000 -g 1000 -m 0700 /srv/homelab/config/termix/data
   sudo install -d -m 0700 /srv/homelab/config/termix/postgres
   sudo install -d -o root -g root -m 0700 /srv/homelab/secrets/termix
   ```

3. Generate the four keys without committing them:

   ```bash
   umask 077
   openssl rand -hex 64 | sudo tee /srv/homelab/secrets/termix/jwt_secret >/dev/null
   openssl rand -hex 32 | sudo tee /srv/homelab/secrets/termix/database_key >/dev/null
   openssl rand -hex 32 | sudo tee /srv/homelab/secrets/termix/encryption_key >/dev/null
   openssl rand -hex 32 | sudo tee /srv/homelab/secrets/termix/internal_auth_token >/dev/null
   ```

4. Create the external proxy network if it does not exist:

   ```bash
   docker network create ${PROXY_NETWORK:-homelab_proxy}
   ```

5. For the first start only, set `TERMIX_ALLOW_REGISTRATION=true`, then start the stack:

   ```bash
   docker compose up -d
   ```

6. Open `http://<host>:8080` (or the Traefik HTTPS hostname) and create the first administrator.
7. Set `TERMIX_ALLOW_REGISTRATION=false` again and run `docker compose up -d`. Enable the TOTP or
   Passkeys plugin for the admin account.

## Ports

| Port | Exposure | Purpose |
| --- | --- | --- |
| TCP 8080 | Host, configurable with `TERMIX_PORT` | Termix UI, API, WebSockets, uploads, and the native RDP/VNC/Telnet tunnels |
| TCP 5432 | Internal `backend` network only | PostgreSQL; never published |

## Client and access notes

- Traefik handles WebSockets automatically.
- SSH terminals and remote desktop sessions are long-lived; avoid short reverse-proxy timeouts.
- Do not impose a small request-body limit if the Termix file manager will upload large files.
- When using Traefik, set `TERMIX_TRUSTED_PROXIES` to the exact controlled proxy IP or network so audit logs receive real client IPs.
- Prefer a private DNS/VPN hostname. A server-management portal should not be exposed openly to the internet.

## Security notes

- The four key files are mandatory because `TERMIX_REQUIRE_EXTERNAL_SECRETS=true`.
- `ENCRYPTION_KEY` protects stored passwords and SSH keys. Losing or changing it makes existing
  Termix data unreadable. Never rotate the key files independently of the data.
- `DATABASE_KEY` only encrypts the SQLite dialect at rest. It is unused with PostgreSQL but still
  required as a file because of the setting above.
- Public and external-provider registration are disabled; only signed plugins are allowed.
- Plugins run inside the Termix process and are not sandboxed; install only what you need.
- Keep automatic updates off for this stateful, security-sensitive service (Arcane label in
  `compose.yml`). Review release notes and back up before upgrading.

## Validation

```bash
docker compose --env-file ../../../.env --env-file .env.example config >/dev/null
```

After starting, validate the web UI, SSH, RDP, file upload, WebSocket stability, audit-log client IPs, and persistence across a restart.

## Backup and update

Back up these together before every update:

- `${CONFIG_ROOT}/termix/data` (session recordings, RDP drive, plugin cache)
- the database: `docker exec termix-postgres pg_dump -U termix -d termix > termix.sql`
- the four key files in `${TERMIX_SECRETS_DIR}`
- `TERMIX_POSTGRES_PASSWORD`

Then change `TERMIX_IMAGE_TAG` and run `docker compose up -d`.

## Rollback

1. Stop the containers:

   ```bash
   docker compose down
   ```

2. Restore the previous `TERMIX_IMAGE_TAG`. If the update migrated or damaged data, restore the
   matching data directory, database dump and the original four key files.
3. Start the stack again with `docker compose up -d`.

Removing the containers does not delete the bind-mounted data.

## References

- https://docs.termix.site/install/server/docker
- https://docs.termix.site/plugins/remote-desktop/
- https://docs.termix.site/configure/reverse-proxy
- https://docs.termix.site/configure/security
- https://github.com/Termix-SSH/Termix
