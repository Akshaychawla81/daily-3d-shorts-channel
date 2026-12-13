"""Daily orchestrator for Akkii Clips (3D Remotion default + live @RicksClips3000 & channel-winner topics).

Supports:
  --stage full         Single-machine end-to-end run (prep -> render -> mix -> upload)
  --stage prep         Generate 3D customProp.ts + episode.json, Kokoro voice, Whisper timing, music & SFX
  --stage render-chunk Render one chunk of frames via Remotion (--engine 3d)
  --stage finalize     Concatenate rendered chunks, master to -14.1 LUFS, upload to YouTube & IG Reels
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
EP_DIR = ROOT / "src" / "films" / "episode"
PUB_EP_DIR = ROOT / "public" / "episode"
HISTORY_FILE = ROOT / "history.json"
PREP_META_FILE = ROOT / "work" / "prep_meta.json"
IST = timezone(timedelta(hours=5, minutes=30))


def run(cmd: list[str], cwd: Path = ROOT, env: dict | None = None):
    print(f"+ {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=str(cwd), env=env, check=True)


def find_python(env_name: str) -> str:
    env_var = os.environ.get(f"{env_name.upper()}_PYTHON", "").strip()
    if env_var and Path(env_var).exists():
        return env_var
    if env_name == "kokoro":
        candidates = [
            Path.home() / ".faceless-shorts" / "venv" / "Scripts" / "python.exe",
            Path.home() / ".faceless-shorts" / "venv" / "bin" / "python",
        ]
    else:
        candidates = [
            Path.home() / ".gemini" / "config" / "skills" / "reverse-video" / ".venv" / "Scripts" / "python.exe",
            Path.home() / ".gemini" / "config" / "skills" / "reverse-video" / ".venv" / "bin" / "python",
        ]
    for c in candidates:
        if c.exists():
            return str(c)
    return sys.executable


def prepare_episode(topic: str, kpy: str, wpy: str, engine: str = "3d") -> dict:
    from generate_episode import generate_episode

    ep_path = generate_episode(topic, engine=engine)
    ep = json.loads(ep_path.read_text(encoding="utf-8"))
    slug = ep["slug"]

    run([kpy, str(ROOT / "scripts" / "kokoro_voice.py"), "--film", "episode", "--voice", ep["voice"], "--speed", str(ep["speed"])])
    run([wpy, "-I", str(ROOT / "scripts" / "words.py"), "--film", "episode"])
    run([wpy, "-I", str(ROOT / "scripts" / "synth_audio.py"), "--film", "episode"])

    words = json.loads((EP_DIR / "words.json").read_text(encoding="utf-8"))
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
        "bed_under": 18.5,
        "lufs": -14.1,
        "ceiling_db": -1.0,
        "events": valid_events,
    }
    (EP_DIR / "sound.json").write_text(json.dumps(sound_json, indent=2), encoding="utf-8")

    duration = float(words[-1]["e"]) + 0.45 if words else 10.0
    total_frames = max(1, round(duration * 30))

    meta = {"slug": slug, "total_frames": total_frames, "engine": engine, "ep": ep}
    PREP_META_FILE.parent.mkdir(parents=True, exist_ok=True)
    PREP_META_FILE.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Prepared {engine.upper()} episode '{slug}': {total_frames} frames ({duration:.2f}s)", flush=True)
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


def finalize_episode(meta: dict, raw_mp4: Path, kpy: str, wpy: str, privacy: str, category: str, dry_run: bool, upload_ig: bool = True):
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

    ig_meta = {}
    ig_user = os.environ.get("IG_USER_ID", "").strip()
    ig_token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if upload_ig and ig_user and ig_token:
        ig_out = ROOT / "work" / "ig_latest.json"
        try:
            run([sys.executable, str(ROOT / "upload_to_instagram.py"), str(pkg), "--json-out", str(ig_out)])
            if ig_out.exists():
                ig_meta = json.loads(ig_out.read_text(encoding="utf-8"))
        except Exception as e:
            if os.environ.get("IG_STRICT", "").lower() == "true":
                raise
            print(f"WARNING: Instagram Reels upload failed (YouTube upload succeeded): {e}", flush=True)
    elif upload_ig:
        print("Instagram Reels skipped (IG_USER_ID / IG_ACCESS_TOKEN not configured).", flush=True)

    history = json.loads(HISTORY_FILE.read_text(encoding="utf-8")) if HISTORY_FILE.exists() else {"topics": [], "uploads": []}
    if ep["title"] not in history["topics"]:
        history["topics"].append(ep["title"])
    entry = {"date_ist": datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST"), "slug": slug, "title": ep["yt_title"], "privacy": privacy}
    if ig_meta.get("permalink"):
        entry["ig_url"] = ig_meta["permalink"]
    if ig_meta.get("media_id"):
        entry["ig_media_id"] = ig_meta["media_id"]
    history["uploads"].append(entry)
    HISTORY_FILE.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["full", "prep", "render-chunk", "finalize"], default="full")
    ap.add_argument("--chunk-index", type=int, default=0)
    ap.add_argument("--num-chunks", type=int, default=10)
    ap.add_argument("--engine", choices=["3d", "25d"], default=os.environ.get("RENDER_ENGINE", "3d"))
    ap.add_argument("--topic", default=os.environ.get("SHORT_TOPIC", ""))
    ap.add_argument("--dry-run", action="store_true", default=os.environ.get("DRY_RUN", "").lower() == "true", help="Build and render without uploading to YouTube")
    ap.add_argument("--no-ig", action="store_true", default=os.environ.get("UPLOAD_TO_IG", "true").lower() == "false", help="Skip Instagram Reels cross-post")
    ap.add_argument("--skip-prep", action="store_true", help="Render existing generated episode without re-calling Gemini")
    ap.add_argument("--quality", default=os.environ.get("RENDER_QUALITY", "0"))
    ap.add_argument("--concurrency", default=os.environ.get("RENDER_CONCURRENCY", "2"))
    ap.add_argument("--scale", default=os.environ.get("RENDER_SCALE", "1"))
    ap.add_argument("--image-format", default=os.environ.get("REMOTION_IMAGE_FORMAT", "jpeg"))
    args = ap.parse_args()

    privacy = os.environ.get("YT_PRIVACY", "public").strip() or "public"
    category = os.environ.get("YT_CATEGORY", "27").strip() or "27"
    kpy = find_python("kokoro")
    wpy = find_python("whisper")

    if args.stage == "render-chunk":
        render_chunk(args, args.chunk_index, args.num_chunks)
        return

    if args.stage == "finalize":
        meta = json.loads(PREP_META_FILE.read_text(encoding="utf-8"))
        out_dir = ROOT / "out" / "episode"
        raw_mp4 = out_dir / "latest.mp4"
        concat_chunks(args.num_chunks, out_dir, raw_mp4)
        finalize_episode(meta, raw_mp4, kpy, wpy, privacy, category, args.dry_run, upload_ig=not args.no_ig)
        return

    if not args.skip_prep:
        for attempt in range(2):
            meta = prepare_episode(args.topic.strip(), kpy, wpy, engine=args.engine)
            if args.engine != "25d":
                break
            try:
                run(["node", "canvas25d/tools/capture.mjs", "check"])
                break
            except subprocess.CalledProcessError:
                if attempt == 1:
                    raise
                print("2.5D capture check failed after timing alignment; regenerating episode...", flush=True)
    else:
        meta = json.loads(PREP_META_FILE.read_text(encoding="utf-8"))
        if args.engine == "25d":
            run(["node", "canvas25d/tools/capture.mjs", "check"])

    if args.stage == "prep":
        return

    raw_mp4 = ROOT / "out" / "episode" / "latest.mp4"
    if args.engine == "25d":
        run(["node", "canvas25d/tools/capture.mjs", "video", str(raw_mp4)])
    else:
        run([
            "node", "scripts/render.mjs",
            "--id", "Episode",
            "--name", "latest",
            "--quality", str(args.quality),
            "--concurrency", str(args.concurrency),
            "--scale", str(args.scale),
            "--image-format", str(args.image_format),
        ])

    finalize_episode(meta, raw_mp4, kpy, wpy, privacy, category, args.dry_run, upload_ig=not args.no_ig)


if __name__ == "__main__":
    main()
