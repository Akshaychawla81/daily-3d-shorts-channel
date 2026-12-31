"""Daily Hyperframes Shorts generator for Akkii Clips.

Pipeline (single-runner, ~3-5 min end-to-end):
  1. Gemini text API picks a fresh everyday-engineering topic from a rotating domain,
     checks concept deduplication against history.json, and writes a tight 35-45s script
     (105-150 words, Frame-0 danger/myth hook, "You see," pivot, seamless loop ending)
     + 6 Hyperframes scene overlays + 3 photorealistic 9:16 image prompts + unique palette.
  2. Gemini image API (`gemini-2.5-flash-image`) renders 3 bespoke 9:16 macro/cutaway images
     (with a clean procedural gradient/blueprint fallback if image API is unavailable).
  3. Edge TTS synthesizes neural voiceover (rotating across 4 crisp voices).
  4. Faster-Whisper extracts exact word-level timestamps & builds gold-highlight `.ass` captions.
  5. Procedural NumPy/wave generates a ducked tech-pulse music bed + timed SFX hits.
  6. Hyperframes CLI renders 6 rapid-cut Ken Burns + HUD overlay scenes at 1080x1920 30fps.
  7. FFmpeg mixes audio, burns captions, masters loudness (-14 LUFS), and uploads to YouTube.
"""
import argparse
import asyncio
import base64
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import wave
from datetime import datetime, timedelta, timezone
from pathlib import Path

import edge_tts
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
HISTORY_FILE = ROOT / "history.json"
WORK_DIR = ROOT / "work" / "hf_daily"
ARTIFACTS_DIR = ROOT / "work" / "artifacts"
IST = timezone(timedelta(hours=5, minutes=30))
SR = 44100

TEXT_MODELS = [
    m.strip()
    for m in os.environ.get(
        "GEMINI_MODELS",
        "gemini-3.8-flash,gemini-3.6-flash,gemini-3.5-flash-lite,gemini-3-flash-preview,gemini-flash-latest",
    ).split(",")
    if m.strip()
]
IMAGE_MODELS = [
    m.strip()
    for m in os.environ.get(
        "GEMINI_IMAGE_MODELS",
        "gemini-3.1-flash-image,gemini-2.5-flash-image",
    ).split(",")
    if m.strip()
]
CF_ACCOUNT_ID = os.environ.get("CF_ACCOUNT_ID", "").strip()
CF_API_TOKEN = os.environ.get("CF_API_TOKEN", "").strip()

EDGE_VOICES = [
    "en-US-AndrewNeural",
    "en-US-ChristopherNeural",
    "en-GB-RyanNeural",
    "en-US-BrianNeural",
]

TOPIC_DOMAINS = [
    ("Everyday Locks, Fasteners & Hardware", "zipper teeth locks, drywall anchors, blind rivets, snap hooks, torque bolts"),
    ("Roads, Bridges & Civil Safety", "rumble strips, guardrail terminals, manhole covers, bridge expansion fingers, floodgates"),
    ("Tools, Presses & Shop Mechanisms", "ratchet wrenches, circular saw kerfs, hydraulic dampers, torque wrenches, vices"),
    ("Maritime, Submarines & Harbor Gear", "anchor flukes, bulbous bows, cavitation propellers, bilge valves, lock gates"),
    ("Railways, Metro & Heavy Track", "track frogs, rail expansion gaps, buffer stops, pantograph carbon strips, ballast stones"),
    ("Aviation, Helicopters & Spacecraft", "winglet vortices, pitot tubes, ejection seats, thermal tiles, thrust reversers"),
    ("Optics, Acoustics & Precision Gear", "anechoic wedges, tuning forks, parabolic reflectors, camera aperture blades"),
    ("Rescue, Fire & Survival Gear", "fire hose fog nozzles, escape slides, safety relief valves, climbing cam devices"),
]

BANNED_SUBJECTS = {
    "golf", "tennis", "baseball", "softball", "basketball", "soccer", "football",
    "pringles", "roller coaster", "coaster", "wine", "soda", "jerrycan", "padlock",
    "tape measure", "airplane window", "shipping container", "gas pump", "gas can",
    "sand barrel", "fresnel", "wasp waist", "firefighting", "layered steel",
    "curved wrench", "train wheel", "ship nose", "bulbous bow", "kafka",
}

STOPWORDS = {
    "the", "and", "why", "how", "what", "are", "is", "was", "have", "has", "need",
    "needs", "for", "with", "into", "from", "that", "this", "they", "he", "she",
    "shorts", "secret", "genius", "invisible", "deadly", "shape", "shaped", "tiny",
    "curve", "curved", "dents", "hole", "fuzz", "stitches", "dangerous", "saved",
    "save", "lives", "tool", "actually", "never",
}

PALETTES = [
    {"bg": "#070b14", "accent": "#f5b71b", "accent2": "#38bdf8", "danger": "#ef4444", "good": "#10b981"},
    {"bg": "#080f18", "accent": "#38bdf8", "accent2": "#fb923c", "danger": "#f43f5e", "good": "#22c55e"},
    {"bg": "#0d0b14", "accent": "#fb923c", "accent2": "#2dd4bf", "danger": "#ef4444", "good": "#34d399"},
    {"bg": "#07110e", "accent": "#34d399", "accent2": "#f5b71b", "danger": "#f43f5e", "good": "#10b981"},
    {"bg": "#0f0a12", "accent": "#facc15", "accent2": "#a78bfa", "danger": "#ef4444", "good": "#2dd4bf"},
]


def _subject_tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {w for w in words if len(w) > 2 and w not in STOPWORDS}


def call_gemini_text(prompt: str, api_key: str) -> tuple[str, str]:
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.9, "maxOutputTokens": 8192},
    }
    last_err = None
    for round_idx, wait_s in enumerate((4, 12, 24), 1):
        for model in TEXT_MODELS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=120) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                return model, data["candidates"][0]["content"]["parts"][0]["text"]
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", errors="replace")
                last_err = f"{model} HTTP {e.code}: {body[:200]}"
                print(f"[gemini-text r{round_idx}] {last_err}", flush=True)
                if e.code in (404, 429, 500, 502, 503, 504):
                    time.sleep(2)
                    continue
                raise RuntimeError(last_err) from e
            except Exception as e:
                last_err = f"{model}: {e}"
                print(f"[gemini-text r{round_idx}] {last_err}", flush=True)
                time.sleep(2)
        if round_idx < 3:
            time.sleep(wait_s)
    raise RuntimeError(f"All Gemini text models failed: {last_err}")


def generate_fallback_png(out_path: Path, bg_hex: str, accent_hex: str, seed: int):
    """Create a sleek dark radial-glow blueprint backdrop if image API fails."""
    w, h = 1080, 1920
    def hex_rgb(hx: str):
        hx = hx.lstrip("#")
        return np.array([int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)], dtype=np.float32)

    bg = hex_rgb(bg_hex)
    ac = hex_rgb(accent_hex)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cy = h * (0.44 + 0.08 * ((seed % 3) - 1))
    cx = w * (0.50 + 0.06 * (((seed + 1) % 3) - 1))
    dist = np.sqrt(((xx - cx) / 560.0) ** 2 + ((yy - cy) / 700.0) ** 2)
    glow = np.clip(1.0 - dist, 0.0, 1.0) ** 2.2
    img = bg[None, None, :] + glow[:, :, None] * (ac[None, None, :] * 0.42)
    # Subtle grid
    grid = ((xx.astype(np.int32) % 64 == 0) | (yy.astype(np.int32) % 64 == 0)).astype(np.float32)
    img += grid[:, :, None] * 14.0
    rgb = np.clip(img, 0, 255).astype(np.uint8)
    raw_ppm = out_path.with_suffix(".ppm")
    with raw_ppm.open("wb") as f:
        f.write(f"P6\n{w} {h}\n255\n".encode("ascii"))
        f.write(rgb.tobytes())
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw_ppm), str(out_path)], check=True)
    raw_ppm.unlink(missing_ok=True)


def generate_image(prompt: str, api_key: str, out_path: Path, bg_hex: str, accent_hex: str, seed: int) -> bool:
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": {"aspectRatio": "9:16"},
        },
    }
    # Priority 1: Gemini native image models (gemini-3.1-flash-image -> gemini-2.5-flash-image)
    for img_model in IMAGE_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{img_model}:generateContent?key={api_key}"
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            for pt in parts:
                inl = pt.get("inlineData") or pt.get("inline_data")
                if inl and inl.get("data"):
                    raw_bytes = base64.b64decode(inl["data"])
                    out_path.write_bytes(raw_bytes)
                    print(f"Image OK via {img_model} ({len(raw_bytes):,} bytes): {out_path.name}", flush=True)
                    return True
        except Exception as exc:
            print(f"Gemini image ({img_model}) unavailable ({out_path.name}): {exc}", flush=True)

    # Priority 2: Free Cloudflare Workers AI (FLUX.1-schnell, 10k neurons/day free)
    if CF_ACCOUNT_ID and CF_API_TOKEN:
        cf_url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/@cf/black-forest-labs/flux-1-schnell"
        try:
            req = urllib.request.Request(
                cf_url,
                data=json.dumps({"prompt": prompt[:900], "steps": 4}).encode("utf-8"),
                headers={"Authorization": f"Bearer {CF_API_TOKEN}", "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=90) as resp:
                raw_json = json.loads(resp.read().decode("utf-8"))
            b64_img = raw_json.get("result", {}).get("image")
            if b64_img:
                tmp = out_path.with_suffix(".cf.jpg")
                tmp.write_bytes(base64.b64decode(b64_img))
                subprocess.run([
                    "ffmpeg", "-y", "-v", "error", "-i", str(tmp),
                    "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
                    "-q:v", "2", str(out_path),
                ], check=True)
                tmp.unlink(missing_ok=True)
                print(f"Image OK via Cloudflare FLUX.1-schnell ({out_path.stat().st_size:,} bytes): {out_path.name}", flush=True)
                return True
        except Exception as exc:
            print(f"Cloudflare FLUX failed ({out_path.name}): {exc}", flush=True)

    # Priority 3: Free Pollinations.ai 9:16 render (cropped 8% off bottom to remove footer badge, scaled to 1080x1920)
    enc = urllib.parse.quote(prompt[:420])
    pol_url = f"https://image.pollinations.ai/prompt/{enc}?width=768&height=1344&nologo=true&seed={1000 + seed * 17}"
    for attempt in range(2):
        try:
            req = urllib.request.Request(pol_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=75) as resp:
                raw_bytes = resp.read()
            if len(raw_bytes) > 15000:
                tmp = out_path.with_suffix(".raw.jpg")
                tmp.write_bytes(raw_bytes)
                subprocess.run([
                    "ffmpeg", "-y", "-v", "error", "-i", str(tmp),
                    "-vf", "crop=iw:ih*0.92:0:0,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
                    "-q:v", "2", str(out_path),
                ], check=True)
                tmp.unlink(missing_ok=True)
                print(f"Image OK via Pollinations ({out_path.stat().st_size:,} bytes): {out_path.name}", flush=True)
                return True
        except Exception as exc:
            print(f"Pollinations attempt {attempt + 1} failed ({out_path.name}): {exc}", flush=True)
            time.sleep(3)

    # Priority 3: Clean procedural blueprint fallback
    print(f"Using procedural fallback backdrop for {out_path.name}", flush=True)
    generate_fallback_png(out_path, bg_hex, accent_hex, seed)
    return False


def extract_json(raw: str) -> dict:
    raw = raw.strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", raw, re.DOTALL)
    if m:
        raw = m.group(1)
    return json.loads(raw)


def build_plan(requested_topic: str, api_key: str) -> tuple[dict, int]:
    history = json.loads(HISTORY_FILE.read_text(encoding="utf-8")) if HISTORY_FILE.exists() else {"topics": [], "uploads": []}
    past = list({*history.get("topics", []), *[u.get("title", "") for u in history.get("uploads", []) if u.get("title")]})
    slot_idx = len(history.get("uploads", []))
    domain_name, domain_examples = TOPIC_DOMAINS[slot_idx % len(TOPIC_DOMAINS)]

    signals = ""
    if not requested_topic:
        try:
            sys.path.insert(0, str(ROOT / "scripts"))
            from trending_topics import gather_topic_signals
            sig = gather_topic_signals()
            ricks = "\n".join(f"- [{r['views']:,} views] {r['title']}" for r in sig.get("ricks_clips", [])[:8])
            if ricks:
                signals = f"\nVIRAL HOOK STYLE REFERENCE ONLY (DO NOT copy topics):\n{ricks}\n"
        except Exception as exc:
            print(f"Warning: trending lookup skipped ({exc})", flush=True)

    banned_str = ", ".join(sorted(BANNED_SUBJECTS))
    topic_rule = (
        f"Use this exact topic: {requested_topic}"
        if requested_topic
        else (
            f"TODAY'S DOMAIN: **{domain_name}** (ideas: {domain_examples}).\n"
            f"FORBIDDEN/ALREADY USED SUBJECTS (DO NOT REPEAT): {banned_str}.\n"
            "Pick ONE surprising, real-world everyday engineering mystery or hidden shape inside TODAY'S DOMAIN that viewers can visually recognize instantly."
        )
    )

    err_note = ""
    for attempt in range(4):
        prompt = f"""You are a viral YouTube Shorts director for Akkii Clips.
{topic_rule}
{signals}
Already uploaded titles (NEVER repeat or paraphrase): {json.dumps(past)}
{err_note}

Write a **35-45 second** viral explainer script + visual storyboard for **Hyperframes + 3 photorealistic 9:16 3D renders**.
STRICT VIRAL RULES (to break the 1.4K Shorts seed ceiling):
1. `script`: **105-140 words** (tight 35-44s at +10% voice speed). Short punchy sentences (7-13 words).
2. **Frame-0 Danger/Myth Hook (first sentence <= 12 words):** Start immediately with a visual mystery or consequence (e.g., "Sealing this tiny hole will destroy the lock." or "That crooked notch stops a train from derailing."). NEVER start with "Have you ever", "Did you know", or "Imagine".
3. Include the exact phrase **"You see,"** roughly halfway through to reveal the hidden physics.
4. **Seamless Loop Ending:** End the final sentence connecting smoothly back toward the opening line/idea (zero "subscribe", "follow", or CTAs).
5. `yt_title`: **4-7 words** in clean Title Case naming the familiar object/feature + `#Shorts` ONLY (ZERO emojis, ZERO question marks `?`, ZERO extra hashtags).
6. Provide **3 photorealistic vertical 9:16 image prompts** (`img_hook`, `img_cutaway`, `img_payoff`):
   - Every prompt MUST request dark moody studio lighting, crisp metallic/material detail, generous dark negative space in the upper third and lower third for titles/captions, and end with `"NO text, NO letters, NO numbers, NO logos, NO arrows, NO watermarks."`
   - `img_hook`: dramatic macro close-up of the real object highlighting the strange detail.
   - `img_cutaway`: photorealistic 3D engineering X-ray cutaway showing the internal mechanism and failure mode (water/heat/stress/friction/cracking).
   - `img_payoff`: clean hero macro render of the engineered solution working smoothly.

Return ONLY ONE valid JSON object:
{{
  "slug": "kebab-case-slug",
  "title": "Short Title",
  "yt_title": "Why X Has Y #Shorts",
  "yt_description": "2 crisp sentences explaining the hidden engineering + #Engineering #Physics #Shorts",
  "yt_tags": ["Shorts", "Engineering", "Physics", "HowItWorks", "HiddenDesign"],
  "script": "105-140 word script with danger/myth hook, 'You see,' pivot, seamless loop ending...",
  "img_hook": "Vertical 9:16 photorealistic macro 3D render ... bright crisp studio rim lighting ... NO text, NO letters, NO numbers, NO logos, NO arrows, NO watermarks.",
  "img_cutaway": "Vertical 9:16 photorealistic 3D engineering X-ray cutaway ... bright crisp studio lighting ... NO text, NO letters, NO numbers, NO logos, NO arrows, NO watermarks.",
  "img_payoff": "Vertical 9:16 photorealistic macro 3D hero render ... bright crisp studio lighting ... NO text, NO letters, NO numbers, NO logos, NO arrows, NO watermarks.",
  "svg_cutaway": "<svg viewBox='0 0 720 460' width='720' height='460' xmlns='http://www.w3.org/2000/svg'>...clean geometric engineering cross-section diagram of the PROBLEM/FAILURE using bold strokes, #38bdf8/#ef4444/#f5b71b fills, clear arrows, minimal short 1-2 word labels...</svg>",
  "svg_fix": "<svg viewBox='0 0 720 460' width='720' height='460' xmlns='http://www.w3.org/2000/svg'>...clean geometric engineering diagram of the ENGINEERED FIX using bold strokes, #10b981/#f5b71b/#e2e8f0 fills, clear motion/force arrows, minimal short 1-2 word labels...</svg>",
  "scenes": {{
    "hook_pill": "HIDDEN ENGINEERING",
    "hook_title": "Short 2-4 Word Hook",
    "hook_tag": "LOOK CLOSELY",
    "myth_pill": "COMMON MYTH",
    "myth_title": "Short Myth Headline",
    "myth_bad": "What people assume (3-5 words)",
    "myth_good": "What actually happens (3-5 words)",
    "xray_pill": "X-RAY CUTAWAY",
    "xray_title": "What Happens Inside",
    "xray_tag": "CORE CAUSE",
    "stress_left": "1. BUILDUP",
    "stress_right": "CRITICAL LIMIT",
    "stress_stamp": "FAILURE POINT",
    "fix_pill": "ENGINEERED FIX",
    "fix_title": "How It Saves It",
    "fix_note": "Short 4-6 word mechanism summary",
    "payoff_pill": "GENIUS DESIGN",
    "payoff_title": "One Tiny Detail",
    "chip_left": "FAILS WITHOUT IT",
    "chip_right": "WORKS WITH IT"
  }}
}}"""
        model, raw_text = call_gemini_text(prompt, api_key)
        try:
            plan = extract_json(raw_text)
            script = (plan.get("script") or "").strip()
            wc = len(script.split())
            if not (100 <= wc <= 155):
                raise ValueError(f"Script word count {wc} outside 100-155 range")
            low = script.lower()
            if "you see" not in low:
                raise ValueError("Script missing 'You see,' pivot")
            for b in ("subscribe", "follow for more", "like and", "link in bio"):
                if b in low:
                    raise ValueError(f"Banned CTA: {b}")
            yt_title = re.sub(r"[^\x20-\x7E]+", "", (plan.get("yt_title") or plan.get("title") or "").replace("?", "")).strip()
            if "#shorts" not in yt_title.lower():
                yt_title = f"{yt_title} #Shorts"
            plan["yt_title"] = yt_title[:100]
            if not requested_topic:
                combo = f"{plan.get('title', '')} {plan['yt_title']}".lower()
                for kw in BANNED_SUBJECTS:
                    if kw in combo:
                        raise ValueError(f"Repeated banned subject '{kw}'")
                cur_toks = _subject_tokens(combo)
                for prev in past:
                    ov = cur_toks & _subject_tokens(prev)
                    if len(ov) >= 2:
                        raise ValueError(f"Too similar to past video '{prev}' (shared {sorted(ov)})")
            slug = re.sub(r"[^a-z0-9-]+", "-", (plan.get("slug") or plan.get("title") or "short").lower()).strip("-")[:60]
            plan["slug"] = slug or "daily-engineering-short"
            print(f"Plan OK via {model}: '{plan['yt_title']}' ({wc} words)", flush=True)
            return plan, slot_idx
        except Exception as exc:
            err_note = f"\nPrevious attempt failed: {exc}. Fix carefully."
            print(f"Plan attempt {attempt + 1} rejected: {exc}", flush=True)
    raise RuntimeError("Failed to generate valid Hyperframes plan after 4 attempts")


async def synth_edge_tts_with_retry(text: str, voice: str, out_mp3: Path) -> bool:
    candidates = [voice, *[v for v in EDGE_VOICES if v != voice]]
    for attempt in range(4):
        v = candidates[attempt % len(candidates)]
        try:
            comm = edge_tts.Communicate(text, v, rate="+10%")
            await comm.save(str(out_mp3))
            if out_mp3.exists() and out_mp3.stat().st_size > 10000:
                print(f"Edge TTS OK ({v}, {out_mp3.stat().st_size:,} bytes)", flush=True)
                return True
        except Exception as exc:
            print(f"Edge TTS attempt {attempt + 1} ({v}) failed: {exc}", flush=True)
            await asyncio.sleep(2.5 * (attempt + 1))
    return False


def synth_kokoro_fallback(text: str, out_wav: Path):
    """Fallback to local Kokoro ONNX if Edge TTS blocks the CI runner IP."""
    ep_dir = ROOT / "src" / "films" / "episode"
    ep_dir.mkdir(parents=True, exist_ok=True)
    (ep_dir / "script.txt").write_text(text, encoding="utf-8")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "kokoro_voice.py"), "--film", "episode", "--voice", "am_puck", "--speed", "1.12"], check=True)
    src_wav = ROOT / "public" / "episode" / "voice.wav"
    if not src_wav.exists():
        raise FileNotFoundError(f"Kokoro fallback did not produce {src_wav}")
    shutil.copy2(src_wav, out_wav)
    print(f"Kokoro fallback voice OK ({out_wav.stat().st_size:,} bytes)", flush=True)


def write_wav(path: Path, samples: np.ndarray):
    s = np.clip(samples, -0.98, 0.98)
    pcm = (s * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def make_sfx_and_bgm(sfx_dir: Path, bgm_path: Path, duration: float, slot_idx: int):
    sfx_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(100 + slot_idx)

    # whoosh
    t = np.linspace(0, 0.34, int(SR * 0.34), endpoint=False)
    n = rng.standard_normal(len(t))
    env = np.sin(np.pi * t / 0.34) ** 1.6
    freq = 300 + 1850 * (t / 0.34)
    write_wav(sfx_dir / "whoosh.wav", env * (0.35 * np.sin(2 * np.pi * np.cumsum(freq) / SR) + 0.42 * np.convolve(n, np.ones(18) / 18, mode="same")) * 0.85)

    # boom
    t = np.linspace(0, 0.55, int(SR * 0.55), endpoint=False)
    f = 118 * np.exp(-t * 4.1) + 33
    write_wav(sfx_dir / "boom.wav", np.exp(-t * 5.0) * np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.90)

    # pop
    t = np.linspace(0, 0.10, int(SR * 0.10), endpoint=False)
    f = 580 * np.exp(-t * 20) + 195
    write_wav(sfx_dir / "pop.wav", np.exp(-t * 28) * np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.80)

    # crack/impact
    t = np.linspace(0, 0.30, int(SR * 0.30), endpoint=False)
    burst = np.exp(-t * 38) + 0.65 * np.exp(-((t - 0.08) ** 2) / 0.0005)
    write_wav(sfx_dir / "crack.wav", rng.standard_normal(len(t)) * burst * 0.78)

    # ding
    t = np.linspace(0, 0.75, int(SR * 0.75), endpoint=False)
    ding = (
        0.55 * np.sin(2 * np.pi * 880 * t) * np.exp(-t * 4.4)
        + 0.30 * np.sin(2 * np.pi * 1760 * t) * np.exp(-t * 6.5)
        + 0.15 * np.sin(2 * np.pi * 2640 * t) * np.exp(-t * 8.0)
    )
    write_wav(sfx_dir / "ding.wav", ding * 0.85)

    # tech-pulse BGM rotated by slot_idx
    bpm = 116 + (slot_idx % 5) * 3
    total_len = int(SR * (duration + 1.0))
    tt = np.linspace(0, duration + 1.0, total_len, endpoint=False)
    bgm = np.zeros(total_len, dtype=np.float64)
    beat_s = 60.0 / bpm
    scales = [
        [220.0, 261.63, 329.63, 293.66, 220.0, 246.94, 293.66, 196.0],
        [164.81, 196.00, 246.94, 220.00, 164.81, 196.00, 261.63, 246.94],
        [196.00, 233.08, 293.66, 261.63, 196.00, 220.00, 293.66, 174.61],
    ]
    notes = scales[slot_idx % len(scales)]
    for b in range(int((duration + 1.0) / beat_s)):
        start = int(b * beat_s * SR)
        seg_n = int(min(beat_s * 0.90 * SR, total_len - start))
        if seg_n <= 0:
            break
        lt = np.linspace(0, seg_n / SR, seg_n, endpoint=False)
        hz = notes[b % len(notes)]
        bgm[start : start + seg_n] += (0.44 * np.sin(2 * np.pi * hz * lt) + 0.16 * np.sin(2 * np.pi * hz * 2 * lt)) * np.exp(-lt * 6.5) * 0.28
        if b % 2 == 0:
            kn = min(int(0.16 * SR), total_len - start)
            kt = np.linspace(0, kn / SR, kn, endpoint=False)
            kf = 94 * np.exp(-kt * 21) + 42
            bgm[start : start + kn] += np.exp(-kt * 16) * np.sin(2 * np.pi * np.cumsum(kf) / SR) * 0.24
    bgm += 0.05 * (np.sin(2 * np.pi * (notes[0] / 2) * tt) + np.sin(2 * np.pi * (notes[0] * 0.75) * tt))
    fi, fo = min(int(0.4 * SR), total_len), min(int(1.2 * SR), total_len)
    bgm[:fi] *= np.linspace(0, 1, fi)
    bgm[-fo:] *= np.linspace(1, 0, fo)
    write_wav(bgm_path, bgm)


def fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h, m, s = int(sec // 3600), int((sec % 3600) // 60), int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        cs -= 100
        s += 1
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def build_ass(words: list[dict], accent_hex: str) -> str:
    hx = accent_hex.lstrip("#")
    # ASS BGR color format &H00BBGGRR&
    bgr = f"&H00{hx[4:6]}{hx[2:4]}{hx[0:2]}&".upper()
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,70,&H00FFFFFF,{bgr},&H00090D16,&H90000000,-1,0,0,0,100,100,1,0,1,7,4,2,70,70,295,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for i in range(0, len(words), 3):
        chunk = words[i : i + 3]
        for j, active in enumerate(chunk):
            st, en = active["s"], active["e"]
            if j + 1 < len(chunk):
                en = max(en, chunk[j + 1]["s"])
            elif i + 3 < len(words):
                en = min(max(en, st + 0.12), words[i + 3]["s"])
            parts = []
            for k, w in enumerate(chunk):
                txt = w["w"].strip()
                parts.append(rf"{{\c{bgr}\fscx108\fscy108}}{txt}{{\c&H00FFFFFF&\fscx100\fscy100}}" if k == j else txt)
            lines.append(f"Dialogue: 0,{fmt_ass_time(st)},{fmt_ass_time(en)},Cap,,0,0,0,,{' '.join(parts)}")
    return header + "\n".join(lines) + "\n"


def _esc(val: str) -> str:
    return html.escape(str(val or "").strip())


def _safe_svg(raw_svg: str, fallback_accent: str, mode: str) -> str:
    s = (raw_svg or "").strip()
    if "<svg" in s and "</svg>" in s and "<script" not in s.lower() and "onload" not in s.lower():
        m = re.search(r"<svg\b.*?</svg>", s, re.DOTALL | re.IGNORECASE)
        if m:
            svg = m.group(0)
            svg = re.sub(r"\s+on\w+\s*=\s*['\"][^'\"]*['\"]", "", svg, flags=re.IGNORECASE)
            if "style=" not in svg[:120].lower():
                svg = svg.replace("<svg", '<svg style="width:100%;height:auto;max-height:500px;display:block;"', 1)
            return svg
    # Clean crisp geometric fallback diagram if Gemini omits SVG
    if mode == "fix":
        return f"""<svg viewBox="0 0 720 420" style="width:100%;height:auto;display:block;" xmlns="http://www.w3.org/2000/svg">
  <rect x="30" y="30" width="660" height="360" rx="26" fill="rgba(16,185,129,0.12)" stroke="{fallback_accent}" stroke-width="4"/>
  <path d="M120 260 Q280 90 420 220 T610 150" fill="none" stroke="{fallback_accent}" stroke-width="10" stroke-linecap="round"/>
  <circle cx="120" cy="260" r="18" fill="#f8fafc"/>
  <circle cx="420" cy="220" r="18" fill="{fallback_accent}"/>
  <circle cx="610" cy="150" r="22" fill="#f5b71b"/>
</svg>"""
    return f"""<svg viewBox="0 0 720 420" style="width:100%;height:auto;display:block;" xmlns="http://www.w3.org/2000/svg">
  <rect x="30" y="30" width="660" height="360" rx="26" fill="rgba(239,68,68,0.10)" stroke="{fallback_accent}" stroke-width="4"/>
  <line x1="120" y1="210" x2="600" y2="210" stroke="#ef4444" stroke-width="10" stroke-dasharray="18 12"/>
  <circle cx="360" cy="210" r="78" fill="none" stroke="#f5b71b" stroke-width="8"/>
  <path d="M360 110 L360 175 M360 245 L360 310" stroke="#ef4444" stroke-width="10" stroke-linecap="round"/>
</svg>"""


def build_hyperframes_project(hf_dir: Path, plan: dict, pal: dict, duration: float, words: list[dict], has_real_hook: bool = True) -> list[float]:
    comp_dir = hf_dir / "compositions"
    comp_dir.mkdir(parents=True, exist_ok=True)
    sc = plan["scenes"]

    # Locate "You see" pivot to snap s3 X-ray reveal right onto the spoken reveal
    pivot_t = duration * 0.40
    for i in range(len(words) - 1):
        if words[i]["w"].lower().strip(".,!?") == "you" and words[i + 1]["w"].lower().strip(".,!?") == "see":
            pivot_t = max(8.0, min(duration * 0.56, words[i]["s"]))
            break

    s1_d = round(max(4.5, pivot_t * 0.52), 2)
    s2_d = round(max(3.8, pivot_t - s1_d), 2)
    t3 = round(s1_d + s2_d, 2)
    rem = max(14.0, duration - t3)
    s3_d = round(rem * 0.28, 2)
    s4_d = round(rem * 0.28, 2)
    s5_d = round(rem * 0.22, 2)
    s6_d = round(max(3.5, duration - (t3 + s3_d + s4_d + s5_d)), 2)
    total = round(t3 + s3_d + s4_d + s5_d + s6_d, 2)
    cuts = [0.0, s1_d, t3, round(t3 + s3_d, 2), round(t3 + s3_d + s4_d, 2), round(t3 + s3_d + s4_d + s5_d, 2)]

    (hf_dir / "package.json").write_text(json.dumps({"name": "hf-daily", "private": True, "type": "module"}, indent=2), encoding="utf-8")
    (hf_dir / "hyperframes.json").write_text(json.dumps({"paths": {"blocks": "compositions", "assets": "assets"}, "authoringSkill": "hyperframes"}, indent=2), encoding="utf-8")

    (hf_dir / "index.html").write_text(f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: {pal['bg']}; }}
      #root {{ position: relative; width: 1080px; height: 1920px; overflow: hidden; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
      <div id="s1" class="clip" data-composition-id="s1" data-composition-src="compositions/s1.html" data-start="{cuts[0]}" data-duration="{s1_d}" data-track-index="0" data-track-kind="graphics" data-width="1080" data-height="1920"></div>
      <div id="s2" class="clip" data-composition-id="s2" data-composition-src="compositions/s2.html" data-start="{cuts[1]}" data-duration="{s2_d}" data-track-index="0" data-track-kind="graphics" data-width="1080" data-height="1920"></div>
      <div id="s3" class="clip" data-composition-id="s3" data-composition-src="compositions/s3.html" data-start="{cuts[2]}" data-duration="{s3_d}" data-track-index="0" data-track-kind="graphics" data-width="1080" data-height="1920"></div>
      <div id="s4" class="clip" data-composition-id="s4" data-composition-src="compositions/s4.html" data-start="{cuts[3]}" data-duration="{s4_d}" data-track-index="0" data-track-kind="graphics" data-width="1080" data-height="1920"></div>
      <div id="s5" class="clip" data-composition-id="s5" data-composition-src="compositions/s5.html" data-start="{cuts[4]}" data-duration="{s5_d}" data-track-index="0" data-track-kind="graphics" data-width="1080" data-height="1920"></div>
      <div id="s6" class="clip" data-composition-id="s6" data-composition-src="compositions/s6.html" data-start="{cuts[5]}" data-duration="{s6_d}" data-track-index="0" data-track-kind="graphics" data-width="1080" data-height="1920"></div>
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
""", encoding="utf-8")

    svg_cut = _safe_svg(plan.get("svg_cutaway", ""), pal["accent2"], "cut")
    svg_fix = _safe_svg(plan.get("svg_fix", ""), pal["good"], "fix")
    s1_inner_svg = "" if has_real_hook else f'<div style="width:100%;height:100%;display:flex;align-items:center;justify-content:center;padding:34px;background:rgba(12,22,42,0.82);border-radius:30px;">{svg_cut}</div>'
    motion_css = """
    .particles { position:absolute; inset:0; pointer-events:none; overflow:hidden; }
    .pt { position:absolute; border-radius:999px; opacity:0.45; }
    .sheen { position:absolute; top:-20%; left:-45%; width:38%; height:140%; background:linear-gradient(90deg, transparent, rgba(255,255,255,0.16), transparent); pointer-events:none; }
    .anim-svg path, .anim-svg line, .anim-svg polyline { animation: dashFlow 1.6s linear infinite; }
    @keyframes dashFlow { to { stroke-dashoffset: -60; } }
    """
    motion_particles = f"""<div class="particles">
      <div id="pt1" class="pt" style="left:14%;top:82%;width:12px;height:12px;background:{pal['accent']};"></div>
      <div id="pt2" class="pt" style="left:82%;top:76%;width:10px;height:10px;background:{pal['accent2']};"></div>
      <div id="pt3" class="pt" style="left:32%;top:88%;width:8px;height:8px;background:{pal['good']};"></div>
      <div id="pt4" class="pt" style="left:68%;top:84%;width:14px;height:14px;background:{pal['accent']};"></div>
    </div>"""
    particle_js = """
      .fromTo('#pt1', { y:0, opacity:0.2 }, { y:-900, opacity:0.7, duration:6.5, repeat:2, ease:'none' }, 0)
      .fromTo('#pt2', { y:0, opacity:0.3 }, { y:-820, opacity:0.6, duration:5.2, repeat:2, ease:'none' }, 0.4)
      .fromTo('#pt3', { y:0, opacity:0.2 }, { y:-960, opacity:0.65, duration:7.0, repeat:2, ease:'none' }, 0.2)
      .fromTo('#pt4', { y:0, opacity:0.25 }, { y:-780, opacity:0.55, duration:5.8, repeat:2, ease:'none' }, 0.7)"""

    # s1: Bright crisp Frame-0 macro hook + continuous sheen & particle motion
    (comp_dir / "s1.html").write_text(f"""<template>
  <style>
    #root {{ position:absolute; inset:0; font-family:'DejaVu Sans',Arial,sans-serif; color:#f8fafc; overflow:hidden; background:{pal['bg']}; }}
    .bg {{ position:absolute; inset:0; width:1080px; height:1920px; object-fit:cover; filter:brightness(0.92) contrast(1.10) saturate(1.12); }}
    .vig {{ position:absolute; inset:0; background:linear-gradient(180deg, rgba(7,11,20,0.84) 0%, rgba(7,11,20,0.08) 32%, rgba(7,11,20,0.08) 70%, rgba(7,11,20,0.88) 100%); }}
    .prog {{ position:absolute; top:0; left:0; height:10px; background:{pal['accent']}; }}
    .top {{ position:absolute; top:165px; left:68px; right:68px; text-align:center; display:flex; flex-direction:column; align-items:center; }}
    .pill {{ padding:12px 28px; border-radius:999px; background:rgba(15,23,42,0.82); border:2px solid {pal['accent']}; color:{pal['accent']}; font-size:26px; font-weight:900; letter-spacing:3px; }}
    .h1 {{ margin-top:22px; font-size:74px; font-weight:900; line-height:1.05; text-shadow:0 10px 30px rgba(0,0,0,0.85); }}
    .frame {{ position:absolute; left:72px; right:72px; top:480px; height:720px; border-radius:32px; border:3px solid {pal['accent']}; box-shadow:0 28px 70px rgba(0,0,0,0.55); overflow:hidden; }}
    .tag {{ position:absolute; left:50%; transform:translateX(-50%); top:1260px; padding:16px 34px; border-radius:16px; background:{pal['accent']}; color:#070b14; font-size:30px; font-weight:900; letter-spacing:1.5px; white-space:nowrap; box-shadow:0 14px 36px rgba(0,0,0,0.55); }}
    {motion_css}
  </style>
  <div id="root" data-composition-id="s1" data-width="1080" data-height="1920">
    <img id="s1-bg" class="bg" src="../assets/hook.jpg" alt="hook" />
    <div class="vig"></div>
    {motion_particles}
    <div id="s1-prog" class="prog"></div>
    <div id="s1-fr" class="frame anim-svg">{s1_inner_svg}<div id="s1-sh" class="sheen"></div></div>
    <div class="top">
      <div id="s1-pill" class="pill">{_esc(sc.get('hook_pill', 'HIDDEN ENGINEERING'))}</div>
      <h1 id="s1-h1" class="h1">{_esc(sc.get('hook_title', plan['title']))}</h1>
    </div>
    <div id="s1-tag" class="tag">{_esc(sc.get('hook_tag', 'LOOK CLOSELY'))}</div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo('#s1-bg', {{ scale:1.0, y:0 }}, {{ scale:1.22, y:-34, duration:{s1_d}, ease:'none' }}, 0)
      .fromTo('#s1-prog', {{ width:0 }}, {{ width:180, duration:{s1_d}, ease:'none' }}, 0)
      .fromTo('#s1-pill', {{ y:-22, opacity:0 }}, {{ y:0, opacity:1, duration:0.35 }}, 0)
      .fromTo('#s1-h1', {{ y:26, opacity:0 }}, {{ y:0, opacity:1, duration:0.42 }}, 0.08)
      .fromTo('#s1-fr', {{ scale:0.93, opacity:0 }}, {{ scale:1, opacity:1, duration:0.48, ease:'back.out(1.4)' }}, 0.12)
      .fromTo('#s1-sh', {{ x:-160, rotation:16 }}, {{ x:1220, rotation:16, duration:1.4, repeat:2, repeatDelay:1.0, ease:'power2.inOut' }}, 0.4)
      .fromTo('#s1-tag', {{ scale:0.65, opacity:0 }}, {{ scale:1, opacity:1, duration:0.42, ease:'back.out(1.7)' }}, 0.8)
      .to('#s1-tag', {{ scale:1.07, duration:0.75, repeat:5, yoyo:true, ease:'sine.inOut' }}, 1.4){particle_js};
    window.__timelines = window.__timelines || {{}}; window.__timelines['s1'] = tl;
  </script>
</template>""", encoding="utf-8")

    # s2: Crisp Myth vs Reality split glass cards
    (comp_dir / "s2.html").write_text(f"""<template>
  <style>
    #root {{ position:absolute; inset:0; font-family:'DejaVu Sans',Arial,sans-serif; color:#f8fafc; overflow:hidden; background:{pal['bg']}; }}
    .bg {{ position:absolute; inset:0; width:1080px; height:1920px; object-fit:cover; filter:brightness(0.42) blur(4px); }}
    .grid {{ position:absolute; inset:0; background-image:linear-gradient(rgba(148,163,184,0.07) 1px,transparent 1px),linear-gradient(90deg,rgba(148,163,184,0.07) 1px,transparent 1px); background-size:64px 64px; }}
    .prog {{ position:absolute; top:0; left:0; height:10px; background:{pal['danger']}; }}
    .top {{ position:absolute; top:180px; left:68px; right:68px; text-align:center; display:flex; flex-direction:column; align-items:center; }}
    .alert {{ padding:12px 30px; border-radius:14px; background:{pal['danger']}; color:#fff; font-size:28px; font-weight:900; letter-spacing:2px; }}
    .h1 {{ margin-top:24px; font-size:70px; font-weight:900; line-height:1.05; }}
    .cards {{ position:absolute; top:560px; left:72px; right:72px; display:flex; flex-direction:column; gap:36px; }}
    .card {{ padding:42px 38px; border-radius:28px; box-shadow:0 24px 60px rgba(0,0,0,0.58); }}
    .bad {{ background:rgba(127,29,29,0.88); border:3px solid {pal['danger']}; }}
    .good {{ background:rgba(6,78,59,0.90); border:3px solid {pal['good']}; }}
    .ctag {{ font-size:26px; font-weight:900; letter-spacing:2px; }}
    .ctxt {{ margin-top:12px; font-size:44px; font-weight:900; line-height:1.15; }}
  </style>
  <div id="root" data-composition-id="s2" data-width="1080" data-height="1920">
    <img class="bg" src="../assets/hook.jpg" alt="bg" />
    <div class="grid"></div>
    <div id="s2-prog" class="prog"></div>
    <div class="top">
      <div id="s2-al" class="alert">{_esc(sc.get('myth_pill', 'COMMON MYTH'))}</div>
      <h1 id="s2-h1" class="h1">{_esc(sc.get('myth_title', 'Not a Defect.'))}</h1>
    </div>
    <div class="cards">
      <div id="s2-bad" class="card bad">
        <div class="ctag" style="color:#fca5a5;">&#10007; WHAT PEOPLE ASSUME</div>
        <div class="ctxt">{_esc(sc.get('myth_bad', sc.get('myth_warn', 'Looks like a flaw')))}</div>
      </div>
      <div id="s2-good" class="card good">
        <div class="ctag" style="color:#6ee7b7;">&#10003; WHAT ACTUALLY HAPPENS</div>
        <div class="ctxt">{_esc(sc.get('myth_good', 'Prevents sudden failure'))}</div>
      </div>
    </div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo('#s2-prog', {{ width:180 }}, {{ width:360, duration:{s2_d}, ease:'none' }}, 0)
      .fromTo('#s2-al', {{ scale:0.7, opacity:0 }}, {{ scale:1, opacity:1, duration:0.35, ease:'back.out(1.6)' }}, 0)
      .fromTo('#s2-h1', {{ y:26, opacity:0 }}, {{ y:0, opacity:1, duration:0.42 }}, 0.08)
      .fromTo('#s2-bad', {{ x:-60, opacity:0 }}, {{ x:0, opacity:1, duration:0.48, ease:'back.out(1.4)' }}, 0.35)
      .fromTo('#s2-good', {{ x:60, opacity:0 }}, {{ x:0, opacity:1, duration:0.50, ease:'back.out(1.5)' }}, 1.4);
    window.__timelines = window.__timelines || {{}}; window.__timelines['s2'] = tl;
  </script>
</template>""", encoding="utf-8")

    # s3: Bespoke X-Ray SVG engineering cutaway card
    (comp_dir / "s3.html").write_text(f"""<template>
  <style>
    #root {{ position:absolute; inset:0; font-family:'DejaVu Sans',Arial,sans-serif; color:#f8fafc; overflow:hidden; background:{pal['bg']}; }}
    .bg {{ position:absolute; inset:0; background:radial-gradient(circle at 50% 42%, rgba(56,189,248,0.22) 0%, {pal['bg']} 68%); }}
    .grid {{ position:absolute; inset:0; background-image:linear-gradient(rgba(56,189,248,0.09) 1px,transparent 1px),linear-gradient(90deg,rgba(56,189,248,0.09) 1px,transparent 1px); background-size:56px 56px; }}
    .prog {{ position:absolute; top:0; left:0; height:10px; background:{pal['accent2']}; }}
    .top {{ position:absolute; top:160px; left:68px; right:68px; text-align:center; display:flex; flex-direction:column; align-items:center; }}
    .pill {{ padding:12px 28px; border-radius:999px; background:rgba(15,23,42,0.85); border:2px solid {pal['accent2']}; color:{pal['accent2']}; font-size:26px; font-weight:900; letter-spacing:3px; }}
    .h1 {{ margin-top:20px; font-size:68px; font-weight:900; line-height:1.05; }}
    .stage {{ position:absolute; top:470px; left:66px; right:66px; padding:34px; border-radius:36px; background:rgba(12,22,42,0.94); border:3px solid {pal['accent2']}; box-shadow:0 32px 80px rgba(0,0,0,0.65); display:flex; flex-direction:column; align-items:center; justify-content:center; min-height:660px; }}
    .tag {{ margin-top:24px; padding:12px 28px; border-radius:14px; background:{pal['accent2']}; color:#070b14; font-size:28px; font-weight:900; letter-spacing:1.5px; }}
    {motion_css}
  </style>
  <div id="root" data-composition-id="s3" data-width="1080" data-height="1920">
    <div class="bg"></div>
    <div class="grid"></div>
    <div id="s3-prog" class="prog"></div>
    <div class="top">
      <div id="s3-p" class="pill">{_esc(sc.get('xray_pill', 'X-RAY CUTAWAY'))}</div>
      <h1 id="s3-h1" class="h1">{_esc(sc.get('xray_title', 'What Happens Inside'))}</h1>
    </div>
    <div id="s3-st" class="stage anim-svg" style="overflow:hidden;">
      {svg_cut}
      <div id="s3-sh" class="sheen"></div>
      <div id="s3-tag" class="tag">{_esc(sc.get('xray_tag', 'HIDDEN PHYSICS'))}</div>
    </div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo('#s3-prog', {{ width:360 }}, {{ width:540, duration:{s3_d}, ease:'none' }}, 0)
      .fromTo('#s3-p', {{ y:-20, opacity:0 }}, {{ y:0, opacity:1, duration:0.35 }}, 0)
      .fromTo('#s3-h1', {{ y:26, opacity:0 }}, {{ y:0, opacity:1, duration:0.42 }}, 0.08)
      .fromTo('#s3-st', {{ scale:0.9, y:36, opacity:0 }}, {{ scale:1, y:0, opacity:1, duration:0.55, ease:'back.out(1.4)' }}, 0.18)
      .fromTo('#s3-st svg', {{ scale:0.96 }}, {{ scale:1.06, duration:{s3_d}, ease:'sine.inOut' }}, 0.4)
      .fromTo('#s3-sh', {{ x:-200, rotation:16 }}, {{ x:1220, rotation:16, duration:1.5, repeat:3, repeatDelay:1.1, ease:'power2.inOut' }}, 0.7)
      .fromTo('#s3-tag', {{ scale:0.65, opacity:0 }}, {{ scale:1, opacity:1, duration:0.42, ease:'back.out(1.7)' }}, 1.2)
      .to('#s3-tag', {{ scale:1.08, duration:0.7, repeat:6, yoyo:true, ease:'sine.inOut' }}, 1.8);
    window.__timelines = window.__timelines || {{}}; window.__timelines['s3'] = tl;
  </script>
</template>""", encoding="utf-8")

    # s4: Stress / Failure point animated gauge + zoomed cutaway
    (comp_dir / "s4.html").write_text(f"""<template>
  <style>
    #root {{ position:absolute; inset:0; font-family:'DejaVu Sans',Arial,sans-serif; color:#f8fafc; overflow:hidden; background:{pal['bg']}; }}
    .bg {{ position:absolute; inset:0; background:radial-gradient(circle at 50% 48%, rgba(239,68,68,0.24) 0%, {pal['bg']} 70%); }}
    .prog {{ position:absolute; top:0; left:0; height:10px; background:{pal['danger']}; }}
    .top {{ position:absolute; top:160px; left:68px; right:68px; display:flex; justify-content:space-between; align-items:center; gap:18px; }}
    .b1 {{ padding:14px 24px; border-radius:14px; background:{pal['accent']}; color:#070b14; font-size:28px; font-weight:900; }}
    .b2 {{ padding:14px 24px; border-radius:14px; background:rgba(15,23,42,0.92); border:2.5px solid {pal['danger']}; color:{pal['danger']}; font-size:28px; font-weight:900; }}
    .meter-wrap {{ position:absolute; top:280px; left:68px; right:68px; padding:26px 30px; border-radius:22px; background:rgba(15,23,42,0.92); border:2px solid rgba(248,113,113,0.45); }}
    .meter-lbl {{ font-size:24px; font-weight:800; color:#fca5a5; letter-spacing:2px; margin-bottom:14px; }}
    .track {{ width:100%; height:34px; border-radius:999px; background:#1e293b; overflow:hidden; }}
    .fill {{ height:100%; width:12%; border-radius:999px; background:linear-gradient(90deg, {pal['accent']}, {pal['danger']}); }}
    .stage {{ position:absolute; top:480px; left:66px; right:66px; padding:28px; border-radius:36px; background:rgba(18,12,24,0.94); border:3px solid {pal['danger']}; box-shadow:0 30px 75px rgba(0,0,0,0.68); display:flex; align-items:center; justify-content:center; min-height:580px; overflow:hidden; }}
    .stamp {{ position:absolute; top:1120px; left:50%; transform:translateX(-50%); padding:18px 42px; border-radius:16px; background:{pal['danger']}; color:#fff; font-size:44px; font-weight:900; letter-spacing:2px; white-space:nowrap; box-shadow:0 18px 48px rgba(239,68,68,0.45); }}
  </style>
  <div id="root" data-composition-id="s4" data-width="1080" data-height="1920">
    <div class="bg"></div>
    <div id="s4-prog" class="prog"></div>
    <div class="top">
      <div id="s4-b1" class="b1">{_esc(sc.get('stress_left', '1. BUILDUP'))}</div>
      <div id="s4-b2" class="b2">{_esc(sc.get('stress_right', 'CRITICAL LIMIT'))}</div>
    </div>
    <div class="meter-wrap">
      <div class="meter-lbl">STRESS / WEAR LOAD</div>
      <div class="track"><div id="s4-fill" class="fill"></div></div>
    </div>
    <div id="s4-box" class="stage">{svg_cut}</div>
    <div id="s4-st" class="stamp">{_esc(sc.get('stress_stamp', 'FAILURE POINT'))}</div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo('#s4-prog', {{ width:540 }}, {{ width:720, duration:{s4_d}, ease:'none' }}, 0)
      .fromTo('#s4-b1', {{ y:-20, opacity:0 }}, {{ y:0, opacity:1, duration:0.35 }}, 0)
      .fromTo('#s4-b2', {{ scale:0.75, opacity:0 }}, {{ scale:1, opacity:1, duration:0.42, ease:'back.out(1.6)' }}, 0.6)
      .to('#s4-fill', {{ width:'95%', duration:2.0, ease:'power2.inOut' }}, 0.3)
      .fromTo('#s4-box', {{ scale:0.95, opacity:0.8 }}, {{ scale:1.03, opacity:1, duration:{s4_d}, ease:'power1.inOut' }}, 0)
      .fromTo('#s4-st', {{ scale:0.45, opacity:0, rotation:-5 }}, {{ scale:1, opacity:1, rotation:-2, duration:0.42, ease:'back.out(1.8)' }}, 1.8)
      .to('#s4-box', {{ x:12, duration:0.06, repeat:6, yoyo:true }}, 2.1);
    window.__timelines = window.__timelines || {{}}; window.__timelines['s4'] = tl;
  </script>
</template>""", encoding="utf-8")

    # s5: Engineered Fix bespoke SVG card
    (comp_dir / "s5.html").write_text(f"""<template>
  <style>
    #root {{ position:absolute; inset:0; font-family:'DejaVu Sans',Arial,sans-serif; color:#f8fafc; overflow:hidden; background:{pal['bg']}; }}
    .bg {{ position:absolute; inset:0; background:radial-gradient(circle at 50% 42%, rgba(16,185,129,0.24) 0%, {pal['bg']} 70%); }}
    .grid {{ position:absolute; inset:0; background-image:linear-gradient(rgba(16,185,129,0.08) 1px,transparent 1px),linear-gradient(90deg,rgba(16,185,129,0.08) 1px,transparent 1px); background-size:56px 56px; }}
    .prog {{ position:absolute; top:0; left:0; height:10px; background:{pal['good']}; }}
    .top {{ position:absolute; top:160px; left:68px; right:68px; text-align:center; display:flex; flex-direction:column; align-items:center; }}
    .pill {{ padding:12px 28px; border-radius:999px; background:rgba(15,23,42,0.85); border:2px solid {pal['good']}; color:{pal['good']}; font-size:26px; font-weight:900; letter-spacing:3px; }}
    .h1 {{ margin-top:20px; font-size:70px; font-weight:900; line-height:1.05; }}
    .stage {{ position:absolute; top:470px; left:66px; right:66px; padding:34px; border-radius:36px; background:rgba(8,26,22,0.94); border:3px solid {pal['good']}; box-shadow:0 32px 80px rgba(0,0,0,0.65); display:flex; flex-direction:column; align-items:center; justify-content:center; min-height:660px; }}
    .note {{ margin-top:24px; font-size:32px; font-weight:800; color:#a7f3d0; text-align:center; }}
    {motion_css}
  </style>
  <div id="root" data-composition-id="s5" data-width="1080" data-height="1920">
    <div class="bg"></div>
    <div class="grid"></div>
    <div id="s5-prog" class="prog"></div>
    <div class="top">
      <div id="s5-p" class="pill">{_esc(sc.get('fix_pill', 'ENGINEERED FIX'))}</div>
      <h1 id="s5-h1" class="h1">{_esc(sc.get('fix_title', 'The Smart Solution'))}</h1>
    </div>
    <div id="s5-st" class="stage anim-svg" style="overflow:hidden;">
      {svg_fix}
      <div id="s5-sh" class="sheen"></div>
      <div id="s5-n" class="note">&#10003; {_esc(sc.get('fix_note', 'Engineered to prevent failure'))}</div>
    </div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo('#s5-prog', {{ width:720 }}, {{ width:900, duration:{s5_d}, ease:'none' }}, 0)
      .fromTo('#s5-p', {{ y:-20, opacity:0 }}, {{ y:0, opacity:1, duration:0.35 }}, 0)
      .fromTo('#s5-h1', {{ y:26, opacity:0 }}, {{ y:0, opacity:1, duration:0.42 }}, 0.08)
      .fromTo('#s5-st', {{ scale:0.9, y:36, opacity:0 }}, {{ scale:1, y:0, opacity:1, duration:0.55, ease:'back.out(1.4)' }}, 0.16)
      .fromTo('#s5-st svg', {{ scale:0.96 }}, {{ scale:1.06, duration:{s5_d}, ease:'sine.inOut' }}, 0.4)
      .fromTo('#s5-sh', {{ x:-200, rotation:16 }}, {{ x:1220, rotation:16, duration:1.4, repeat:2, repeatDelay:1.0, ease:'power2.inOut' }}, 0.5)
      .fromTo('#s5-n', {{ y:20, opacity:0 }}, {{ y:0, opacity:1, duration:0.4 }}, 1.0);
    window.__timelines = window.__timelines || {{}}; window.__timelines['s5'] = tl;
  </script>
</template>""", encoding="utf-8")

    # s6: Crisp payoff over bright payoff visual + comparison chips
    (comp_dir / "s6.html").write_text(f"""<template>
  <style>
    #root {{ position:absolute; inset:0; font-family:'DejaVu Sans',Arial,sans-serif; color:#f8fafc; overflow:hidden; background:{pal['bg']}; }}
    .bg {{ position:absolute; inset:0; width:1080px; height:1920px; object-fit:cover; filter:brightness(0.76) contrast(1.08); }}
    .vig {{ position:absolute; inset:0; background:linear-gradient(180deg, rgba(7,11,20,0.88) 0%, rgba(7,11,20,0.18) 46%, rgba(7,11,20,0.92) 100%); }}
    .prog {{ position:absolute; top:0; left:0; height:10px; background:{pal['accent']}; }}
    .top {{ position:absolute; top:180px; left:68px; right:68px; text-align:center; display:flex; flex-direction:column; align-items:center; }}
    .pill {{ padding:12px 28px; border-radius:999px; background:rgba(15,23,42,0.84); border:2px solid {pal['accent']}; color:{pal['accent']}; font-size:26px; font-weight:900; letter-spacing:3px; }}
    .h1 {{ margin-top:22px; font-size:74px; font-weight:900; line-height:1.05; text-shadow:0 10px 30px rgba(0,0,0,0.85); }}
    .chips {{ position:absolute; top:1120px; left:64px; right:64px; display:flex; gap:20px; }}
    .chip {{ flex:1; text-align:center; padding:34px 20px; border-radius:24px; font-size:30px; font-weight:900; letter-spacing:1px; box-shadow:0 18px 46px rgba(0,0,0,0.62); }}
    .c1 {{ background:{pal['danger']}; color:#fff; }}
    .c2 {{ background:{pal['good']}; color:#070b14; }}
  </style>
  <div id="root" data-composition-id="s6" data-width="1080" data-height="1920">
    <img id="s6-bg" class="bg" src="../assets/payoff.jpg" alt="payoff" />
    <div class="vig"></div>
    <div id="s6-prog" class="prog"></div>
    <div class="top">
      <div id="s6-p" class="pill">{_esc(sc.get('payoff_pill', 'GENIUS DESIGN'))}</div>
      <h1 id="s6-h1" class="h1">{_esc(sc.get('payoff_title', 'Engineered To Last'))}</h1>
    </div>
    <div class="chips">
      <div id="s6-c1" class="chip c1">&#10007;<br/>{_esc(sc.get('chip_left', 'WITHOUT IT: FAILS'))}</div>
      <div id="s6-c2" class="chip c2">&#10003;<br/>{_esc(sc.get('chip_right', 'WITH IT: WORKS'))}</div>
    </div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo('#s6-prog', {{ width:900 }}, {{ width:1080, duration:{s6_d}, ease:'none' }}, 0)
      .fromTo('#s6-bg', {{ scale:1.10 }}, {{ scale:1.22, duration:{s6_d}, ease:'power1.inOut' }}, 0)
      .fromTo('#s6-p', {{ y:-20, opacity:0 }}, {{ y:0, opacity:1, duration:0.35 }}, 0)
      .fromTo('#s6-h1', {{ y:26, opacity:0 }}, {{ y:0, opacity:1, duration:0.42 }}, 0.08)
      .fromTo('#s6-c1', {{ x:-40, opacity:0 }}, {{ x:0, opacity:1, duration:0.45, ease:'back.out(1.6)' }}, 0.6)
      .fromTo('#s6-c2', {{ x:40, opacity:0 }}, {{ x:0, opacity:1, duration:0.45, ease:'back.out(1.6)' }}, 1.1);
    window.__timelines = window.__timelines || {{}}; window.__timelines['s6'] = tl;
  </script>
</template>""", encoding="utf-8")

    return cuts


def mix_with_ffmpeg(raw_mp4: Path, mp3: Path, bgm: Path, sfx_dir: Path, ass_path: Path, cuts: list[float], out_mp4: Path, burn_ass: bool = True):
    def ms(sec: float) -> int:
        return max(0, int(round(sec * 1000)))

    pop_ms = ms(cuts[0] + 0.9)
    wh = [ms(c) for c in cuts[1:]]
    bm_ms = ms(cuts[1] + 1.2)
    cr_ms = ms(cuts[3] + 2.0)
    dg_ms = ms(cuts[5] + 1.4)

    vfilter = f"ass={ass_path.name},unsharp=3:3:0.35:3:3:0.0" if burn_ass else "unsharp=3:3:0.35:3:3:0.0"
    fc = (
        f"[2:a]volume=0.22[bgm];"
        f"[3:a]adelay={pop_ms}|{pop_ms},volume=0.52[p1];"
        f"[4:a]asplit=5[w1][w2][w3][w4][w5];"
        f"[w1]adelay={wh[0]}|{wh[0]},volume=0.38[wh1];"
        f"[w2]adelay={wh[1]}|{wh[1]},volume=0.38[wh2];"
        f"[w3]adelay={wh[2]}|{wh[2]},volume=0.38[wh3];"
        f"[w4]adelay={wh[3]}|{wh[3]},volume=0.38[wh4];"
        f"[w5]adelay={wh[4]}|{wh[4]},volume=0.38[wh5];"
        f"[5:a]adelay={bm_ms}|{bm_ms},volume=0.58[bm];"
        f"[6:a]adelay={cr_ms}|{cr_ms},volume=0.60[cr];"
        f"[7:a]adelay={dg_ms}|{dg_ms},volume=0.55[dg];"
        f"[1:a]volume=1.0[vo];"
        f"[vo][bgm][p1][wh1][wh2][wh3][wh4][wh5][bm][cr][dg]amix=inputs=11:duration=first:normalize=0,"
        f"loudnorm=I=-14:TP=-1.5:LRA=11[aout];"
        f"[0:v]{vfilter}[vout]"
    )
    cmd = [
        "ffmpeg", "-y",
        "-i", str(raw_mp4),
        "-i", str(mp3),
        "-i", str(bgm),
        "-i", str(sfx_dir / "pop.wav"),
        "-i", str(sfx_dir / "whoosh.wav"),
        "-i", str(sfx_dir / "boom.wav"),
        "-i", str(sfx_dir / "crack.wav"),
        "-i", str(sfx_dir / "ding.wav"),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-tune", "animation",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "256k", "-shortest",
        str(out_mp4),
    ]
    subprocess.run(cmd, cwd=str(ass_path.parent), check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", default=os.environ.get("SHORT_TOPIC", "").strip())
    ap.add_argument("--dry-run", action="store_true", default=os.environ.get("DRY_RUN", "").lower() == "true")
    ap.add_argument("--privacy", default=os.environ.get("YT_PRIVACY", "public").strip() or "public")
    ap.add_argument("--publish-at-utc", default=os.environ.get("YT_PUBLISH_AT_UTC", "").strip())
    ap.add_argument("--no-ig", action="store_true", default=os.environ.get("UPLOAD_TO_IG", "true").lower() == "false")
    ap.add_argument("--skip-render", action="store_true", help="Validate plan + audio only")
    args = ap.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY", "").lstrip("\ufeff").strip()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY")

    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)
    hf_dir = WORK_DIR / "hf-project"
    assets_dir = hf_dir / "assets"
    sfx_dir = WORK_DIR / "sfx"
    assets_dir.mkdir(parents=True, exist_ok=True)
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Plan & script
    plan, slot_idx = build_plan(args.topic, api_key)
    pal = PALETTES[slot_idx % len(PALETTES)]
    voice = EDGE_VOICES[slot_idx % len(EDGE_VOICES)]
    print(f"Using voice={voice} palette={pal['accent']}/{pal['accent2']}", flush=True)

    # 2. Generate 3 bespoke 9:16 images (if cutaway/payoff hit 402 after hook succeeds, craft color-graded detail crops of hook.jpg)
    ok_hook = generate_image(plan["img_hook"], api_key, assets_dir / "hook.jpg", pal["bg"], pal["accent"], slot_idx)
    ok_cut = generate_image(plan["img_cutaway"], api_key, assets_dir / "cutaway.jpg", pal["bg"], pal["accent2"], slot_idx + 1)
    if not ok_cut and ok_hook:
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-i", str(assets_dir / "hook.jpg"),
            "-vf", "crop=iw*0.82:ih*0.82:iw*0.09:ih*0.10,scale=1080:1920,eq=brightness=-0.06:contrast=1.18:saturation=1.25,colorbalance=bs=0.14:bm=0.08",
            "-q:v", "2", str(assets_dir / "cutaway.jpg"),
        ], check=True)
        print("Created high-contrast cyan detail crop for cutaway.jpg from hook.jpg", flush=True)
    ok_pay = generate_image(plan["img_payoff"], api_key, assets_dir / "payoff.jpg", pal["bg"], pal["good"], slot_idx + 2)
    if not ok_pay and ok_hook:
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-i", str(assets_dir / "hook.jpg"),
            "-vf", "crop=iw*0.86:ih*0.86:iw*0.07:ih*0.04,scale=1080:1920,eq=brightness=0.02:contrast=1.12:saturation=1.20,colorbalance=gs=0.10:rm=-0.04",
            "-q:v", "2", str(assets_dir / "payoff.jpg"),
        ], check=True)
        print("Created emerald-graded hero crop for payoff.jpg from hook.jpg", flush=True)

    # 3. Edge TTS narration (with retry + Kokoro fallback) + Whisper word timestamps
    mp3_path = WORK_DIR / "narration.mp3"
    voice_ok = asyncio.run(synth_edge_tts_with_retry(plan["script"], voice, mp3_path))
    if not voice_ok:
        fb_wav = WORK_DIR / "narration.wav"
        synth_kokoro_fallback(plan["script"], fb_wav)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(fb_wav), "-b:a", "128k", str(mp3_path)], check=True)
    from faster_whisper import WhisperModel
    wmodel = WhisperModel(os.environ.get("WHISPER_MODEL", "base.en"), device="cpu", compute_type="int8")
    segments, info = wmodel.transcribe(str(mp3_path), word_timestamps=True)
    words = []
    for seg in segments:
        for w in seg.words or []:
            tok = (w.word or "").strip()
            if tok:
                words.append({"w": tok, "s": round(float(w.start), 3), "e": round(float(w.end), 3)})
    dur = float(info.duration)
    print(f"Audio OK: {dur:.2f}s, {len(words)} words", flush=True)

    ass_path = WORK_DIR / "captions.ass"
    ass_path.write_text(build_ass(words, pal["accent"]), encoding="utf-8")
    bgm_path = WORK_DIR / "music.wav"
    make_sfx_and_bgm(sfx_dir, bgm_path, dur, slot_idx)

    # 4. Build Hyperframes composition
    cuts = build_hyperframes_project(hf_dir, plan, pal, dur + 0.45, words, has_real_hook=ok_hook)
    if args.skip_render:
        print("Skip-render validation complete.", flush=True)
        return

    # 5. Render Hyperframes MP4
    npx = "npx.cmd" if os.name == "nt" else "npx"
    raw_mp4 = WORK_DIR / "hf_raw.mp4"
    subprocess.run([npx, "--yes", "hyperframes@0.10.46", "render", "--output", str(raw_mp4)], cwd=str(hf_dir), check=True)

    # 5b. Optional Remotion polish layer (spring-pop gold captions + progress bar + beat zooms + watermark)
    video_for_mix = raw_mp4
    burn_ass = True
    if os.environ.get("ENABLE_REMOTION_POLISH", "false").lower() == "true" and (ROOT / "src" / "hf_hybrid_index.tsx").exists():
        try:
            stage_dir = ROOT / "public" / "hf_hybrid"
            stage_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(raw_mp4, stage_dir / "hf_raw.mp4")
            (stage_dir / "words.json").write_text(json.dumps(words, indent=2), encoding="utf-8")
            rem_out = WORK_DIR / "remotion_polished.mp4"
            dur_frames = max(30, int(round((dur + 0.45) * 30)))
            props = json.dumps({"durationInFrames": dur_frames, "beats": [round(float(c), 2) for c in cuts[1:]]})
            subprocess.run([
                npx, "remotion", "render", "src/hf_hybrid_index.tsx", "HfHybrid",
                str(rem_out), "--codec=h264", "--concurrency=2",
                "--image-format=png", "--crf=14", f"--props={props}",
            ], cwd=str(ROOT), check=True)
            if rem_out.exists() and rem_out.stat().st_size > 100_000:
                video_for_mix = rem_out
                burn_ass = False
                print(f"Remotion polish applied: {rem_out} ({rem_out.stat().st_size:,} bytes)", flush=True)
        except Exception as exc:
            print(f"Warning: Remotion polish skipped ({exc}); falling back to ASS captions.", flush=True)

    # 6. Mix voice + ducked BGM + SFX + sharp HD FFmpeg master (-14 LUFS, crf 15, tune animation)
    final_mp4 = ARTIFACTS_DIR / f"{plan['slug']}.mp4"
    mix_with_ffmpeg(video_for_mix, mp3_path, bgm_path, sfx_dir, ass_path, cuts, final_mp4, burn_ass=burn_ass)
    print(f"FINAL SHORT READY: {final_mp4} ({final_mp4.stat().st_size:,} bytes)", flush=True)

    if args.dry_run:
        print(f"Dry run complete: {final_mp4}", flush=True)
        return

    # 7. Upload to YouTube via upload_to_youtube.py
    pkg_dir = WORK_DIR / "upload_pkg"
    (pkg_dir / "renders").mkdir(parents=True, exist_ok=True)
    shutil.copy2(final_mp4, pkg_dir / "renders" / final_mp4.name)
    (pkg_dir / "script.json").write_text(json.dumps({
        "yt_title": plan["yt_title"],
        "yt_description": plan["yt_description"],
        "yt_tags": plan.get("yt_tags", ["Shorts", "Engineering", "Physics"]),
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    env = os.environ.copy()
    env["YT_PUBLISH_AT_UTC"] = args.publish_at_utc
    subprocess.run([sys.executable, str(ROOT / "upload_to_youtube.py"), str(pkg_dir), "--privacy", args.privacy, "--category", "27"], env=env, check=True)

    # Optional IG Reels cross-post
    ig_meta = {}
    if not args.no_ig and (ROOT / "scripts" / "upload_to_ig.py").exists():
        try:
            sys.path.insert(0, str(ROOT / "scripts"))
            from upload_to_ig import upload_reel
            ig_meta = upload_reel(final_mp4, plan["yt_title"], plan["yt_description"]) or {}
        except Exception as exc:
            print(f"Warning: Instagram Reels upload skipped ({exc})", flush=True)

    # 8. Update history.json
    history = json.loads(HISTORY_FILE.read_text(encoding="utf-8")) if HISTORY_FILE.exists() else {"topics": [], "uploads": []}
    if plan["title"] not in history["topics"]:
        history["topics"].append(plan["title"])
    entry = {
        "date_ist": datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST"),
        "slug": plan["slug"],
        "title": plan["yt_title"],
        "privacy": args.privacy,
        "engine": "hyperframes",
    }
    if ig_meta.get("permalink"):
        entry["ig_url"] = ig_meta["permalink"]
    history["uploads"].append(entry)
    HISTORY_FILE.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
