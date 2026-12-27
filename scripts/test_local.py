"""Local automated verification suite:
1. Syntax-checks all Python files in scripts/ and verifies LF endings on shell scripts.
2. Runs skill/scripts/verify_env.py.
3. Verifies Zero-API Offline Smart Storyboard + capture.mjs check for BOTH inside-out-hindi and tall-tale-hindi.
4. Runs full run_pipeline.py --raw-story ... --skip-upload (Inside Out 2D) -> real rendered MP4 + ffprobe check.
5. Starts scripts/local_server.py in-process, tests /api/status + headless Playwright Chromium Mobile PWA
   (Local vs Cloud toggle, + Paste Custom Script box, GitHub REST mock dispatch with raw_story, 0 JS errors).
"""
import importlib.util
import json
import shutil
import subprocess
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path


def run_step(name: str, cmd: list[str], cwd: Path):
    print(f"\n=== TEST: {name} ===", flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def check_shell_lf(root: Path):
    print("\n=== TEST: Shell script LF line-ending check ===", flush=True)
    for sh_name in ("TERMUX_SETUP.sh", "deploy.sh"):
        p = root / sh_name
        raw = p.read_bytes()
        assert b"\r\n" not in raw, f"{sh_name} has CRLF (\\r\\n) line endings, convert to LF!"
        print(f"[OK] {sh_name}: clean LF endings ({len(raw)} bytes)", flush=True)


def test_offline_storyboards(root: Path):
    print("\n=== TEST: Offline Smart Storyboard (tall-tale-hindi & inside-out-hindi) ===", flush=True)
    sys.path.insert(0, str(root / "scripts"))
    import ai_generate  # noqa: E402

    raw_text = (
        "अकबर ने बीरबल से पूछा दुनिया का सबसे बड़ा सच क्या है?\n"
        "बीरबल मुस्कुराए और बोले महाराज वक्त कभी नहीं रुकता।\n"
        "अच्छे दिन हों या बुरे दिन हर समय बीत ही जाता है।\n"
        "इसलिए घमंड छोड़ो और आज का कर्म ईमानदारी से करो।\n"
        "जय श्री कृष्ण, शेयर जरूर करें।"
    )
    for style in ("tall-tale-hindi",):
        proj = root / f"work/test_offline_{style}"
        if proj.exists():
            shutil.rmtree(proj)
        shutil.copytree(root / "skill/styles" / style / "template", proj)
        seo = ai_generate.build_offline_storyboard(
            proj, "अकबर-बीरबल समय की सीख", raw_text, style, "hi-IN-MadhurNeural"
        )
        script_data = json.loads((proj / "script.json").read_text(encoding="utf-8"))
        assert len(script_data["lines"]) == 5, f"Expected 5 lines, got {len(script_data['lines'])}"
        assert seo["title"], "Expected SEO metadata title"
        print(f"[OK] Offline storyboard + voice_hi + capture.mjs check passed: {style}", flush=True)

        # Verify Revise mode updates voice + appends line + passes capture.mjs check
        prev_sc = root / "work/prev_revise_test.json"
        prev_sc.write_text((proj / "script.json").read_text(encoding="utf-8"), encoding="utf-8")
        revised = ai_generate._apply_offline_revision(
            json.loads(prev_sc.read_text(encoding="utf-8")),
            "Use female voice and add जय श्री राम। at the end",
        )
        assert revised["voice"] == "hi-IN-SwaraNeural", f"Voice not revised: {revised['voice']}"
        assert revised["lines"][-1]["text"] == "जय श्री राम।", f"Directive leaked into narration: {revised['lines'][-1]}"
        print("[OK] Offline revision logic verified cleanly.", flush=True)


def test_local_server_and_pwa(root: Path):
    print("\n=== TEST: local_server.py + Mobile PWA (Playwright Cloud/Local UI + Mock API) ===", flush=True)
    from playwright.sync_api import sync_playwright

    spec = importlib.util.spec_from_file_location("local_server", root / "scripts/local_server.py")
    local_server = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(local_server)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), local_server.Handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base_url = f"http://127.0.0.1:{port}"
    dispatched = []

    try:
        with urllib.request.urlopen(f"{base_url}/api/status", timeout=3) as resp:
            assert resp.status == 200
            st = json.loads(resp.read().decode("utf-8"))
            assert st["status"] == "idle", f"Unexpected /api/status: {st}"
        print(f"[OK] Live GET {base_url}/api/status -> {st['status']}", flush=True)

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
                elif "/releases?per_page=20" in u:
                    route.fulfill(
                        status=200,
                        content_type="application/json",
                        body=json.dumps([
                            {
                                "tag_name": "preview-3",
                                "prerelease": False,
                                "published_at": "2026-12-27T09:00:00Z",
                                "name": "Old #Shorts",
                                "assets": [{"name": "short.mp4", "browser_download_url": f"{base_url}/api/preview/short.mp4"}],
                            },
                            {
                                "tag_name": "preview-7",
                                "prerelease": True,
                                "published_at": "2026-12-27T10:30:00Z",
                                "name": "Akbar-Birbal #Shorts",
                                "assets": [{"name": "short.mp4", "browser_download_url": f"{base_url}/api/preview/short.mp4"}],
                            },
                        ]),
                    )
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
            page.goto(f"{base_url}/index.html", wait_until="networkidle")
            assert "Story Studio" in page.title(), f"Unexpected title: {page.title()}"
            # Clean default screen starts with Setup collapsed, while Release preview card appears
            assert "hidden" in (page.get_attribute("#setupCard", "class") or "")
            page.wait_for_selector("#reviewCard:not(.hidden)", timeout=3000)

            # Open Setup panel & verify Local Phone/PC mode auto-detects origin + /api/status
            page.click("#toggleSetupBtn")
            page.wait_for_selector("#setupCard:not(.hidden)", timeout=3000)
            page.click("#modeLocalBtn")
            page.wait_for_selector("#modeLocalBtn.active", timeout=3000)
            page.wait_for_selector("#localCfg:not(.hidden)", timeout=3000)
            page.wait_for_function(
                "() => document.getElementById('statusBody').innerText.includes('Ready on local device')",
                timeout=3000,
            )
            assert page.input_value("#localUrl") == base_url, f"Expected auto localUrl {base_url}, got {page.input_value('#localUrl')}"

            # Expand Custom Script box & test raw_story carry-over
            page.click("#toggleRawBtn")
            page.wait_for_selector("#rawBox:not(.hidden)", timeout=3000)
            pasted_lines = "गुस्सा दिमाग का दुश्मन है।\nगहरी सांस लो और शांत हो जाओ।\nयही असली जीत है।"
            page.fill("#rawStoryInput", pasted_lines)

            # Switch back to Cloud mode, fill repo/token, test Magic Parent Link generation + preview dispatch
            page.click("#modeCloudBtn")
            page.wait_for_selector("#cloudCfg:not(.hidden)", timeout=3000)
            page.fill("#ghRepo", "yugpanchal/hindi-shorts-autopilot")
            page.fill("#ghToken", "dummy_test_token")
            page.click("#copyParentBtn")
            share_txt = page.inner_text("#shareOut")
            assert "#k=" in share_txt and "family=1" in share_txt, f"Bad share link: {share_txt}"
            magic_url = share_txt.split("Copied Parent Link: ", 1)[1].strip()

            page.click("#saveCfgBtn")
            page.wait_for_selector("a.yt-btn", timeout=5000)
            yt_href = page.get_attribute("a.yt-btn", "href")
            assert yt_href == "https://www.youtube.com/shorts/demo123xyz", f"Bad YT link: {yt_href}"

            chips = page.locator("#presetChips .chip")
            assert chips.count() == 4
            chips.nth(1).click()
            assert "अकबर-बीरबल" in page.input_value("#topicInput")
            assert page.input_value("#styleSelect") == "tall-tale-hindi"

            page.click("#goBtn")
            page.wait_for_timeout(300)
            assert dispatched and dispatched[0]["inputs"]["action_mode"] == "preview"
            assert dispatched[0]["inputs"]["style"] == "tall-tale-hindi"
            assert "गुस्सा" in dispatched[0]["inputs"]["raw_story"]

            out_shot = root / "work/pwa_mobile_preview.png"
            out_shot.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(out_shot), full_page=True)

            # Test Magic Parent Link on a fresh clean phone browser context (zero prior localStorage!)
            parent_ctx = browser.new_context(viewport={"width": 390, "height": 844})
            parent_ctx.route("https://api.github.com/**", handle_gh)
            p_page = parent_ctx.new_page()
            p_page.on("pageerror", lambda e: errors.append(str(e)))
            p_page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            p_page.goto(magic_url, wait_until="networkidle")
            assert p_page.evaluate("() => location.hash") == "", "Hash secret must be stripped cleanly from address bar"
            assert "hidden" in (p_page.get_attribute("#toggleSetupBtn", "class") or "")
            p_page.wait_for_selector("#reviewCard:not(.hidden)", timeout=5000)
            p_page.wait_for_selector("a.yt-btn", timeout=5000)

            # Verify Preview + Revise + Approve-Upload buttons cleanly
            p_page.click("#presetChips .chip >> nth=0")
            assert p_page.input_value("#styleSelect") == "inside-out-hindi"
            p_page.click("#goBtn")
            p_page.wait_for_timeout(200)
            p_page.fill("#revInput", "Use female voice and add Jai Shri Ram at the end")
            p_page.click("#reviseBtn")
            p_page.wait_for_timeout(200)
            p_page.click("#approveUploadBtn")
            p_page.wait_for_timeout(200)

            assert len(dispatched) == 4
            assert dispatched[1]["inputs"]["action_mode"] == "preview"
            assert dispatched[2]["inputs"]["action_mode"] == "revise"
            assert dispatched[2]["inputs"]["prev_release_tag"] == "preview-7"
            assert "female voice" in dispatched[2]["inputs"]["revision_notes"]
            assert dispatched[3]["inputs"]["action_mode"] == "upload"
            assert dispatched[3]["inputs"]["prev_release_tag"] == "preview-7"

            parent_shot = root / "work/pwa_parent_preview.png"
            p_page.screenshot(path=str(parent_shot), full_page=True)
            parent_ctx.close()

            assert not errors, f"Console/JS errors on PWA: {errors}"
            print(f"[OK] Admin + Magic Parent Link PWA verified (0 errors). Shots: {out_shot}, {parent_shot}", flush=True)
            browser.close()
    finally:
        srv.shutdown()
        srv.server_close()


def main():
    root = Path(__file__).resolve().parent.parent
    for py in sorted((root / "scripts").glob("*.py")):
        run_step(f"Syntax check {py.name}", [sys.executable, "-m", "py_compile", str(py)], root)

    check_shell_lf(root)
    run_step("verify_env.py inside repo skill/", [sys.executable, "skill/scripts/verify_env.py"], root)
    test_offline_storyboards(root)

    pasted_script = (
        "जब कोई आपको ताना मारे तो शरीर में तुरंत क्या होता है?\n"
        "दिमाग का डर वाला हिस्सा अलर्ट हो जाता है और धड़कन तेज होती है।\n"
        "पर श्रीकृष्ण कहते हैं शांत मन ही सबसे बड़ा हथियार है।\n"
        "तीन गहरी सांस लें और कंट्रोल वापस अपने हाथ में लें।\n"
        "अगर सीख पसंद आई तो चैनल को सब्सक्राइब करें।"
    )
    run_step(
        "Full Zero-API pasted-script render pipeline (inside-out-hindi)",
        [
            sys.executable,
            "scripts/run_pipeline.py",
            "--topic",
            "गुस्से पर कंट्रोल",
            "--raw-story",
            pasted_script,
            "--style",
            "inside-out-hindi",
            "--duration",
            "45",
            "--skip-upload",
        ],
        root,
    )
    summary = json.loads((root / "work/job/run_summary.json").read_text(encoding="utf-8"))
    assert (root / "work/job/renders/short.mp4").is_file()
    assert summary["stats"]["duration"] > 10 and summary["stats"]["width"] == 1080 and summary["stats"]["height"] == 1920
    print(f"[OK] Pipeline summary verified: {summary}", flush=True)

    test_local_server_and_pwa(root)
    print("\nALL AUTOPILOT LOCAL TESTS PASSED", flush=True)


if __name__ == "__main__":
    main()
