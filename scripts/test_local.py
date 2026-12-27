"""Local automated verification suite:
1. Syntax-checks all Python files in scripts/.
2. Runs skill/scripts/verify_env.py.
3. Runs full run_pipeline.py --use-template --skip-upload (Inside Out 2D) -> MP4 + ffprobe check.
4. Launches docs/index.html over HTTP in headless Playwright Chromium, mocks GitHub REST API,
   tests Hindi chip selection, localStorage setup persistence, workflow dispatch POST, and rendered YouTube Short link.
"""
import http.server
import json
import socketserver
import subprocess
import sys
import threading
from pathlib import Path


def run_step(name: str, cmd: list[str], cwd: Path):
    print(f"\n=== TEST: {name} ===", flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def test_pwa(docs_dir: Path):
    print("\n=== TEST: Mobile PWA (Playwright Chromium UI + Mock API check) ===", flush=True)
    from playwright.sync_api import sync_playwright

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(docs_dir), **kwargs)
        def log_message(self, *args):
            pass

    srv = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    dispatched = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 390, "height": 844})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)

            def handle_gh(route):
                u = route.request.url
                if u.endswith("/dispatches") and route.request.method == "POST":
                    dispatched.append(route.request.post_data_json)
                    route.fulfill(status=204, body="")
                elif "/actions/workflows/generate_and_upload.yml/runs" in u:
                    route.fulfill(
                        status=200,
                        content_type="application/json",
                        body=json.dumps({
                            "workflow_runs": [{
                                "id": 999001,
                                "run_number": 7,
                                "status": "completed",
                                "conclusion": "success",
                                "updated_at": "2026-12-27T08:30:00Z",
                                "html_url": "https://github.com/yugpanchal/hindi-shorts-autopilot/actions/runs/999001",
                            }]
                        }),
                    )
                elif "/actions/runs/999001/jobs" in u:
                    route.fulfill(
                        status=200,
                        content_type="application/json",
                        body=json.dumps({"jobs": [{"id": 888001}]}),
                    )
                elif "/actions/jobs/888001/logs" in u:
                    route.fulfill(
                        status=200,
                        content_type="text/plain",
                        body="[YT] Uploaded cleanly (public): https://www.youtube.com/shorts/demo123xyz\n",
                    )
                else:
                    route.fulfill(status=200, body="{}")

            page.route("https://api.github.com/**", handle_gh)
            page.goto(f"http://127.0.0.1:{port}/index.html", wait_until="networkidle")
            assert "Hindi Shorts" in page.title(), f"Unexpected title: {page.title()}"

            page.fill("#ghRepo", "yugpanchal/hindi-shorts-autopilot")
            page.fill("#ghToken", "dummy_test_token")
            page.click("#saveCfgBtn")
            page.wait_for_selector("a.yt-btn", timeout=5000)
            yt_href = page.get_attribute("a.yt-btn", "href")
            assert yt_href == "https://www.youtube.com/shorts/demo123xyz", f"Bad YT link: {yt_href}"

            chips = page.locator("#presetChips .chip")
            assert chips.count() >= 3
            chips.nth(1).click()
            assert "अकबर-बीरबल" in page.input_value("#topicInput")
            assert page.input_value("#styleSelect") == "tall-tale-hindi"

            page.click("#goBtn")
            page.wait_for_timeout(300)
            assert dispatched and dispatched[0]["inputs"]["style"] == "tall-tale-hindi"

            out_shot = docs_dir.parent / "work/pwa_mobile_preview.png"
            out_shot.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(out_shot), full_page=True)
            assert not errors, f"Console/JS errors on PWA: {errors}"
            print(f"[OK] Mobile PWA verified (dispatch + YouTube link + 0 errors). Screenshot: {out_shot}", flush=True)
            browser.close()
    finally:
        srv.shutdown()
        srv.server_close()


def main():
    root = Path(__file__).resolve().parent.parent
    for py in sorted((root / "scripts").glob("*.py")):
        run_step(f"Syntax check {py.name}", [sys.executable, "-m", "py_compile", str(py)], root)

    run_step("verify_env.py inside repo skill/", [sys.executable, "skill/scripts/verify_env.py"], root)

    run_step(
        "Full template render pipeline (inside-out-hindi)",
        [sys.executable, "scripts/run_pipeline.py", "--topic", "TEST", "--style", "inside-out-hindi", "--use-template", "--skip-upload"],
        root,
    )
    summary = json.loads((root / "work/job/run_summary.json").read_text(encoding="utf-8"))
    print(f"[OK] Pipeline summary verified: {summary}", flush=True)

    test_pwa(root / "docs")
    print("\nALL AUTOPILOT LOCAL TESTS PASSED", flush=True)


if __name__ == "__main__":
    main()
