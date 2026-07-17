# InfluxDB

InfluxDB 2.7 — a time-series database for metrics like health/fitness data and market data.
Reachable by other containers on the `shared` network as host `influxdb`, and via its built-in
web UI + HTTP API at `http://<host>:8086`. Data lives in `${DATA_ROOT}/influxdb` — back it up.

First launch runs an automatic setup from the `INFLUXDB_INIT_*` values in your `.env`
(user, password, org, bucket, admin token). Set a strong password and a long random admin
token before starting — the admin token is what apps (e.g. a Grafana datasource) use to
authenticate. Pinned to `2.7`; upgrading to 3.x is a breaking migration.
