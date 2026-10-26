# Linkwarden

Self-hosted bookmark management and webpage preservation with PostgreSQL and MeiliSearch.

Status: Compose template is untested and mirrors a verified Swarm deployment.

## Purpose

Linkwarden saves bookmarks and archived copies of webpages as screenshots, PDFs, readable text, and standalone HTML. The stack includes:

- Linkwarden web UI and background archiving worker
- PostgreSQL for application state
- MeiliSearch for advanced full-text search
- persistent directories for all three services

## Setup

1. Copy this stack's variables from `.env.example` into the central `../../../.env`.
2. Generate three different URL-safe secrets:

   ```bash
   openssl rand -hex 32  # LINKWARDEN_NEXTAUTH_SECRET
   openssl rand -hex 32  # LINKWARDEN_POSTGRES_PASSWORD
   openssl rand -hex 32  # LINKWARDEN_MEILI_MASTER_KEY
   ```

3. Create the persistent directories:

   ```bash
   sudo install -d -m 0750 "${DATA_ROOT}/linkwarden/data"
   sudo install -d -m 0700 "${DATA_ROOT}/linkwarden/postgres"
   sudo install -d -m 0750 "${DATA_ROOT}/linkwarden/meilisearch"
   ```

4. For direct access, keep `LINKWARDEN_URL=http://localhost:3000`. For Traefik, set it to the final HTTPS origin and enable the commented labels.
5. Start the stack:

   ```bash
   docker compose up -d
   ```

6. Create the initial administrator, then set `LINKWARDEN_DISABLE_REGISTRATION=true` and recreate Linkwarden.

## Ports

| Port | Exposure | Purpose |
| --- | --- | --- |
| TCP 3000 | Host, configurable with `LINKWARDEN_PORT` | Linkwarden UI and API |
| TCP 5432 | Backend network only | PostgreSQL |
| TCP 7700 | Backend network only | MeiliSearch |

PostgreSQL and MeiliSearch are not published.

## Client and access notes

- `LINKWARDEN_URL` is the complete browser origin without a trailing slash. Linkwarden adds `/api/v1/auth` for NextAuth.
- When using a reverse proxy, set `LINKWARDEN_URL` to the public HTTPS origin before creating accounts.
- The browser extension and mobile application should use the same origin.
- Database migrations run automatically when Linkwarden starts; back up before image upgrades.

## Security notes

- Docker's init shim is enabled for Linkwarden so the combined Node/web/worker
  process cannot accumulate unreaped browser or worker children.
- Keep `ALLOW_PRIVATE_NETWORK_ACCESS=false` and `ALLOW_INSECURE_TLS=false`. The template sets both explicitly.
- Linkwarden archives untrusted internet content with Chromium. Keep it patched and do not attach its databases to shared networks.
- Use separate random values for authentication, PostgreSQL, and MeiliSearch.
- Disable registration immediately after creating the first account.
- Prefer private DNS/VPN access rather than publishing this administrative archive openly.

## Notes

- `${DATA_ROOT}/linkwarden/data` contains archived pages, screenshots, PDFs, previews, and uploads.
- `${DATA_ROOT}/linkwarden/postgres` contains the primary database.
- `${DATA_ROOT}/linkwarden/meilisearch` contains the search index and is rebuildable from PostgreSQL.
- Back up the application directory, a PostgreSQL dump, and all three secrets together.
- Automatic container updates are intentionally discouraged because startup can apply database migrations.

## Validation

```bash
docker compose --env-file ../../../.env --env-file .env.example config >/dev/null
```

After starting, test login, registration lock-down, bookmark capture, screenshots/PDFs, full-text search, uploads, and persistence across a restart.

## Rollback

1. Run `docker compose down`.
2. Restore the previous Linkwarden image tag.
3. If a migration changed the database, restore the matching PostgreSQL dump and application-data backup.
4. Restore the original three secret values and run `docker compose up -d`.

Removing the containers does not delete the bind-mounted data.

## References

- https://docs.linkwarden.app/self-hosting/setup
- https://docs.linkwarden.app/self-hosting/environment-variables
- https://docs.linkwarden.app/self-hosting/reverse-proxy
- https://github.com/linkwarden/linkwarden/releases/tag/v2.16.3
