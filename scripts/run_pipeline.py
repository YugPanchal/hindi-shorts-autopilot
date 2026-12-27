"""End-to-end autopilot runner: prompt/story -> Hindi TTS -> capture -> mix -> MP4 -> optional YouTube upload."""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from ai_generate import generate_story_and_shots
from upload_youtube import upload_via_youtube_api


def run(cmd: list[str], cwd: Path, env: dict | None = None):
    print(f"$ {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=cwd, env=env, check=True)


def verify_mp4(mp4: Path) -> dict:
    p = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-show_entries", "stream=codec_name,width,height,r_frame_rate", "-of", "json", str(mp4)],
        capture_output=True, text=True, check=True,
    )
    info = json.loads(p.stdout)
    v = next((s for s in info.get("streams", []) if s.get("width")), {})
    a = next((s for s in info.get("streams", []) if s.get("codec_name") == "aac"), {})
    dur = float(info["format"]["duration"])
    if not v or not a or dur < 3:
        raise RuntimeError(f"Invalid rendered MP4 streams/duration: {info}")
    return {"duration": round(dur, 2), "width": v["width"], "height": v["height"], "size_mb": round(mp4.stat().st_size / (1024 * 1024), 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", required=True)
    ap.add_argument("--raw-story", default="", help="Optional pasted Hindi story paragraphs/lines (bypasses LLM limits)")
    ap.add_argument("--action-mode", default="full", choices=("full", "preview", "revise", "upload"))
    ap.add_argument("--prev-script", default="", help="Path to previous script.json when revising")
    ap.add_argument("--revision-notes", default="", help="Requested changes when revising")
    ap.add_argument("--approved-mp4", default="", help="Path to approved short.mp4 when action-mode=upload")
    ap.add_argument("--approved-meta", default="", help="Path to approved youtube_meta.json when action-mode=upload")
    ap.add_argument("--style", default="inside-out-hindi", choices=("inside-out-hindi", "tall-tale-hindi"))
    ap.add_argument("--duration", type=int, default=65)
    ap.add_argument("--voice", default="hi-IN-MadhurNeural")
    ap.add_argument("--privacy", default="unlisted", choices=("public", "unlisted", "private"))
    ap.add_argument("--model", default=os.environ.get("GEMINI_MODEL", "gemini-3.8-flash"))
    ap.add_argument("--use-template", action="store_true", help="Render bundled reference story without calling an LLM")
    ap.add_argument("--skip-upload", action="store_true", help="Render & verify MP4 locally without uploading to YouTube")
    args = ap.parse_args()

    root = Path(__file__).resolve().parent.parent
    skill_dir = root / "skill"
    job = root / "work/job"

    if args.action_mode == "upload":
        mp4 = Path(args.approved_mp4) if args.approved_mp4 else (job / "renders/short.mp4")
        meta_p = Path(args.approved_meta) if args.approved_meta else (job / "youtube_meta.json")
        seo_meta = json.loads(meta_p.read_text(encoding="utf-8"))
        stats = verify_mp4(mp4)
        yt_url = ""
        if not args.skip_upload and os.environ.get("YT_REFRESH_TOKEN"):
            yt_url = upload_via_youtube_api(mp4, seo_meta, args.privacy)
        else:
            print("[INFO] YT_REFRESH_TOKEN not set; handing off approved release for Zapier YouTube upload.", flush=True)
        job.mkdir(parents=True, exist_ok=True)
        (job / "youtube_url.txt").write_text(yt_url, encoding="utf-8")
        summary = {"style": args.style, "topic": args.topic, "title": seo_meta["title"], "stats": stats, "youtube_url": yt_url}
        (job / "run_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        return

    if args.action_mode in ("preview", "revise"):
        args.skip_upload = True

    if job.exists():
        shutil.rmtree(job)
    shutil.copytree(skill_dir / "styles" / args.style / "template", job)
    for sub in ("data", "renders", "review"):
        d = job / sub
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)

    if args.use_template:
        sc = json.loads((job / "script.json").read_text(encoding="utf-8"))
        seo_meta = {
            "title": f"{sc.get('title', 'Hindi Story')} #Shorts"[:95],
            "description": f"{sc.get('title', '')}\n\n#HindiStories #Shorts",
            "tags": ["HindiStories", "Shorts", args.style],
        }
        (job / "youtube_meta.json").write_text(json.dumps(seo_meta, ensure_ascii=False, indent=2), encoding="utf-8")
        run([sys.executable, "tools/voice_hi.py", "."], job)
        run(["node", "tools/capture.mjs", "check"], job)
    else:
        seo_meta = generate_story_and_shots(
            project_dir=job,
            skill_dir=skill_dir,
            topic=args.topic,
            style=args.style,
            duration_sec=args.duration,
            voice=args.voice,
            model_id=args.model,
            raw_story=args.raw_story,
            prev_script_path=Path(args.prev_script) if args.prev_script else None,
            revision_notes=args.revision_notes,
        )

    run(["node", "tools/capture.mjs", "cues"], job)
    run([sys.executable, "tools/mix.py", "."], job)

    env = os.environ.copy()
    if args.style == "tall-tale-hindi":
        env.setdefault("FPS", "24")
        if sys.platform.startswith("linux") and not shutil.which("nvidia-smi"):
            env.setdefault("SOFTWARE_GL", "1")
            env.setdefault("QS", "&res=0.6&aa=0&shadow=1024")
    else:
        env.setdefault("FPS", "30")

    run(["node", "tools/capture.mjs", "sheet", "review/all.jpg", "2.0", "6"], job, env=env)
    mp4 = job / "renders/short.mp4"
    run(["node", "tools/capture.mjs", "video", str(mp4)], job, env=env)
    stats = verify_mp4(mp4)
    print(f"[VERIFIED] {mp4} -> {stats}", flush=True)

    yt_url = ""
    if not args.skip_upload and os.environ.get("YT_REFRESH_TOKEN"):
        yt_url = upload_via_youtube_api(mp4, seo_meta, args.privacy)
        (job / "youtube_url.txt").write_text(yt_url, encoding="utf-8")
    elif not args.skip_upload:
        print("[INFO] YT_REFRESH_TOKEN not configured; skipped direct YouTube upload.", flush=True)

    summary = {
        "style": args.style,
        "topic": args.topic,
        "title": seo_meta["title"],
        "stats": stats,
        "youtube_url": yt_url,
    }
    (job / "run_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    gh_sum = os.environ.get("GITHUB_STEP_SUMMARY")
    if gh_sum:
        with open(gh_sum, "a", encoding="utf-8") as f:
            f.write(f"## Hindi Short Generated\n- **Title:** {seo_meta['title']}\n- **Style:** `{args.style}`\n")
            f.write(f"- **Spec:** `{stats['duration']}s` (`{stats['width']}x{stats['height']}`, `{stats['size_mb']} MB`)\n")
            if yt_url:
                f.write(f"- **YouTube URL:** {yt_url}\n")


if __name__ == "__main__":
    main()
