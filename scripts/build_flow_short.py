"""Assemble Google Flow 9:16 MP4 clips into a finished narrated/captioned @RicksClips3000-style Short.

Usage:
  python scripts/build_flow_short.py flow/<slug>
  python scripts/build_flow_short.py flow/<slug> --upload --privacy public
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EP_DIR = ROOT / "src" / "films" / "episode"
PUB_EP_DIR = ROOT / "public" / "episode"
HISTORY_FILE = ROOT / "history.json"
IST = timezone(timedelta(hours=5, minutes=30))

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from run_daily import find_python, run  # noqa: E402


def natural_key(p: Path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.name)]


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        text=True,
    ).strip()
    return max(0.2, float(out))


def ass_time(sec: float) -> str:
    cs = max(0, round(sec * 100))
    h = cs // 360000
    m = (cs % 360000) // 6000
    s = (cs % 6000) // 100
    rem = cs % 100
    return f"{h}:{m:02d}:{s:02d}.{rem:02d}"


def build_ass(words: list[dict], out_ass: Path):
    merged = []
    for w in words:
        raw = (w.get("w") or "").strip()
        punct = (w.get("p") or "").strip()
        if raw.startswith("-") and merged:
            merged[-1]["w"] += raw
            if punct:
                merged[-1]["p"] = punct
            merged[-1]["e"] = w["e"]
        else:
            merged.append({"w": raw, "p": punct, "s": float(w["s"]), "e": float(w["e"])})

    lead = 0.13
    header = "\n".join([
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Cap,Inter Black,84,&H00F9FBFB,&H00F9FBFB,&H00060508,&H8C000000,-1,0,0,0,100,100,0,0,1,7,4,5,40,40,0,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])
    events = []
    for i, w in enumerate(merged):
        nxt = merged[i + 1] if i + 1 < len(merged) else None
        clean = f"{w['w']}{w['p']}".replace('"', "").replace("\u201c", "").replace("\u201d", "").strip()
        clean = clean.replace("{", "").replace("}", "")
        if not clean:
            continue
        s = max(0.0, w["s"] - lead)
        e = max(w["s"] + 0.12, nxt["s"] - lead) if nxt else w["e"] + 0.5
        color_tag = r"{\c&H003BD4FF&}" if re.search(r"[!?\u2014]", clean) else ""
        text = r"{\an5\pos(540,1354)}" + color_tag + clean
        events.append(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},Cap,,0,0,0,,{text}")

    out_ass.parent.mkdir(parents=True, exist_ok=True)
    out_ass.write_text(header + "\n" + "\n".join(events) + "\n", encoding="utf-8")


def prepare_audio(pack: dict, kpy: str, wpy: str) -> tuple[list[dict], float]:
    EP_DIR.mkdir(parents=True, exist_ok=True)
    PUB_EP_DIR.mkdir(parents=True, exist_ok=True)
    (EP_DIR / "episode.json").write_text(json.dumps(pack, indent=2, ensure_ascii=False), encoding="utf-8")
    (EP_DIR / "script.txt").write_text(pack["script"], encoding="utf-8")

    run([kpy, str(ROOT / "scripts" / "kokoro_voice.py"), "--film", "episode", "--voice", pack.get("voice", "am_puck"), "--speed", str(pack.get("speed", 1.18))])
    run([wpy, "-I", str(ROOT / "scripts" / "words.py"), "--film", "episode"])
    run([wpy, "-I", str(ROOT / "scripts" / "synth_audio.py"), "--film", "episode"])

    words = json.loads((EP_DIR / "words.json").read_text(encoding="utf-8"))
    words_set = {re.sub(r"[^\w']", "", w["w"]).lower() for w in words}
    valid_events = []
    for ev in pack.get("sfx", []):
        if not isinstance(ev, list) or len(ev) < 2:
            continue
        if not (PUB_EP_DIR / "sfx" / ev[0]).exists():
            continue
        tok = re.sub(r"[^\w']", "", str(ev[1])).lower()
        if tok in words_set:
            matched = next(w["w"] for w in words if re.sub(r"[^\w']", "", w["w"]).lower() == tok)
            valid_events.append([ev[0], matched, 0.04, -3, None, 0.08])

    sound_json = {
        "end": "last+0.45",
        "music": "music.mp3",
        "music_start": 0,
        "bed_under": 21,
        "lufs": -14.1,
        "ceiling_db": -1.0,
        "events": valid_events,
    }
    (EP_DIR / "sound.json").write_text(json.dumps(sound_json, indent=2), encoding="utf-8")
    total_dur = float(words[-1]["e"]) + 0.45 if words else 15.0
    return words, total_dur


def normalize_clips(clips: list[Path], pack: dict, total_dur: float, work_dir: Path) -> tuple[list[Path], list[float]]:
    scenes = pack.get("scenes") or []
    raw_weights = [float(scenes[i].get("duration_s", 7.0)) if i < len(scenes) else 7.0 for i in range(len(clips))]
    weight_sum = sum(raw_weights) or 1.0
    slots = [total_dur * (w / weight_sum) for w in raw_weights]
    if len(slots) > 1:
        slots[-1] = max(0.5, total_dur - sum(slots[:-1]))

    norm_dir = work_dir / "norm"
    norm_dir.mkdir(parents=True, exist_ok=True)
    norm_clips = []
    for idx, (clip, slot) in enumerate(zip(clips, slots)):
        src_dur = probe_duration(clip)
        dst = norm_dir / f"c_{idx:02d}.mp4"
        vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1,format=yuv420p"
        cmd = ["ffmpeg", "-y", "-v", "error"]
        if src_dur >= slot:
            cmd += ["-i", str(clip), "-t", f"{slot:.3f}", "-vf", vf]
        elif slot / src_dur <= 1.25:
            pts = slot / src_dur
            cmd += ["-i", str(clip), "-vf", f"setpts={pts:.4f}*PTS,{vf}", "-t", f"{slot:.3f}"]
        else:
            cmd += ["-stream_loop", "-1", "-i", str(clip), "-t", f"{slot:.3f}", "-vf", vf]
        cmd += ["-an", "-c:v", "libx264", "-preset", "fast", "-crf", "16", str(dst)]
        run(cmd)
        norm_clips.append(dst)
    return norm_clips, slots


def assemble_video(norm_clips: list[Path], total_dur: float, words: list[dict], work_dir: Path) -> Path:
    concat_txt = work_dir / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in norm_clips) + "\n", encoding="utf-8")
    stitched = work_dir / "stitched.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(stitched)])

    ass_path = work_dir / "captions.ass"
    build_ass(words, ass_path)
    captioned = work_dir / "captioned.mp4"
    ass_rel = ass_path.relative_to(ROOT).as_posix()
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(stitched),
        "-vf", f"ass={ass_rel}:fontsdir=public/fonts",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-an",
        str(captioned),
    ], cwd=ROOT)
    return captioned


def assemble_remotion(norm_clips: list[Path], slots: list[float], pack: dict, total_dur: float, words: list[dict], work_dir: Path, frame_to: int | None = None) -> Path:
    pub_tmp = ROOT / "public" / "flow_tmp"
    if pub_tmp.exists():
        shutil.rmtree(pub_tmp)
    pub_tmp.mkdir(parents=True, exist_ok=True)
    try:
        scenes = pack.get("scenes") or []
        total_frames = max(30, round(total_dur * 30))
        clip_defs = []
        cursor = 0
        for idx, (clip, slot) in enumerate(zip(norm_clips, slots)):
            dst = pub_tmp / clip.name
            shutil.copy2(clip, dst)
            dur_frames = (total_frames - cursor) if idx == len(norm_clips) - 1 else max(15, round(slot * 30))
            label = scenes[idx].get("label", "") if idx < len(scenes) else ""
            # Keep only beat hook/callout text cleanly without numbering prefix
            label = re.sub(r"^(Hook|Setup|Escalation|Failure|Twist|Payoff)\s*:\s*", "", label, flags=re.I)
            clip_defs.append({
                "src": f"flow_tmp/{clip.name}",
                "fromFrame": cursor,
                "durationInFrames": max(1, dur_frames),
                "playbackRate": 1,
                "label": label if idx == 0 else "",
            })
            cursor += dur_frames

        bursts = [
            {"a": round(total_dur * 0.42, 2), "b": round(total_dur * 0.42 + 0.55, 2), "cx": 0.5, "cy": 0.46},
            {"a": round(total_dur * 0.68, 2), "b": round(total_dur * 0.68 + 0.55, 2), "cx": 0.5, "cy": 0.46},
        ]
        props = {
            "title": pack.get("title", "Akkii Clips"),
            "durationInFrames": total_frames,
            "clips": clip_defs,
            "words": words,
            "bursts": bursts,
            "captions": True,
        }
        props_path = work_dir / "remotion_props.json"
        props_path.write_text(json.dumps(props, indent=2), encoding="utf-8")

        cmd = [
            "node", str(ROOT / "scripts" / "render.mjs"),
            "--id", "FlowOverlay",
            "--film", "episode",
            "--name", "flow_remotion",
            "--quality", "0",
            "--props", str(props_path),
        ]
        if frame_to is not None:
            cmd += ["--from", "0", "--to", str(frame_to)]
        run(cmd, cwd=ROOT)
        return ROOT / "out" / "episode" / "flow_remotion.mp4"
    finally:
        if pub_tmp.exists():
            shutil.rmtree(pub_tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("flow_dir", help="Path to flow/<slug> containing pack.json and clips/")
    ap.add_argument("--clips-dir", default="", help="Optional custom directory with *.mp4 clips")
    ap.add_argument("--remotion", action="store_true", help="Composite clips inside Remotion (whip-pans, SpeedLines & CapSans captions)")
    ap.add_argument("--from-to", type=int, default=None, help="Optional max frame for quick Remotion draft render")
    ap.add_argument("--upload", action="store_true", help="Upload finished Short to YouTube & IG Reels")
    ap.add_argument("--privacy", choices=["public", "unlisted", "private"], default=os.environ.get("YT_PRIVACY", "public"))
    ap.add_argument("--category", default=os.environ.get("YT_CATEGORY", "27"))
    ap.add_argument("--publish-at-utc", default=os.environ.get("YT_PUBLISH_AT_UTC", ""))
    ap.add_argument("--no-ig", action="store_true", help="Skip Instagram Reels cross-post")
    args = ap.parse_args()

    fdir = Path(args.flow_dir).resolve()
    pack_file = fdir / "pack.json"
    if not pack_file.exists():
        raise SystemExit(f"Missing {pack_file}")
    pack = json.loads(pack_file.read_text(encoding="utf-8-sig"))
    slug = pack["slug"]

    cdir = Path(args.clips_dir).resolve() if args.clips_dir else (fdir / "clips")
    clips = sorted([p for p in cdir.iterdir() if p.is_file() and p.suffix.lower() in {".mp4", ".mov", ".webm"}], key=natural_key) if cdir.exists() else []
    if not clips:
        raise SystemExit(f"No video clips found in {cdir}. Download Google Flow clips there as 01.mp4, 02.mp4, ...")
    print(f"Found {len(clips)} Flow clip(s) in {cdir}", flush=True)

    kpy = find_python("kokoro")
    wpy = find_python("whisper")
    words, total_dur = prepare_audio(pack, kpy, wpy)

    work_dir = ROOT / "work" / "flow_build" / slug
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    norm_clips, slots = normalize_clips(clips, pack, total_dur, work_dir)
    if args.remotion:
        captioned = assemble_remotion(norm_clips, slots, pack, total_dur, words, work_dir, frame_to=args.from_to)
    else:
        captioned = assemble_video(norm_clips, total_dur, words, work_dir)
    out_mp4 = ROOT / "out" / "episode" / f"{slug}.mp4"
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    run([wpy, "-I", str(ROOT / "scripts" / "mix.py"), "--film", "episode", str(captioned), str(out_mp4)])

    pkg = ROOT / "work" / slug
    (pkg / "renders").mkdir(parents=True, exist_ok=True)
    final_mp4 = pkg / "renders" / f"{slug}.mp4"
    shutil.copy2(out_mp4, final_mp4)
    (pkg / "script.json").write_text(json.dumps(pack, indent=2, ensure_ascii=False), encoding="utf-8")
    art_dir = ROOT / "work" / "artifacts"
    art_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out_mp4, art_dir / f"{slug}.mp4")
    print(f"Flow Short ready ({total_dur:.2f}s): {final_mp4}", flush=True)

    if not args.upload:
        return

    yt_cmd = [kpy, str(ROOT / "upload_to_youtube.py"), str(pkg), "--privacy", args.privacy, "--category", args.category]
    if args.publish_at_utc.strip():
        yt_cmd += ["--publish-at-utc", args.publish_at_utc.strip()]
    run(yt_cmd)

    ig_meta = {}
    if not args.no_ig and os.environ.get("IG_USER_ID", "").strip() and os.environ.get("IG_ACCESS_TOKEN", "").strip():
        ig_out = ROOT / "work" / "ig_latest.json"
        try:
            run([sys.executable, str(ROOT / "upload_to_instagram.py"), str(pkg), "--json-out", str(ig_out)])
            if ig_out.exists():
                ig_meta = json.loads(ig_out.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"WARNING: Instagram Reels upload failed (YouTube upload succeeded): {e}", flush=True)

    history = json.loads(HISTORY_FILE.read_text(encoding="utf-8")) if HISTORY_FILE.exists() else {"topics": [], "uploads": []}
    if pack["title"] not in history["topics"]:
        history["topics"].append(pack["title"])
    entry = {"date_ist": datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST"), "slug": slug, "title": pack["yt_title"], "privacy": args.privacy}
    if ig_meta.get("permalink"):
        entry["ig_url"] = ig_meta["permalink"]
    if ig_meta.get("media_id"):
        entry["ig_media_id"] = ig_meta["media_id"]
    history["uploads"].append(entry)
    HISTORY_FILE.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")
    run([sys.executable, str(ROOT / "scripts" / "update_dashboard.py")])


if __name__ == "__main__":
    main()
