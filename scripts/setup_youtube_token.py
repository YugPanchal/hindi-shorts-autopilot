"""One-time helper to generate YT_REFRESH_TOKEN from a Google Cloud Desktop OAuth client_secrets.json."""
import argparse
import json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description="Sign in to Google once and print GitHub Secrets for YouTube upload.")
    ap.add_argument("--secrets", default="client_secrets.json", help="Downloaded OAuth Desktop JSON from Google Cloud Console")
    args = ap.parse_args()

    p = Path(args.secrets)
    if not p.exists():
        raise SystemExit(
            f"Missing {p}. Create a Desktop OAuth Client ID in Google Cloud Console "
            "(enable YouTube Data API v3), download JSON as client_secrets.json, and re-run."
        )

    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(
        str(p), scopes=["https://www.googleapis.com/auth/youtube.upload"]
    )
    creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
    raw = json.loads(p.read_text(encoding="utf-8"))
    cfg = raw.get("installed") or raw.get("web") or {}

    print("\n=== Paste these 3 values into GitHub Repo Settings -> Secrets -> Actions ===")
    print(f"YT_CLIENT_ID     = {cfg.get('client_id', creds.client_id)}")
    print(f"YT_CLIENT_SECRET = {cfg.get('client_secret', creds.client_secret)}")
    print(f"YT_REFRESH_TOKEN = {creds.refresh_token}")


if __name__ == "__main__":
    main()
