# Prometheus (+ node-exporter + cAdvisor)

Metrics collection for the homelab. Bundled because they're a single logical unit:

- **prometheus** — scrapes & stores metrics (config in `prometheus.yml`, edit to add targets).
- **node-exporter** — host metrics (CPU, RAM, disk, network).
- **cadvisor** — per-container metrics.
- **kopia-state-exporter** *(optional, profile `kopia`)* — backup freshness from a Kopia server.

## Setup
- Point Grafana at `http://prometheus:9090`.
- `cadvisor` needs `privileged` + `/dev/kmsg`; on some hosts `systemd-resolved`/AppArmor
  may need tweaks. node-exporter uses `pid: host`.
- Add scrape targets by editing `prometheus.yml`, then restart the prometheus container.

## Optional: Kopia backup-freshness exporter

`kopia-state-exporter.py` is a small standard-library Python exporter. Every 15 minutes it
asks the Kopia server's control API to refresh its source list, then exports the newest
snapshot per source:

| Metric | Meaning |
| --- | --- |
| `kopia_exporter_up` | 1 if the last collection succeeded |
| `kopia_exporter_last_success_timestamp_seconds` | time of the last successful collection |
| `kopia_source_last_snapshot_timestamp_seconds` | end time of the newest snapshot |
| `kopia_source_last_snapshot_duration_seconds` | its duration |
| `kopia_source_last_snapshot_errors` / `_ignored_errors` | error counts |
| `kopia_source_last_snapshot_incomplete` | 1 if marked incomplete |
| `kopia_source_last_snapshot_size_bytes` / `_files` | size and file count |

Labels: `source` (client host), `user`, `path`.

Requirements:
- The kopia stack (`05-storage-backup-sync/kopia`) running on the shared network as `kopia-server`.
- `KOPIA_CONTROL_USERNAME` / `KOPIA_CONTROL_PASSWORD` in the central `.env` (same values the kopia stack uses).
- `KOPIA_TLS_CERT_FINGERPRINT` — the server cert is self-signed, so the exporter pins its SHA-256
  fingerprint instead of verifying a CA chain (command in `.env.example`).

Enable:

```bash
docker compose --profile kopia up -d
```

Then uncomment the `kopia_state` job in `prometheus.yml` and restart prometheus.

The exporter only calls `POST /api/v1/control/refresh` and `GET /api/v1/control/sources`; it never
writes to the repository. Note the control user itself can trigger snapshots, so keep the password
in the private `.env` only.

Example alert (Grafana or Prometheus rule): a source with no new snapshot for over 26 hours

```promql
time() - kopia_source_last_snapshot_timestamp_seconds > 26 * 3600
```

Also alert on `kopia_exporter_up == 0` so a broken exporter can't hide stale backups.
