# Loki

## Purpose

Centralized log storage and LogQL querying for a small self-hosted environment. This
template uses Loki single-binary mode, TSDB schema v13, local filesystem storage, and
30-day retention.

## Setup

1. Copy `LOKI_PORT` from `.env.example` into the repository root `.env` if the default
   port is unsuitable.
2. Create the persistent data directory and grant it to Loki's container user:

   ```bash
   sudo install -d -o 10001 -g 10001 -m 0750 "${DATA_ROOT}/loki"
   ```

3. Ensure the external shared network exists.
4. Keep published port 3001 private. Loki authentication is disabled for this single-tenant
   template, so firewall access to Grafana and approved collectors only.

## Deploy

```bash
docker compose -f stacks/03-monitoring-observability/loki/compose.yml up -d
```

## Ports

| Port | Protocol | Purpose | Exposure |
| --- | --- | --- | --- |
| `${LOKI_PORT:-3001}` | TCP | Loki HTTP API and ingestion; forwards to container port 3100 | Private LAN only |
| 9096 | TCP | Internal Loki gRPC listener | Not published |

## Client and access notes

- Grafana datasource URL on the shared network: `http://loki:3100`
- Readiness endpoint: `http://loki:3100/ready`
- Collector write endpoint: `http://<loki-host>:3001/loki/api/v1/push`

## Notes

- Image: `docker.io/grafana/loki:3.7.9`.
- Retention: `720h` (30 days), enforced by the Compactor.
- Data is stored under `${DATA_ROOT}/loki`.
- This filesystem-backed, single-replica design is suitable for a small homelab but is
  not a highly available object-store deployment.
- Anonymous Grafana Labs usage reporting is disabled.
- Compose status: compose-untested; this mirrors the Swarm stack in production use.

## Rollback

```bash
docker compose -f stacks/03-monitoring-observability/loki/compose.yml down
```

This leaves `${DATA_ROOT}/loki` intact. Remove it only after confirming the stored logs
are no longer needed.
