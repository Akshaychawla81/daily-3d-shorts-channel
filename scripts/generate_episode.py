"""Generate an original 60-65s 3D engineering/science paradox episode.json using GEMINI_API_KEY,
following the RicksClips3000 5-beat storytelling structure + Sunlit Ochre & Cobalt chibi-engineer cast."""
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HISTORY_FILE = ROOT / "history.json"
DEFAULT_MODELS = [
    m.strip()
    for m in os.environ.get(
        "GEMINI_MODELS",
        "gemini-3-flash-preview,gemini-4-hydrogen,gemini-3.7-flash,gemini-3.5-flash,gemini-flash-latest",
    ).split(",")
    if m.strip()
]

VALID_SCENES = {"workshop", "outdoor", "lab", "cabin"}
VALID_PROPS = {"sphere", "dimpled", "gear", "pendulum", "airflow", "none"}
VALID_FACES = {"neutral", "smug", "determined", "angry", "laugh", "shock", "worried", "blow", "smirk", "sleepy"}
VALID_ARMS = {"down", "hips", "point", "up", "lantern", "cross", "hammer", "blow", "belly", "flail", "coin", "shrug", "grope", "fan", "cough", "raise", "hang", "match", "knock"}
VALID_HATS = {"flatcap", "tophat", "cap", "beanie", "goggles", "hood", "pilot", "none"}
VALID_SFX = {"hammer_hit.wav", "whoosh.wav", "pop.wav", "ding.wav", "boom.wav"}


def call_gemini(prompt: str, api_key: str) -> tuple[str, str]:
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.85, "maxOutputTokens": 8192},
    }
    last_err = None
    for model in DEFAULT_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return model, data["candidates"][0]["content"]["parts"][0]["text"]
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            last_err = f"{model} HTTP {e.code}: {body[:200]}"
            if e.code in (404, 429, 500, 502, 503, 504):
                time.sleep(2)
                continue
            raise RuntimeError(last_err) from e
        except (TimeoutError, urllib.error.URLError, OSError) as e:
            last_err = f"{model}: {e}"
            time.sleep(2)
            continue
    raise RuntimeError(f"All Gemini models failed: {last_err}")


def extract_json(raw: str) -> dict:
    raw = raw.strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", raw, re.DOTALL)
    if m:
        raw = m.group(1)
    return json.loads(raw)


def validate_and_normalize(ep: dict) -> dict:
    script = (ep.get("script") or "").strip()
    words = script.split()
    if not (175 <= len(words) <= 255):
        raise ValueError(f"Script word count {len(words)} outside 175-255 range for 60s Short")
    upper = script.upper()
    for banned in ("SUBSCRIBE", "FOLLOW FOR MORE", "LIKE AND", "LINK IN BIO", "RICKS CLIPS", "POPZAP"):
        if banned in upper:
            raise ValueError(f"Banned CTA/brand phrase in script: {banned}")

    cast = ep.get("cast") or {}
    if not cast:
        raise ValueError("Missing cast")
    for k, v in cast.items():
        if v.get("hat") not in VALID_HATS:
            v["hat"] = "goggles"
        v.setdefault("skin", "#f6dec2")

    shots = ep.get("shots") or []
    if len(shots) < 6:
        raise ValueError(f"Need at least 6 shots, got {len(shots)}")
    script_norm = {re.sub(r"[^\w'-]", "", w).lower() for w in words}
    for i, s in enumerate(shots):
        if s.get("scene") not in VALID_SCENES:
            s["scene"] = "workshop"
        if s.get("prop") not in VALID_PROPS:
            s["prop"] = "none"
        if i == 0:
            s["start_word"] = "__START__"
        else:
            sw = re.sub(r"[^\w'-]", "", str(s.get("start_word", ""))).lower()
            if sw not in script_norm:
                raise ValueError(f"Shot {i} start_word '{s.get('start_word')}' not found in script")
        for a in s.get("actors", []):
            if a.get("who") not in cast:
                a["who"] = next(iter(cast))
            if a.get("face") not in VALID_FACES:
                a["face"] = "determined"
            if a.get("arms") not in VALID_ARMS:
                a["arms"] = "point"

    clean_sfx = []
    for ev in ep.get("sfx", [])[:5]:
        if isinstance(ev, list) and len(ev) >= 2 and ev[0] in VALID_SFX:
            wclean = re.sub(r"[^\w'-]", "", str(ev[1])).lower()
            if wclean in script_norm:
                clean_sfx.append([ev[0], ev[1], 0.04, -3, None, 0.08])
    ep["sfx"] = clean_sfx
    ep["voice"] = ep.get("voice") if ep.get("voice") in {"am_puck", "am_michael", "bm_george", "bm_fable"} else "am_puck"
    ep["speed"] = float(ep.get("speed") or 1.18)
    ep["music_mode"] = ep.get("music_mode") if ep.get("music_mode") in {"marimba", "synth"} else "marimba"
    ep["music_bpm"] = int(ep.get("music_bpm") or 116)
    return ep


def generate_episode(requested_topic: str = "") -> Path:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY")

    history = json.loads(HISTORY_FILE.read_text(encoding="utf-8")) if HISTORY_FILE.exists() else {"topics": [], "uploads": []}
    past = history.get("topics", [])

    topic_line = f"Use this exact engineering/science paradox topic: {requested_topic}" if requested_topic else (
        "Pick ONE real, surprising everyday engineering, physics, or design paradox "
        "(e.g., why bridges have metal teeth, why skyscrapers have a giant hanging ball, why train wheels are cones, "
        "why manhole covers are round, why cooling towers are curved, why submarines have rounded hulls, etc.) "
        "that is NOT in the past topics list."
    )

    err_note = ""
    for attempt in range(3):
        prompt = f"""You create 60-second animated engineering/science story Shorts in a high-retention 5-beat narrative style.
{topic_line}
Already used topics (DO NOT REPEAT): {json.dumps(past)}
{err_note}

Return STRICT JSON matching this schema (no markdown commentary outside JSON):
{{
  "slug": "short-kebab-slug",
  "title": "Why X Does Y",
  "yt_title": "Short Catchy Title <= 55 chars #Shorts",
  "yt_description": "2-line intriguing summary + #Engineering #ScienceFacts #Shorts",
  "yt_tags": ["Shorts", "Engineering", "ScienceFacts", "Physics"],
  "voice": "am_puck",
  "speed": 1.18,
  "music_mode": "marimba",
  "music_bpm": 116,
  "script": "205 to 230 word 5-beat story. Beat 1 (0-4s): In-media-res baffling action + stakes. Beat 2 (4-18s): Rewind/context & why everyone mocked it. Beat 3 (18-34s): Escalation or experiment. Beat 4 (34-48s): Turning point/test. Beat 5 (48-62s): Crisp physics/mechanism payoff ending on a punchy statement. ZERO subscribe/follow CTAs. Write numbers as spoken words (thirty-five, eighteen hundreds).",
  "cast": {{
    "hero": {{"body": "#1d3557", "shirt": "#f4f1de", "apron": "#d65a31", "hat": "goggles", "hatColor": "#e9c46a", "hair": "#3a2618", "blush": true}},
    "skeptic": {{"body": "#e9c46a", "shirt": "#f4f1de", "hat": "tophat", "hatColor": "#1d3557", "hair": "#5c3c24", "mustache": true, "waistcoat": true}}
  }},
  "shots": [
    {{
      "id": "hook-1",
      "start_word": "__START__",
      "scene": "workshop",
      "cam_from": [-0.2, 1.45, 3.0],
      "cam_to": [0.2, 1.38, 2.2],
      "tgt_from": [-0.1, 1.05, 0],
      "tgt_to": [0.1, 1.05, 0],
      "fov": 48,
      "sign_title": "SHORT SIGN",
      "sign_sub": "MAX 24 CHARS",
      "prop": "gear",
      "actors": [
        {{"who": "hero", "x": -0.6, "z": 0.4, "face": "determined", "arms": "hammer", "turn": 0.4}},
        {{"who": "skeptic", "x": 0.9, "z": 0.3, "face": "laugh", "arms": "point", "turn": -0.3}}
      ]
    }}
  ],
  "sfx": [["hammer_hit.wav", "wordFromScript"], ["whoosh.wav", "laterWordFromScript"], ["ding.wav", "finalPayoffWord"]]
}}

Rules:
- Provide 8 to 11 shots spanning the full script from __START__ through Beat 5.
- Every shot's "start_word" (after shot 0) MUST appear verbatim in "script".
- Only use scenes: "workshop", "outdoor", "lab", "cabin".
- Only use props: "sphere", "dimpled", "gear", "pendulum", "airflow", "none".
- Keep actors within x in [-0.75, 0.75], z in [-0.6, 0.6], and camera z in [2.8, 5.5] with fov 48-52 so characters are never clipped at edges.
- When consecutive shots share the same "scene", set "join_prev": true and "dissolve": false for smooth camera flights; when changing scenes, set "dissolve": true.
- Only use sfx files from: "hammer_hit.wav", "whoosh.wav", "pop.wav", "ding.wav", "boom.wav"."""

        model, text = call_gemini(prompt, api_key)
        try:
            ep = validate_and_normalize(extract_json(text))
            out_path = ROOT / "src" / "films" / "episode" / "episode.json"
            out_path.write_text(json.dumps(ep, indent=2, ensure_ascii=False), encoding="utf-8")
            (ROOT / "src" / "films" / "episode" / "script.txt").write_text(ep["script"], encoding="utf-8")
            print(f"Generated episode '{ep['title']}' ({len(ep['script'].split())} words) via {model}", flush=True)
            return out_path
        except Exception as exc:
            err_note = f"\nPrevious attempt failed validation: {exc}. Fix this."
            print(f"Attempt {attempt + 1} rejected: {exc}", flush=True)

    raise RuntimeError("Failed to generate valid episode after 3 attempts")


if __name__ == "__main__":
    import sys
    generate_episode(" ".join(sys.argv[1:]).strip())
