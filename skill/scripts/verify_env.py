"""Environment verifier for the hindi-story-shorts skill.
Checks Python >= 3.10 packages (edge_tts, numpy, scipy), Node.js, ffmpeg/ffprobe, and Chrome/Edge binary.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path


def check_cmd(name, args):
    exe = shutil.which(name)
    if not exe:
        return False, f"NOT FOUND on PATH: {name}"
    try:
        out = subprocess.run([exe, *args], capture_output=True, text=True, timeout=8)
        line = (out.stdout or out.stderr).splitlines()[0] if (out.stdout or out.stderr) else "ok"
        return True, f"{exe} ({line.strip()})"
    except Exception as e:
        return False, f"{exe} failed: {e}"


def find_browser():
    env_b = os.environ.get("CHROME")
    if env_b and Path(env_b).exists():
        return env_b
    local = os.environ.get("LOCALAPPDATA", "")
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/snap/bin/chromium",
        "C:/Program Files/Google/Chrome/Application/chrome.exe",
        "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
        "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
        "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
        str(Path(local) / "Google/Chrome/Application/chrome.exe") if local else "",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return c
    if local and (Path(local) / "ms-playwright").exists():
        for p in sorted((Path(local) / "ms-playwright").glob("chromium-*/chrome-win*/chrome.exe"), reverse=True):
            return str(p)
    return None


def main():
    print("=== hindi-story-shorts Environment Check ===")
    ok_all = True

    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    py_ok = sys.version_info >= (3, 10)
    print(f"[{'OK' if py_ok else 'FAIL'}] Python: {py_ver} ({sys.executable})")
    ok_all &= py_ok

    for pkg in ("edge_tts", "numpy", "scipy"):
        try:
            __import__(pkg)
            print(f"[OK] Python package: {pkg}")
        except ImportError:
            print(f"[FAIL] Missing Python package: {pkg} -> pip install {pkg.replace('_', '-')}")
            ok_all = False

    for cmd, args in (("node", ["--version"]), ("ffmpeg", ["-version"]), ("ffprobe", ["-version"])):
        ok, info = check_cmd(cmd, args)
        print(f"[{'OK' if ok else 'FAIL'}] {cmd}: {info}")
        ok_all &= ok

    browser = find_browser()
    if browser:
        print(f"[OK] Headless browser: {browser}")
        if "ms-playwright" in browser and not os.environ.get("CHROME"):
            print(f"     Note: set CHROME={browser} before running node tools/capture.mjs")
    else:
        print("[FAIL] Headless browser not found (install Chrome/Edge or set CHROME=/path/to/chrome)")
        ok_all = False

    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
