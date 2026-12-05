"""Daily orchestrator for the new automated 3D Shorts channel.
1. If queue/<slug>/ contains a pre-rendered MP4 (renders/*.mp4), uploads it directly.
2. Otherwise generates a fresh episode.json via GEMINI_API_KEY, synthesizes Kokoro + Whisper + audio mix,
   renders the 3D Remotion composition, masters to -14.1 LUFS, and uploads to YouTube (unless --dry-run).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUEUE_DIR = ROOT / "queue"
HISTORY_FILE = ROOT / "history.json"
IST = timezone(timedelta(hours=5, minutes=30))


def run(cmd: list[str], cwd: Path = ROOT, env: dict | None = None):
    print(f"+ {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=str(cwd), env=env, check=True)


def find_python(kind: str) -> str:
    if kind == "kokoro":
        p = Path.home() / ".faceless-shorts" / "venv" / "Scripts" / "python.exe"
        if p.exists():
            return str(p)
    if kind == "whisper":
        p = Path.home() / ".gemini" / "config" / "skills" / "reverse-video" / ".venv" / "Scripts" / "python.exe"
        if p.exists():
            return str(p)
    return sys.executable


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", default=os.environ.get("SHORT_TOPIC", ""))
    ap.add_argument("--dry-run", action="store_true", default=os.environ.get("DRY_RUN", "").lower() == "true", help="Build and render without uploading to YouTube")
    ap.add_argument("--quality", default=os.environ.get("RENDER_QUALITY", "1"))
    ap.add_argument("--concurrency", default=os.environ.get("RENDER_CONCURRENCY", "1"))
    ap.add_argument("--scale", default=os.environ.get("RENDER_SCALE", "1"))
    args = ap.parse_args()

    privacy = os.environ.get("YT_PRIVACY", "public").strip() or "public"
    category = os.environ.get("YT_CATEGORY", "27").strip() or "27"

    queued = sorted([d for d in QUEUE_DIR.iterdir() if d.is_dir() and not d.name.startswith(".")]) if QUEUE_DIR.exists() else []
    kpy = find_python("kokoro")
    wpy = find_python("whisper")

    if queued:
        qdir = queued[0]
        mp4s = sorted((qdir / "renders").glob("*.mp4"))
        if mp4s:
            print(f"Using pre-rendered queued episode: {qdir.name}", flush=True)
            meta_p = qdir / "script.json"
            meta = json.loads(meta_p.read_text(encoding="utf-8-sig")) if meta_p.exists() else {}
            if not args.dry_run:
                run([kpy, str(ROOT / "upload_to_youtube.py"), str(qdir), "--privacy", privacy, "--category", category])
                history = json.loads(HISTORY_FILE.read_text(encoding="utf-8")) if HISTORY_FILE.exists() else {"topics": [], "uploads": []}
                title = meta.get("title", qdir.name)
                if title not in history["topics"]:
                    history["topics"].append(title)
                history["uploads"].append({"date_ist": datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST"), "slug": qdir.name, "title": meta.get("yt_title", title), "privacy": privacy})
                HISTORY_FILE.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")
                shutil.rmtree(qdir)
            return

    # Generate new episode via Gemini
    from generate_episode import generate_episode

    ep_path = generate_episode(args.topic.strip())
    ep = json.loads(ep_path.read_text(encoding="utf-8"))
    slug = ep["slug"]

    run([kpy, str(ROOT / "scripts" / "kokoro_voice.py"), "--film", "episode", "--voice", ep["voice"], "--speed", str(ep["speed"])])
    run([wpy, "-I", str(ROOT / "scripts" / "words.py"), "--film", "episode"])
    run([wpy, "-I", str(ROOT / "scripts" / "synth_audio.py"), "--film", "episode"])

    sound_json = {
        "end": "last+0.45",
        "music": "music.mp3",
        "music_start": 0,
        "bed_under": 21,
        "lufs": -14.1,
        "ceiling_db": -1.0,
        "events": ep.get("sfx", []),
    }
    (ROOT / "src" / "films" / "episode" / "sound.json").write_text(json.dumps(sound_json, indent=2), encoding="utf-8")

    run(["node", "scripts/render.mjs", "--id", "Episode", "--name", "latest", "--quality", str(args.quality), "--concurrency", str(args.concurrency), "--scale", str(args.scale)])
    out_dir = ROOT / "out" / "episode"
    raw_mp4 = out_dir / "latest.mp4"
    mix_mp4 = out_dir / f"{slug}.mp4"
    run([wpy, "-I", str(ROOT / "scripts" / "mix.py"), "--film", "episode", str(raw_mp4), str(mix_mp4)])

    # Stage into upload package for upload_to_youtube.py & CI artifact upload
    pkg = ROOT / "work" / slug
    (pkg / "renders").mkdir(parents=True, exist_ok=True)
    final_mp4 = pkg / "renders" / f"{slug}.mp4"
    shutil.copy2(mix_mp4, final_mp4)
    (pkg / "script.json").write_text(json.dumps(ep, indent=2, ensure_ascii=False), encoding="utf-8")
    art_dir = ROOT / "work" / "artifacts"
    art_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(mix_mp4, art_dir / f"{slug}.mp4")

    if args.dry_run:
        print(f"Dry run complete: {final_mp4}", flush=True)
        return

    run([kpy, str(ROOT / "upload_to_youtube.py"), str(pkg), "--privacy", privacy, "--category", category])
    history = json.loads(HISTORY_FILE.read_text(encoding="utf-8")) if HISTORY_FILE.exists() else {"topics": [], "uploads": []}
    if ep["title"] not in history["topics"]:
        history["topics"].append(ep["title"])
    history["uploads"].append({"date_ist": datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST"), "slug": slug, "title": ep["yt_title"], "privacy": privacy})
    HISTORY_FILE.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
