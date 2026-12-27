#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
# Run directly inside Android Termux (install Termux from F-Droid / GitHub, NOT outdated Play Store build)
pkg update -y && pkg upgrade -y
pkg install -y python nodejs ffmpeg x11-repo
pkg install -y chromium

python -m pip install --upgrade pip
pip install -r requirements.txt

export CHROME="$(command -v chromium-browser || command -v chromium)"
echo "Using headless browser: $CHROME"
echo "Open on your Android browser -> http://127.0.0.1:8787/  (switch mode to Local Device)"
python scripts/local_server.py --host 127.0.0.1 --port 8787
