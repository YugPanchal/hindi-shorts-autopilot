"""Upload finished Short MP4 to YouTube directly via Data API v3 or notify a Zapier Catch Hook."""
import argparse
import json
import os
from pathlib import Path


def upload_via_youtube_api(video_path: Path, meta: dict, privacy: str) -> str:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    cid = os.environ.get("YT_CLIENT_ID")
    csec = os.environ.get("YT_CLIENT_SECRET")
    rtok = os.environ.get("YT_REFRESH_TOKEN")
    if not (cid and csec and rtok):
        raise RuntimeError("Missing YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN environment variables.")

    creds = Credentials(
        token=None,
        refresh_token=rtok,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=cid,
        client_secret=csec,
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    creds.refresh(Request())
    yt = build("youtube", "v3", credentials=creds)

    body = {
        "snippet": {
            "title": (meta.get("title") or "Hindi Story #Shorts")[:95],
            "description": meta.get("description") or "#Shorts #HindiStories",
            "tags": meta.get("tags") or ["HindiStories", "Shorts"],
            "categoryId": str(meta.get("categoryId", "27")),
            "defaultLanguage": "hi",
            "defaultAudioLanguage": "hi",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(str(video_path), chunksize=4 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status:
            print(f"[YT] Upload progress: {int(status.progress() * 100)}%", flush=True)
    vid = resp["id"]
    url = f"https://www.youtube.com/shorts/{vid}"
    print(f"[YT] Uploaded cleanly ({privacy}): {url}", flush=True)
    return url


def notify_zapier_webhook(webhook_url: str, meta: dict, privacy: str, video_url: str = "") -> str:
    import requests

    payload = {
        "title": meta.get("title", "Hindi Story #Shorts"),
        "description": meta.get("description", "#Shorts"),
        "tags": ",".join(meta.get("tags", [])),
        "privacy": privacy,
        "video_url": video_url,
    }
    r = requests.post(webhook_url, json=payload, timeout=20)
    r.raise_for_status()
    return f"Zapier webhook triggered ({r.status_code})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", help="Path to rendered MP4")
    ap.add_argument("--meta", required=True, help="Path to youtube_meta.json")
    ap.add_argument("--privacy", default="unlisted", choices=("public", "unlisted", "private"))
    ap.add_argument("--release-url", default="", help="Optional public URL of MP4 for Zapier webhook")
    args = ap.parse_args()

    meta = json.loads(Path(args.meta).read_text(encoding="utf-8"))
    if os.environ.get("YT_REFRESH_TOKEN"):
        url = upload_via_youtube_api(Path(args.video), meta, args.privacy)
        Path("youtube_url.txt").write_text(url, encoding="utf-8")
    elif os.environ.get("ZAPIER_WEBHOOK_URL"):
        msg = notify_zapier_webhook(os.environ["ZAPIER_WEBHOOK_URL"], meta, args.privacy, args.release_url)
        print(msg)
        Path("youtube_url.txt").write_text(msg, encoding="utf-8")
    else:
        raise SystemExit("No YouTube credentials configured (need YT_* secrets or ZAPIER_WEBHOOK_URL).")


if __name__ == "__main__":
    main()
