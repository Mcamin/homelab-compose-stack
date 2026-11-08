"""Kopia backup-freshness exporter for Prometheus.

Polls a Kopia server's control API every COLLECT_INTERVAL_SECONDS and serves
per-source last-snapshot age, duration, errors and size on :9375/metrics.
Each cycle first POSTs /api/v1/control/refresh (re-reads manifests, no repository
writes), then GETs /api/v1/control/sources.

The Kopia server uses a self-signed certificate, so trust is a pinned SHA-256
fingerprint (KOPIA_TLS_CERT_FINGERPRINT) instead of a CA chain.

Environment:
  KOPIA_URL                      e.g. https://kopia-server:51515
  KOPIA_CONTROL_USER             control-API username (default: control)
  KOPIA_CONTROL_PASSWORD         control-API password, or
  KOPIA_CONTROL_PASSWORD_FILE    path to a file holding it (takes precedence)
  KOPIA_TLS_CERT_FINGERPRINT     SHA-256 fingerprint of the server certificate
  COLLECT_INTERVAL_SECONDS       default 900
Standard library only (python:3.12-alpine).
"""
import base64, hashlib, http.client, http.server, json, os, ssl, threading, time
from datetime import datetime

PORT = 9375
URL = os.environ["KOPIA_URL"].split("//", 1)[1]
HOST, KPORT = URL.split(":")[0], int(URL.split(":")[1].split("/")[0])
FP = os.environ["KOPIA_TLS_CERT_FINGERPRINT"].lower().replace(":", "")
INTERVAL = int(os.environ.get("COLLECT_INTERVAL_SECONDS", "900"))
PW_FILE = os.environ.get("KOPIA_CONTROL_PASSWORD_FILE")
if PW_FILE:
    with open(PW_FILE) as f:
        PW = f.read().strip()
else:
    PW = os.environ["KOPIA_CONTROL_PASSWORD"]
AUTH = "Basic " + base64.b64encode(f'{os.environ.get("KOPIA_CONTROL_USER", "control")}:{PW}'.encode()).decode()
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE  # self-signed: trust is the pinned fingerprint below
STATE = {"body": None}

def call(method, path, body=None):
    conn = http.client.HTTPSConnection(HOST, KPORT, timeout=120, context=CTX)
    try:
        conn.connect()
        got = hashlib.sha256(conn.sock.getpeercert(binary_form=True)).hexdigest()
        if got != FP:
            raise RuntimeError("kopia-server TLS fingerprint mismatch")
        conn.request(method, path, body=body, headers={"Authorization": AUTH, "Content-Type": "application/json"})
        resp = conn.getresponse()
        data = resp.read()
        if resp.status != 200:
            raise RuntimeError(f"{method} {path} -> HTTP {resp.status}")
        return json.loads(data or b"{}")
    finally:
        conn.close()

def ts(value):
    if not value:
        return None
    value = value.replace("Z", "+00:00")
    if "." in value:
        head, tail = value.split(".", 1)
        frac, tz = tail[:-6], tail[-6:]
        value = f"{head}.{frac[:6]}{tz}"
    return datetime.fromisoformat(value).timestamp()

def lbl(v):
    return str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")

HELP = [
    ("kopia_exporter_up", "1 if the last collection from the Kopia server succeeded."),
    ("kopia_exporter_last_success_timestamp_seconds", "Unix time of the last successful collection."),
    ("kopia_source_last_snapshot_timestamp_seconds", "End time of the newest snapshot per source."),
    ("kopia_source_last_snapshot_duration_seconds", "Duration of the newest snapshot."),
    ("kopia_source_last_snapshot_errors", "Fatal error count of the newest snapshot."),
    ("kopia_source_last_snapshot_ignored_errors", "Ignored error count of the newest snapshot."),
    ("kopia_source_last_snapshot_incomplete", "1 if the newest snapshot is marked incomplete."),
    ("kopia_source_last_snapshot_size_bytes", "Total size of the newest snapshot."),
    ("kopia_source_last_snapshot_files", "File count reported for the newest snapshot."),
]

def collect():
    call("POST", "/api/v1/control/refresh", b"{}")
    sources = call("GET", "/api/v1/control/sources").get("sources", [])
    series = {name: [] for name, _ in HELP}
    for s in sources:
        src, last = s.get("source", {}), s.get("lastSnapshot") or {}
        end = ts(last.get("endTime") or last.get("startTime"))
        if end is None:
            continue
        start = ts(last.get("startTime")) or end
        stats = last.get("stats") or {}
        # No status label: it changes (IDLE/UPLOADING/REMOTE) and would split series.
        labels = (f'source="{lbl(src.get("host"))}",user="{lbl(src.get("userName"))}",'
                  f'path="{lbl(src.get("path"))}"')
        series["kopia_source_last_snapshot_timestamp_seconds"].append((labels, end))
        series["kopia_source_last_snapshot_duration_seconds"].append((labels, max(end - start, 0)))
        series["kopia_source_last_snapshot_errors"].append((labels, stats.get("errorCount", 0)))
        series["kopia_source_last_snapshot_ignored_errors"].append((labels, stats.get("ignoredErrorCount", 0)))
        series["kopia_source_last_snapshot_incomplete"].append((labels, 1 if last.get("incompleteReason") else 0))
        series["kopia_source_last_snapshot_size_bytes"].append((labels, stats.get("totalSize", 0)))
        series["kopia_source_last_snapshot_files"].append((labels, stats.get("fileCount", 0)))
    return series

def render(series, up, last_ok):
    out = []
    for name, text in HELP:
        out += [f"# HELP {name} {text}", f"# TYPE {name} gauge"]
        if name == "kopia_exporter_up":
            out.append(f"{name} {up}")
        elif name == "kopia_exporter_last_success_timestamp_seconds":
            if last_ok:
                out.append(f"{name} {last_ok}")
        else:
            out += [f"{name}{{{l}}} {v}" for l, v in series.get(name, [])]
    return ("\n".join(out) + "\n").encode()

def loop():
    series, last_ok = {}, 0
    while True:
        try:
            series, last_ok, up = collect(), int(time.time()), 1
        except Exception as exc:  # keep last good series; signal failure via up=0
            up = 0
            print(f"collection failed: {exc}", flush=True)
        STATE["body"] = render(series, up, last_ok)
        time.sleep(INTERVAL)

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ("/", "/metrics") or STATE["body"] is None:
            self.send_response(404 if self.path not in ("/", "/metrics") else 503)
            self.end_headers()
            return
        body = STATE["body"]
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        return

threading.Thread(target=loop, daemon=True).start()
http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
