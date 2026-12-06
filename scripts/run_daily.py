"""Daily orchestrator for the new automated 3D Shorts channel.
1. If queue/<slug>/ contains a pre-rendered MP4 (renders/*.mp4), uploads it directly.
2. Otherwise generates a fresh episode.json via GEMINI_API_KEY, synthesizes Kokoro + Whisper + audio mix,
   renders the 3D Remotion composition (single pass or parallel frame-range chunks), masters to -14.1 LUFS,
   and uploads to YouTube (unless --dry-run).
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
PREP_META_FILE = ROOT / "work" / "prep_meta.json"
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


def find_queued_episode():
    queued = sorted([d for d in QUEUE_DIR.iterdir() if d.is_dir() and not d.name.startswith(".")]) if QUEUE_DIR.exists() else []
    for qdir in queued:
        mp4s = sorted((qdir / "renders").glob("*.mp4"))
        if mp4s:
            return qdir
    return None


def upload_queued_episode(qdir: Path, kpy: str, privacy: str, category: str, dry_run: bool):
    print(f"Using pre-rendered queued episode: {qdir.name}", flush=True)
    meta_p = qdir / "script.json"
    meta = json.loads(meta_p.read_text(encoding="utf-8-sig")) if meta_p.exists() else {}
    if not dry_run:
        run([kpy, str(ROOT / "upload_to_youtube.py"), str(qdir), "--privacy", privacy, "--category", category])
        history = json.loads(HISTORY_FILE.read_text(encoding="utf-8")) if HISTORY_FILE.exists() else {"topics": [], "uploads": []}
        title = meta.get("title", qdir.name)
        if title not in history["topics"]:
            history["topics"].append(title)
        history["uploads"].append({"date_ist": datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST"), "slug": qdir.name, "title": meta.get("yt_title", title), "privacy": privacy})
        HISTORY_FILE.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")
        shutil.rmtree(qdir)


def prepare_episode(topic: str, kpy: str, wpy: str) -> dict:
    from generate_episode import generate_episode

    ep_path = generate_episode(topic)
    ep = json.loads(ep_path.read_text(encoding="utf-8"))
    slug = ep["slug"]

    run([kpy, str(ROOT / "scripts" / "kokoro_voice.py"), "--film", "episode", "--voice", ep["voice"], "--speed", str(ep["speed"])])
    run([wpy, "-I", str(ROOT / "scripts" / "words.py"), "--film", "episode"])
    run([wpy, "-I", str(ROOT / "scripts" / "synth_audio.py"), "--film", "episode"])

    words = json.loads((ROOT / "src" / "films" / "episode" / "words.json").read_text(encoding="utf-8"))
    word_set = {w["w"] for w in words}
    valid_events = []
    for ev in ep.get("sfx", []):
        tok = str(ev[1])
        if tok not in word_set and "-" in tok and tok.split("-")[0] in word_set:
            ev = [ev[0], tok.split("-")[0], *ev[2:]]
            tok = ev[1]
        if tok in word_set:
            valid_events.append(ev)

    sound_json = {
        "end": "last+0.45",
        "music": "music.mp3",
        "music_start": 0,
        "bed_under": 21,
        "lufs": -14.1,
        "ceiling_db": -1.0,
        "events": valid_events,
    }
    (ROOT / "src" / "films" / "episode" / "sound.json").write_text(json.dumps(sound_json, indent=2), encoding="utf-8")
    duration = float(words[-1]["e"]) + 0.45 if words else 10.0
    total_frames = max(1, round(duration * 30))

    meta = {"slug": slug, "total_frames": total_frames, "ep": ep}
    PREP_META_FILE.parent.mkdir(parents=True, exist_ok=True)
    PREP_META_FILE.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Prepared episode '{slug}': {total_frames} frames ({duration:.2f}s)", flush=True)
    return meta


def render_chunk(args, chunk_index: int, num_chunks: int):
    meta = json.loads(PREP_META_FILE.read_text(encoding="utf-8"))
    total_frames = int(meta["total_frames"])
    from_f = (total_frames * chunk_index) // num_chunks
    to_f = (total_frames * (chunk_index + 1)) // num_chunks - 1
    if from_f > to_f:
        print(f"Chunk {chunk_index}/{num_chunks} empty, skipping.", flush=True)
        return
    name = f"chunk_{chunk_index:02d}"
    run([
        "node", "scripts/render.mjs",
        "--id", "Episode",
        "--name", name,
        "--quality", str(args.quality),
        "--concurrency", str(args.concurrency),
        "--scale", str(args.scale),
        "--image-format", str(args.image_format),
        "--from", str(from_f),
        "--to", str(to_f),
    ])


def concat_chunks(num_chunks: int, out_dir: Path, raw_mp4: Path):
    by_name = {p.name: p for p in out_dir.rglob("chunk_*.mp4")}
    chunks = [by_name[f"chunk_{i:02d}.mp4"] for i in range(num_chunks) if f"chunk_{i:02d}.mp4" in by_name]
    if not chunks:
        raise FileNotFoundError(f"No rendered chunk_*.mp4 files found in {out_dir}")
    concat_file = out_dir / "concat.txt"
    concat_file.write_text("".join(f"file '{c.resolve().as_posix()}'\n" for c in chunks), encoding="utf-8")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", str(raw_mp4)])


def finalize_episode(meta: dict, raw_mp4: Path, kpy: str, wpy: str, privacy: str, category: str, dry_run: bool):
    ep = meta["ep"]
    slug = meta["slug"]
    out_dir = ROOT / "out" / "episode"
    mix_mp4 = out_dir / f"{slug}.mp4"
    run([wpy, "-I", str(ROOT / "scripts" / "mix.py"), "--film", "episode", str(raw_mp4), str(mix_mp4)])

    pkg = ROOT / "work" / slug
    (pkg / "renders").mkdir(parents=True, exist_ok=True)
    final_mp4 = pkg / "renders" / f"{slug}.mp4"
    shutil.copy2(mix_mp4, final_mp4)
    (pkg / "script.json").write_text(json.dumps(ep, indent=2, ensure_ascii=False), encoding="utf-8")
    art_dir = ROOT / "work" / "artifacts"
    art_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(mix_mp4, art_dir / f"{slug}.mp4")

    if dry_run:
        print(f"Dry run complete: {final_mp4}", flush=True)
        return

    run([kpy, str(ROOT / "upload_to_youtube.py"), str(pkg), "--privacy", privacy, "--category", category])
    history = json.loads(HISTORY_FILE.read_text(encoding="utf-8")) if HISTORY_FILE.exists() else {"topics": [], "uploads": []}
    if ep["title"] not in history["topics"]:
        history["topics"].append(ep["title"])
    history["uploads"].append({"date_ist": datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST"), "slug": slug, "title": ep["yt_title"], "privacy": privacy})
    HISTORY_FILE.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["full", "prep", "render-chunk", "finalize"], default="full")
    ap.add_argument("--chunk-index", type=int, default=0)
    ap.add_argument("--num-chunks", type=int, default=8)
    ap.add_argument("--topic", default=os.environ.get("SHORT_TOPIC", ""))
    ap.add_argument("--dry-run", action="store_true", default=os.environ.get("DRY_RUN", "").lower() == "true", help="Build and render without uploading to YouTube")
    ap.add_argument("--quality", default=os.environ.get("RENDER_QUALITY", "1"))
    ap.add_argument("--concurrency", default=os.environ.get("RENDER_CONCURRENCY", "1"))
    ap.add_argument("--scale", default=os.environ.get("RENDER_SCALE", "1"))
    ap.add_argument("--image-format", default=os.environ.get("REMOTION_IMAGE_FORMAT", "jpeg"))
    args = ap.parse_args()

    privacy = os.environ.get("YT_PRIVACY", "public").strip() or "public"
    category = os.environ.get("YT_CATEGORY", "27").strip() or "27"
    kpy = find_python("kokoro")
    wpy = find_python("whisper")

    if args.stage in ("full", "prep"):
        qdir = find_queued_episode()
        if qdir:
            if args.stage == "prep":
                print(f"Queue already has pre-rendered episode: {qdir.name}", flush=True)
                return
            upload_queued_episode(qdir, kpy, privacy, category, args.dry_run)
            return

    if args.stage == "prep":
        prepare_episode(args.topic.strip(), kpy, wpy)
        return

    if args.stage == "render-chunk":
        render_chunk(args, args.chunk_index, args.num_chunks)
        return

    if args.stage == "finalize":
        qdir = find_queued_episode()
        if qdir:
            upload_queued_episode(qdir, kpy, privacy, category, args.dry_run)
            return
        meta = json.loads(PREP_META_FILE.read_text(encoding="utf-8"))
        out_dir = ROOT / "out" / "episode"
        raw_mp4 = out_dir / "latest.mp4"
        concat_chunks(args.num_chunks, out_dir, raw_mp4)
        finalize_episode(meta, raw_mp4, kpy, wpy, privacy, category, args.dry_run)
        return

    meta = prepare_episode(args.topic.strip(), kpy, wpy)
    run([
        "node", "scripts/render.mjs",
        "--id", "Episode",
        "--name", "latest",
        "--quality", str(args.quality),
        "--concurrency", str(args.concurrency),
        "--scale", str(args.scale),
        "--image-format", str(args.image_format),
    ])
    raw_mp4 = ROOT / "out" / "episode" / "latest.mp4"
    finalize_episode(meta, raw_mp4, kpy, wpy, privacy, category, args.dry_run)


if __name__ == "__main__":
    main()
