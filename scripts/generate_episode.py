"""Generate an original 60-65s 3D engineering/science paradox episode.json AND topic-specific customProp.ts
using GEMINI_API_KEY, synced dynamically to the exact spoken words and validated with TypeScript."""
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HISTORY_FILE = ROOT / "history.json"
CUSTOM_PROP_FILE = ROOT / "src" / "films" / "episode" / "customProp.ts"
DEFAULT_MODELS = [
    m.strip()
    for m in os.environ.get(
        "GEMINI_MODELS",
        "gemini-3-flash-preview,gemini-2.5-flash,gemini-flash-latest",
    ).split(",")
    if m.strip()
]

VALID_SCENES = {"workshop", "outdoor", "lab", "cabin"}
VALID_FACES = {"neutral", "smug", "determined", "angry", "laugh", "shock", "worried", "blow", "smirk", "sleepy"}
VALID_ARMS = {"down", "hips", "point", "up", "lantern", "cross", "hammer", "blow", "belly", "flail", "coin", "shrug", "grope", "fan", "cough", "raise", "hang", "match", "knock"}
VALID_HATS = {"flatcap", "tophat", "cap", "beanie", "goggles", "hood", "pilot", "none"}
VALID_SFX = {"hammer_hit.wav", "whoosh.wav", "pop.wav", "ding.wav", "boom.wav"}


def call_gemini(prompt: str, api_key: str) -> tuple[str, str]:
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.75, "maxOutputTokens": 12288},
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
            with urllib.request.urlopen(req, timeout=120) as resp:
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


def validate_and_normalize(ep: dict) -> tuple[dict, str]:
    prop_ts = (ep.pop("custom_prop_ts", "") or "").strip()
    if "buildCustomProp" not in prop_ts or "THREE" not in prop_ts:
        raise ValueError("Missing valid custom_prop_ts exporting buildCustomProp(parent: THREE.Object3D)")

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
    for _, v in cast.items():
        if v.get("hat") not in VALID_HATS:
            v["hat"] = "goggles"
        v.setdefault("skin", "#f6dec2")

    shots = ep.get("shots") or []
    if len(shots) < 7:
        raise ValueError(f"Need at least 7 shots, got {len(shots)}")
    script_norm = {re.sub(r"[^\w'-]", "", w).lower() for w in words}
    for i, s in enumerate(shots):
        if s.get("scene") not in VALID_SCENES:
            s["scene"] = "workshop"
        s["prop_state"] = str(s.get("prop_state") or "default").strip()
        if not s.get("diagram"):
            s["diagram"] = {
                "mode": "diagram",
                "title": s.get("sign_title") or ep.get("title", "HOW IT WORKS"),
                "subtitle": s.get("sign_sub") or "",
            }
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
        if isinstance(ev, list) and len(ev) >= 2 and ev[0] in VALID_SFX and "-" not in str(ev[1]):
            wclean = re.sub(r"[^\w']", "", str(ev[1])).lower()
            if wclean in script_norm:
                clean_sfx.append([ev[0], ev[1], 0.04, -3, None, 0.08])
    ep["sfx"] = clean_sfx
    ep["voice"] = ep.get("voice") if ep.get("voice") in {"am_puck", "am_michael", "bm_george", "bm_fable"} else "am_puck"
    ep["speed"] = float(ep.get("speed") or 1.18)
    ep["music_mode"] = ep.get("music_mode") if ep.get("music_mode") in {"marimba", "synth"} else "marimba"
    ep["music_bpm"] = int(ep.get("music_bpm") or 116)
    return ep, prop_ts


def verify_typescript() -> tuple[bool, str]:
    npx = "npx.cmd" if os.name == "nt" else "npx"
    proc = subprocess.run([npx, "tsc", "--noEmit"], cwd=str(ROOT), capture_output=True, text=True)
    return proc.returncode == 0, (proc.stdout + "\n" + proc.stderr).strip()


def generate_episode(requested_topic: str = "") -> Path:
    api_key = os.environ.get("GEMINI_API_KEY", "").lstrip("\ufeff").strip()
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

    prev_prop = CUSTOM_PROP_FILE.read_text(encoding="utf-8") if CUSTOM_PROP_FILE.exists() else ""
    err_note = ""
    for attempt in range(3):
        prompt = f"""You create 60-second animated engineering/science story Shorts in a high-retention 5-beat narrative style.
{topic_line}
Already used topics (DO NOT REPEAT): {json.dumps(past)}
{err_note}

Return ONLY ONE valid JSON object (no markdown outside the JSON fences) containing BOTH the episode storyboard AND custom TypeScript Three.js code (`custom_prop_ts`) that builds the ACTUAL physical subject of the story (never generic spheres/toruses unless the topic is literally a ball/gear).

Story requirements:
1. Script length MUST be 195-235 words (~55-63 seconds at 1.18x speech rate). Zero CTAs ("subscribe", etc.).
2. 5-beat flow:
   - Beat 1 (Hook): Immediate vivid visual problem + stakes.
   - Beat 2 (Naive Myth + Skeptic): Wrong intuition introduced, skeptic laughs/doubts.
   - Beat 3 (Failed Naive Test): Demo of the wrong design failing clearly in 3D.
   - Beat 4 (Twist + Winning Mechanism): Working design succeeds clearly in 3D + geometric/physics explanation.
   - Beat 5 (Payoff): Memorable final visual wrap-up.
3. Visual explanatory design (CRITICAL — viewers must SEE what the words describe!):
   - Every shot MUST have a clear `diagram` object shown on a giant 2.75m x 1.4m display board behind the demo (`mode`: `"diagram"` | `"compare"` | `"alert"`, `title`, `subtitle` or `left_label`/`right_label` + `callout`).
   - Every shot MUST pass a distinct `prop_state` string matching what the spoken words describe in that shot (for example: `"speeding_train"`, `"flat_cylinder_wheel"`, `"flange_grind"`, `"cylinder_derail"`, `"cone_wheel_steer"`, `"radius_compare"`).
   - `custom_prop_ts` MUST export `CustomPropRig` and `buildCustomProp(parent: THREE.Object3D): CustomPropRig` using `import * as THREE from 'three';`.
   - Build recognizable, multi-part Three.js 3D models matching the topic (for example: for train wheels, build miniature curved twin steel rails + wooden sleepers, a colorful cobalt/ochre locomotive cab/chassis, flat cylinder wheels vs tapered cone wheels, glowing force/contact rings, axle sliding sideways on curves, derailment tilt/jump when `state` is the failure beat, and smooth curved-rail tracking when `state` is the cone beat!).
   - Keep ALL 3D objects inside local bounds `x in [-0.72, 0.72]`, `y in [0.0, 0.82]`, `z in [-0.36, 0.36]` relative to `group` so they sit squarely ON TOP of the 1.55m x 0.72m workbench/stage!
   - When spinning wheels along the X axle, put each wheel mesh (with `rotation.z = Math.PI / 2`) inside a `wheelPivot = new THREE.Group()` and spin `wheelPivot.rotation.x`, and place flanges at `localY` inside the rotated wheel mesh (not `localX`) so everything stays concentric!
   - Cast shadows on key meshes (`m.castShadow = true; m.receiveShadow = true;`).
   - TypeScript strict mode (`noUnusedLocals`, `noUnusedParameters`, `strict: true`): ONLY declare variables/params you actually use! Notice `update(state: string, p: number, t: number, word: string)` — omit trailing unused params in JS/TS like `(state: string, p: number, t: number) => {{ ... }}`.

Scene framing rules (9:16 vertical, table center is `(0, 0.78, -0.1)`):
- Camera: keep `cam_from`/`cam_to` around `[x, 1.5..1.9, 3.3..4.1]` and `tgt_from`/`tgt_to` around `[0, 1.25..1.4, -0.4]`, `fov` `48..50` so BOTH the 3D prop on the table (`y ~ 0.8..1.5`) AND the diagram board behind (`y ~ 2.08`) stay uncropped!
- Actors: place characters beside or behind the table (`x` around `-0.56` or `+0.56`, `z` around `-0.85` to `-0.65`, NEVER inside `x in [-0.5,0.5] & z in [-0.45,0.25]`) so they never get cropped at the edges and never overlap the 3D mechanism!

JSON schema:
{{
  "slug": "kebab-case-slug",
  "title": "Short Title",
  "yt_title": "Catchy Title #Shorts",
  "yt_description": "2-sentence description + #Engineering #Physics #Shorts",
  "yt_tags": ["Shorts", "Engineering", "ScienceFacts", "Physics"],
  "voice": "am_puck",
  "speed": 1.18,
  "music_mode": "marimba",
  "music_bpm": 116,
  "script": "195-235 word script...",
  "cast": {{
    "hero": {{"body": "#1d3557", "shirt": "#f4f1de", "apron": "#d65a31", "hat": "goggles", "hatColor": "#e9c46a", "hair": "#3a2618", "blush": true}},
    "skeptic": {{"body": "#e9c46a", "shirt": "#f4f1de", "hat": "tophat", "hatColor": "#1d3557", "hair": "#5c3c24", "mustache": true, "waistcoat": true}}
  }},
  "shots": [
    {{
      "id": "hook-1",
      "start_word": "__START__",
      "scene": "workshop",
      "cam_from": [0, 1.75, 3.9],
      "cam_to": [0, 1.55, 3.2],
      "tgt_from": [0, 1.35, -0.4],
      "tgt_to": [0, 1.3, -0.3],
      "fov": 49,
      "prop_state": "speeding_train",
      "diagram": {{
        "mode": "alert",
        "title": "SHARP CURVE DANGER",
        "subtitle": "WHY DON'T TRAINS DERAIL?",
        "callout": "NO STEERING WHEEL"
      }},
      "actors": [
        {{"who": "hero", "x": -0.72, "z": -0.8, "face": "determined", "arms": "point", "turn": 0.4}},
        {{"who": "skeptic", "x": 0.72, "z": -0.8, "face": "worried", "arms": "flail", "turn": -0.4}}
      ]
    }}
  ],
  "sfx": [["hammer_hit.wav", "wordFromScript"], ["whoosh.wav", "laterWordFromScript"], ["ding.wav", "finalPayoffWord"]],
  "custom_prop_ts": "import * as THREE from 'three';\\nexport interface CustomPropRig {{ group: THREE.Group; update: (state: string, p: number, t: number, word: string) => void; }}\\nexport function buildCustomProp(parent: THREE.Object3D): CustomPropRig {{ ... }}"
}}

Rules:
- Provide 8 to 11 shots spanning the full script from __START__ through Beat 5.
- Every shot's "start_word" (after shot 0) MUST appear verbatim in "script".
- Only use scenes: "workshop", "outdoor", "lab", "cabin".
- When consecutive shots share the same "scene", set "join_prev": true and "dissolve": false for smooth camera flights; when changing scenes, set "dissolve": true.
- Only use sfx files from: "hammer_hit.wav", "whoosh.wav", "pop.wav", "ding.wav", "boom.wav"."""

        model, text = call_gemini(prompt, api_key)
        try:
            ep, prop_ts = validate_and_normalize(extract_json(text))
            CUSTOM_PROP_FILE.write_text(prop_ts + "\n", encoding="utf-8")
            ok, ts_err = verify_typescript()
            if not ok:
                raise ValueError(f"TypeScript check failed on custom_prop_ts:\n{ts_err[:1200]}")

            out_path = ROOT / "src" / "films" / "episode" / "episode.json"
            out_path.write_text(json.dumps(ep, indent=2, ensure_ascii=False), encoding="utf-8")
            (ROOT / "src" / "films" / "episode" / "script.txt").write_text(ep["script"], encoding="utf-8")
            print(f"Generated episode '{ep['title']}' ({len(ep['script'].split())} words) + customProp.ts via {model}", flush=True)
            return out_path
        except Exception as exc:
            err_note = f"\nPrevious attempt failed validation: {exc}. Fix this carefully."
            print(f"Attempt {attempt + 1} rejected: {exc}", flush=True)

    if prev_prop:
        CUSTOM_PROP_FILE.write_text(prev_prop, encoding="utf-8")
    raise RuntimeError("Failed to generate valid episode + customProp.ts after 3 attempts")


if __name__ == "__main__":
    import sys
    generate_episode(" ".join(sys.argv[1:]).strip())
