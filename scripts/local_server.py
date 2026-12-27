"""Lightweight local server for Android Termux (on-phone) or PC LAN mobile execution.
Serves docs/ PWA at / and executes local builds + YouTube uploads on background threads.

Usage:
  python scripts/local_server.py --port 8787
"""
import argparse
import json
import mimetypes
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
STATE = {
    "status": "idle",
    "message": "Ready on local device.",
    "summary": None,
    "started_at": None,
    "error": "",
}
LOCK = threading.Lock()


def worker_run(payload: dict):
    mode = payload.get("action_mode", "preview")
    prev_script_backup = ""
    if mode == "revise" and (ROOT / "work/job/script.json").is_file():
        prev_copy = ROOT / "work/prev_script.json"
        prev_copy.parent.mkdir(parents=True, exist_ok=True)
        prev_copy.write_text((ROOT / "work/job/script.json").read_text(encoding="utf-8"), encoding="utf-8")
        prev_script_backup = str(prev_copy)

    cmd = [
        sys.executable,
        str(ROOT / "scripts/run_pipeline.py"),
        "--topic", payload.get("topic", "Hindi Story"),
        "--raw-story", payload.get("raw_story", ""),
        "--action-mode", mode,
        "--revision-notes", payload.get("revision_notes", ""),
        "--prev-script", prev_script_backup,
        "--style", payload.get("style", "inside-out-hindi"),
        "--duration", str(payload.get("duration_sec", 65)),
        "--voice", payload.get("voice", "hi-IN-MadhurNeural"),
        "--privacy", payload.get("privacy", "public"),
    ]
    if payload.get("skip_upload") or mode in ("preview", "revise"):
        cmd.append("--skip-upload")
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if p.returncode != 0:
            raise RuntimeError((p.stdout or "")[-1000:] + "\n" + (p.stderr or "")[-1000:])
        summary_file = ROOT / "work/job/run_summary.json"
        summary = json.loads(summary_file.read_text(encoding="utf-8")) if summary_file.exists() else {}
        with LOCK:
            STATE["status"] = "completed"
            STATE["summary"] = summary
            STATE["message"] = "Completed cleanly!"
            STATE["error"] = ""
    except Exception as e:
        with LOCK:
            STATE["status"] = "failed"
            STATE["error"] = str(e)
            STATE["message"] = f"Failed: {str(e).splitlines()[-1] if str(e) else 'error'}"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send_json(self, code: int, obj: dict):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/status":
            with LOCK:
                return self._send_json(200, dict(STATE))
        if path == "/api/preview/short.mp4":
            mp4 = ROOT / "work/job/renders/short.mp4"
            if not mp4.exists():
                self.send_error(404)
                return
            data = mp4.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        target = (DOCS / rel).resolve()
        if not str(target).startswith(str(DOCS.resolve())) or not target.is_file():
            self.send_error(404)
            return
        mime, _ = mimetypes.guess_type(str(target))
        if target.suffix == ".webmanifest":
            mime = "application/manifest+json"
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path.split("?")[0] != "/api/run":
            self.send_error(404)
            return
        ln = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(ln) or "{}")
        with LOCK:
            if STATE["status"] == "running":
                return self._send_json(409, {"error": "A video build is already running."})
            STATE["status"] = "running"
            STATE["summary"] = None
            STATE["error"] = ""
            STATE["started_at"] = time.time()
            STATE["message"] = f"Generating ({payload.get('style', 'inside-out-hindi')}) on local device..."
        threading.Thread(target=worker_run, args=(payload,), daemon=True).start()
        return self._send_json(202, {"started": True})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=8787)
    args = ap.parse_args()
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Hindi Shorts Local Studio running at http://127.0.0.1:{args.port}/", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
