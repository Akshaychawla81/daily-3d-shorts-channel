"""Generate an original 45-52s @RicksClips3000-paced engineering/science paradox episode
using GEMINI_API_KEY + live @RicksClips3000 & channel winner signals.

Supports:
  --engine 3d  (default) -> episode.json + customProp.ts (Three.js + Remotion), checked with tsc --noEmit
  --engine 25d           -> episode.json + shots.js (2.5D Canvas engine), checked with node + capture.mjs
"""
import argparse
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
EP_DIR = ROOT / "src" / "films" / "episode"
CUSTOM_PROP_FILE = EP_DIR / "customProp.ts"
SHOTS_25D_FILE = ROOT / "canvas25d" / "src" / "shots.js"
CAPTURE_25D = ROOT / "canvas25d" / "tools" / "capture.mjs"
DEFAULT_MODELS = [
    m.strip()
    for m in os.environ.get(
        "GEMINI_MODELS",
        "gemini-3.8-flash,gemini-3.6-flash,gemini-3.5-flash-lite,gemini-3-flash-preview,gemini-flash-latest",
    ).split(",")
    if m.strip()
]

VALID_SCENES = {"workshop", "outdoor", "lab", "cabin"}
VALID_FACES = {"neutral", "smug", "determined", "angry", "laugh", "shock", "worried", "blow", "smirk", "sleepy"}
VALID_ARMS = {"down", "hips", "point", "up", "lantern", "cross", "hammer", "blow", "belly", "flail", "coin", "shrug", "grope", "fan", "cough", "raise", "hang", "match", "knock"}
VALID_HATS = {"flatcap", "tophat", "cap", "beanie", "goggles", "hood", "pilot", "none"}
VALID_SFX = {"hammer_hit.wav", "whoosh.wav", "pop.wav", "ding.wav", "boom.wav"}


TOPIC_DOMAINS = [
    ("Maritime, Ships & Ocean Engineering", "ships, submarines, hulls, propellers, anchors, lighthouses, harbor locks"),
    ("Railways, Bridges & Tunnels", "train wheels, railway tracks, suspension cables, tunnels, steam valves"),
    ("Everyday Locks, Fasteners & Mechanisms", "padlocks, zippers, aerosol cans, mechanical latches, safety hinges, gears"),
    ("Aviation, Rotorcraft & Aerospace", "swept wings, winglets, ejection seats, black boxes, gyroscopes, runways"),
    ("Roads, Traffic & Civil Safety", "rumble strips, highway guardrails, manhole geometry, fire hydrants, floodgates"),
    ("Tools, Presses & Heavy Machinery", "ratchet wrenches, crane counterweights, saw kerfs, hydraulic dampers"),
    ("Acoustics, Optics & Precision Instruments", "Fresnel lenses, parabolic dishes, tuning forks, acoustic baffles, barometers"),
    ("Rescue, Fire & Survival Hardware", "fire hose nozzles, rescue pulleys, pressure relief valves, escape chutes"),
]
VOICE_ROTATION = ["am_puck", "bm_george", "am_michael", "bm_fable"]
BANNED_REPEAT_SUBJECTS = {
    "golf", "tennis", "baseball", "softball", "basketball", "soccer", "football",
    "pringles", "roller coaster", "coaster", "wine", "soda", "jerrycan",
    "tape measure", "airplane window", "shipping container", "gas pump",
}
STOPWORDS = {
    "the", "and", "why", "how", "what", "are", "is", "was", "have", "has", "need",
    "needs", "for", "with", "into", "from", "that", "this", "they", "he", "she",
    "shorts", "secret", "genius", "invisible", "deadly", "shape", "shaped", "tiny",
    "curve", "curved", "dents", "hole", "fuzz", "stitches", "dangerous",
}


def _subject_tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {w for w in words if len(w) > 2 and w not in STOPWORDS}


def call_gemini(prompt: str, api_key: str) -> tuple[str, str]:
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.9, "maxOutputTokens": 12288},
    }
    last_err = None
    backoff = [4, 12, 24]
    for round_idx, wait_s in enumerate(backoff, 1):
        for model in DEFAULT_MODELS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=180) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                return model, data["candidates"][0]["content"]["parts"][0]["text"]
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", errors="replace")
                last_err = f"{model} HTTP {e.code}: {body[:200]}"
                print(f"[gemini round {round_idx}] {last_err}")
                if e.code in (404, 429, 500, 502, 503, 504):
                    time.sleep(2)
                    continue
                raise RuntimeError(last_err) from e
            except (TimeoutError, urllib.error.URLError, OSError) as e:
                last_err = f"{model}: {e}"
                print(f"[gemini round {round_idx}] {last_err}")
                time.sleep(2)
                continue
        if round_idx < len(backoff):
            print(f"[gemini] All models failed in round {round_idx}; retrying in {wait_s}s...")
            time.sleep(wait_s)
    raise RuntimeError(f"All Gemini models failed: {last_err}")


def extract_json(raw: str) -> dict:
    raw = raw.strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", raw, re.DOTALL)
    if m:
        raw = m.group(1)
    return json.loads(raw)


def normalize_common(ep: dict, past_titles: list[str] | None = None, check_novelty: bool = True) -> tuple[dict, set[str]]:
    script = (ep.get("script") or "").strip()
    words = script.split()
    if not (180 <= len(words) <= 255):
        raise ValueError(f"Script word count {len(words)} outside 180-255 range for 54-65s viral story Short")
    upper = script.upper()
    for banned in ("SUBSCRIBE", "FOLLOW FOR MORE", "LIKE AND", "LINK IN BIO", "RICKS CLIPS", "POPZAP"):
        if banned in upper:
            raise ValueError(f"Banned CTA/brand phrase in script: {banned}")
    opener_lower = " ".join(words[:6]).lower()
    if opener_lower.startswith(("have you ever", "imagine ", "you probably", "did you know")):
        raise ValueError("Opening must be a third-person physical act at 0.00s, never a Q&A or second-person opener")
    if "you see," not in script.lower() and "you see " not in script.lower():
        raise ValueError("Script must include the 'You see,' mechanism reveal pivot")

    title_combo = f"{ep.get('title', '')} {ep.get('yt_title', '')}".lower()
    if check_novelty:
        for kw in BANNED_REPEAT_SUBJECTS:
            if kw in title_combo:
                raise ValueError(f"Repeated overused subject '{kw}' — choose a completely fresh object/domain")
        cur_tokens = _subject_tokens(title_combo)
        for prev in (past_titles or []):
            prev_tokens = _subject_tokens(prev)
            overlap = cur_tokens & prev_tokens
            if len(overlap) >= 2 or (len(overlap) == 1 and len(cur_tokens) <= 2):
                raise ValueError(f"Topic too similar to past video '{prev}' (shared: {sorted(overlap)})")

    script_norm = {re.sub(r"[^\w'-]", "", w).lower() for w in words}
    clean_sfx = []
    for ev in ep.get("sfx", [])[:7]:
        if isinstance(ev, list) and len(ev) >= 2 and ev[0] in VALID_SFX and "-" not in str(ev[1]):
            wclean = re.sub(r"[^\w']", "", str(ev[1])).lower()
            if wclean in script_norm:
                clean_sfx.append([ev[0], ev[1], 0.04, -3, None, 0.08])
    ep["sfx"] = clean_sfx
    ep["voice"] = ep.get("voice") if ep.get("voice") in {"am_puck", "am_michael", "bm_george", "bm_fable"} else "am_puck"
    ep["speed"] = float(ep.get("speed") or 1.21)
    ep["music_mode"] = ep.get("music_mode") if ep.get("music_mode") in {"marimba", "synth"} else "marimba"
    ep["music_bpm"] = int(ep.get("music_bpm") or 124)
    yt_title = (ep.get("yt_title") or ep.get("title") or "Why They Stopped the Test").strip()
    # Strip question marks and non-ASCII emojis per viral title formula (clean 4-7 words + #Shorts)
    yt_title = re.sub(r"[^\x20-\x7E]+", "", yt_title).replace("?", "").strip()
    if "#shorts" not in yt_title.lower():
        suffix = " #Shorts"
        yt_title = yt_title[: 100 - len(suffix)].rstrip() + suffix
    ep["yt_title"] = yt_title[:100]
    return ep, script_norm


def validate_3d_episode(ep: dict, past_titles: list[str] | None = None, check_novelty: bool = True, slot_idx: int = 0) -> tuple[dict, str]:
    prop_ts = (ep.pop("custom_prop_ts", "") or "").strip()
    if "buildCustomProp" not in prop_ts or "THREE" not in prop_ts:
        raise ValueError("Missing valid custom_prop_ts exporting buildCustomProp(parent: THREE.Object3D)")
    ep, script_norm = normalize_common(ep, past_titles=past_titles, check_novelty=check_novelty)
    # Prevent every episode defaulting to am_puck + marimba when Gemini copies schema defaults
    if ep.get("voice") == "am_puck" and slot_idx % len(VOICE_ROTATION) != 0:
        ep["voice"] = VOICE_ROTATION[slot_idx % len(VOICE_ROTATION)]
    if ep.get("music_mode") == "marimba" and slot_idx % 2 == 1:
        ep["music_mode"] = "synth"

    cast = ep.get("cast") or {}
    if not cast:
        raise ValueError("Missing cast")
    for _, v in cast.items():
        if v.get("hat") not in VALID_HATS:
            v["hat"] = "goggles"
        v.setdefault("skin", "#f6dec2")

    shots = ep.get("shots") or []
    if len(shots) < 16:
        raise ValueError(f"Need at least 16 rapid-cut shots (~2.2-3.3s each) for viral pacing, got {len(shots)}")
    distinct_scenes = {s.get("scene") for s in shots if s.get("scene") in VALID_SCENES}
    if len(distinct_scenes) < 3:
        raise ValueError(f"Need at least 3 distinct scene worlds for lighting contrast, got {len(distinct_scenes)}")
    last_diagram = {
        "mode": "diagram",
        "title": ep.get("title", "HOW IT WORKS"),
        "subtitle": "PHYSICS IN ACTION",
    }
    for i, s in enumerate(shots):
        if s.get("scene") not in VALID_SCENES:
            s["scene"] = "workshop"
        s["prop_state"] = str(s.get("prop_state") or "default").strip()
        if not s.get("diagram"):
            if s.get("sign_title") or s.get("sign_sub"):
                s["diagram"] = {
                    "mode": "diagram",
                    "title": s.get("sign_title") or ep.get("title", "HOW IT WORKS"),
                    "subtitle": s.get("sign_sub") or "",
                }
            else:
                s["diagram"] = dict(last_diagram)
        last_diagram = s["diagram"]
        if i == 0:
            s["start_word"] = "__START__"
        else:
            sw = re.sub(r"[^\w'-]", "", str(s.get("start_word", ""))).lower()
            if sw not in script_norm:
                raise ValueError(f"Shot {i} start_word '{s.get('start_word')}' not found in script")
        raw_actors = s.get("actors")
        actors = [a for a in raw_actors if isinstance(a, dict)] if isinstance(raw_actors, list) else []
        s["actors"] = actors
        cf = s.get("cam_from") if isinstance(s.get("cam_from"), list) and len(s["cam_from"]) >= 3 else [0, 1.5, 3.2]
        ct = s.get("cam_to") if isinstance(s.get("cam_to"), list) and len(s["cam_to"]) >= 3 else [0, 1.5, 3.2]
        tf = s.get("tgt_from") if isinstance(s.get("tgt_from"), list) and len(s["tgt_from"]) >= 3 else [0, 1.1, -0.25]
        tt = s.get("tgt_to") if isinstance(s.get("tgt_to"), list) and len(s["tgt_to"]) >= 3 else [0, 1.1, -0.25]
        cam_dist_min = min(
            ((float(cf[0]) - float(tf[0])) ** 2 + (float(cf[2]) - float(tf[2])) ** 2) ** 0.5,
            ((float(ct[0]) - float(tt[0])) ** 2 + (float(ct[2]) - float(tt[2])) ** 2) ** 0.5,
        )
        max_actor_x = min(0.72, max(0.25, (cam_dist_min - 0.8) * 0.25))
        for a in actors:
            if a.get("who") not in cast:
                a["who"] = next(iter(cast))
            if a.get("face") not in VALID_FACES:
                a["face"] = "determined"
            if a.get("arms") not in VALID_ARMS:
                a["arms"] = "point"
            if "x" in a:
                try:
                    a["x"] = round(max(-max_actor_x, min(max_actor_x, float(a["x"]))), 2)
                except (TypeError, ValueError):
                    pass
    return ep, prop_ts


def validate_25d_episode(ep: dict, past_titles: list[str] | None = None, check_novelty: bool = True) -> tuple[dict, str]:
    shots_js = (ep.pop("shots_25d_js", "") or "").strip()
    if "buildShots" not in shots_js or "export function buildShots" not in shots_js:
        raise ValueError("Missing shots_25d_js exporting buildShots()")
    ep, _ = normalize_common(ep, past_titles=past_titles, check_novelty=check_novelty)
    return ep, shots_js


def verify_typescript() -> tuple[bool, str]:
    npx = "npx.cmd" if os.name == "nt" else "npx"
    proc = subprocess.run([npx, "tsc", "--noEmit"], cwd=str(ROOT), capture_output=True, text=True)
    return proc.returncode == 0, (proc.stdout + "\n" + proc.stderr).strip()


def verify_25d_js() -> tuple[bool, str]:
    chk = subprocess.run(["node", "--check", str(SHOTS_25D_FILE)], cwd=str(ROOT), capture_output=True, text=True)
    if chk.returncode != 0:
        return False, (chk.stdout + "\n" + chk.stderr).strip()
    if (EP_DIR / "words.json").exists():
        sim = subprocess.run(["node", str(CAPTURE_25D), "check"], cwd=str(ROOT), capture_output=True, text=True)
        if sim.returncode != 0 or "CHECK OK" not in sim.stdout:
            return False, (sim.stdout + "\n" + sim.stderr).strip()
    return True, ""


def build_topic_context(requested_topic: str) -> tuple[str, str, list[str], int]:
    history = json.loads(HISTORY_FILE.read_text(encoding="utf-8")) if HISTORY_FILE.exists() else {"topics": [], "uploads": []}
    past = list({*history.get("topics", []), *[u.get("title", "") for u in history.get("uploads", []) if u.get("title")]})
    slot_idx = len(history.get("uploads", []))

    signals_block = ""
    if not requested_topic:
        try:
            from trending_topics import gather_topic_signals
            sig = gather_topic_signals()
            ricks = "\n".join(f"- [{r['views']:,} views] {r['title']}" for r in sig.get("ricks_clips", [])[:10])
            trends = "\n".join(f"- [{r['views']:,} views] {r['title']} ({r['channel']})" for r in sig.get("trending", [])[:12])
            if ricks or trends:
                signals_block = (
                    "\nSTYLE & TRENDING INSPIRATION SIGNALS (use ONLY for pacing/hook energy, DO NOT copy any subject already covered):\n"
                    + (f"@RicksClips3000 top viral hits (style reference only):\n{ricks}\n" if ricks else "")
                    + (f"Trending YouTube English engineering/design Shorts:\n{trends}\n" if trends else "")
                )
        except Exception as exc:
            print(f"Warning: trending topic gather skipped ({exc})", flush=True)

    domain_name, domain_examples = TOPIC_DOMAINS[slot_idx % len(TOPIC_DOMAINS)]
    banned_words_str = ", ".join(sorted(BANNED_REPEAT_SUBJECTS))
    topic_line = f"Use this exact engineering/design true-story topic: {requested_topic}" if requested_topic else (
        f"TODAY'S REQUIRED ENGINEERING DOMAIN: **{domain_name}** (e.g., {domain_examples}).\n"
        "Pick ONE viral TRUE origin story, rescue mechanism, or counter-intuitive design paradox from TODAY'S REQUIRED DOMAIN where an inventor or engineer made an odd physical shape/cut/notch/mechanism that skeptics mocked before physics proved it genius.\n"
        "STRICT ANTI-REPETITION & TOPIC RULES:\n"
        f"- STRICTLY FORBIDDEN SUBJECTS (we already covered or overused them): {banned_words_str}.\n"
        "- NEVER pick any sports ball (golf/tennis/baseball/etc.), snack packaging, soda can, wine bottle, or anything remotely similar to the Already used topics list.\n"
        "- Frame it as an active THIRD-PERSON true story or prototype test — NEVER dry textbook Q&A ('Have you ever wondered...', 'Science behind...').\n"
        "- `yt_title`: EXACTLY 4-7 words in clean Title Case naming the concrete object/mechanism + `#Shorts` at the end (ZERO emojis, ZERO question marks `?`).\n"
        "- Make it 100% original and distinct in both subject AND setting from every item in Already used topics."
    )
    return topic_line, signals_block, past, slot_idx


def build_3d_prompt(topic_line: str, signals_block: str, past: list[str], err_note: str) -> str:
    return f"""You create high-retention 55-63s animated 3D true-story engineering Shorts rendered in **Three.js + Remotion** (warm storybook 3D worlds, rapid camera flights every 2-3s, `@RicksClips3000` / `Celyxi` viral pacing).
{topic_line}
{signals_block}
Already used topics (DO NOT REPEAT): {json.dumps(past)}
{err_note}

Return ONLY ONE valid JSON object (no markdown outside JSON fences) containing BOTH the episode storyboard (`shots`, `cast`, `script`) AND custom TypeScript Three.js code (`custom_prop_ts`) that builds and animates the ACTUAL physical 3D scene mechanism!

Viral Retention & Story Architecture (TARGET 60%+ STAYED TO WATCH):
1. Script MUST be **195-230 words** (~55-62s at speed `1.21` / ~3.7 words/sec — sweet spot). Crisp 9-14 word sentences. ZERO CTAs (`subscribe`, `follow`, etc.). End sharply on the final ironic or payoff image.
2. **Mandatory 0.00s Third-Person Opening Act (Beat 1, first 10-14 words):**
   - Drop straight into a specific person performing a bizarre or urgent physical act in the very first words (`"A chief engineer smashed the glass pressure gauge with a wrench..."` or `"Two workers dropped inside a steel shaft while the foreman..."`).
   - NEVER open with a question (`"Have you ever..."`), `"Imagine..."`, or second-person `"You..."`.
3. **Mandatory `"You see,"` Reveal Pivot (Beat 4, ~55-65% into the script):**
   - Right after bystanders/skeptics mock the hero or the naive fix fails dramatically, pivot with the exact phrase **`"You see,"`** followed by the counter-intuitive physical principle.
4. **Rapid Visual Choreography — 16 to 22 Shots Across 3+ Scene Worlds (~2.2-3.4s per shot):**
   - Provide **16 to 22 shots** (`>= 16` required). Every shot after Shot 0 MUST have a `start_word` verbatim from `script` (no hyphenated words in `start_word` or `sfx`).
   - **Frame-0 Storytelling Hook (`shots[0]`, `start_word: "__START__"`):** Start IN MEDIA RES with a dynamic medium/close camera (`cam_from` / `cam_to` angled freshly — vary height, side angle, or reverse zoom per episode!) focused on hero + 3D mechanism in the scene that best fits the story (`outdoor`, `workshop`, `cabin`, or `lab`) — NEVER copy the same default angles or always start on `outdoor`!
   - Use **at least 3 distinct scenes** across the arc with varied visual pacing and **fresh cast wardrobe/hats** matched to the story (`flatcap`, `tophat`, `cap`, `beanie`, `goggles`, `hood`, `pilot` + fresh jacket/apron colors — do NOT reuse the same goggles+tophat pairing every episode!).
   - Vary `voice` (`am_puck`, `am_michael`, `bm_george`, `bm_fable`), `music_mode` (`marimba` or `synth`), and `music_bpm` (`114-130`) so each video feels fresh.
   - Set `join_prev: true, dissolve: false` on consecutive shots inside the same scene for snappy whip-pans, push-ins, and high-angle reveals; set `dissolve: true` on scene changes.
   - Use `diagram` punchily: short alert/story banners (`mode: "alert"`, `title` <= 20 characters, `callout` <= 26 characters) during story beats, and `mode: "compare"` or `"diagram"` (`cam_from`/`cam_to` stepped back to `z ~ 3.4..3.8` so the board at `y ~ 2.08` is clear) when `"You see,"` reveals the physics!
   - Actors: ALWAYS include `"actors": [...]` as a JSON array (never `null`, use `[]` for pure close-ups), keeping characters beside or behind the stage centerpiece (`z` in `[-0.85, -0.65]`, `|x| <= 0.48` on close-ups `z < 3.0`, or `±0.72` on wider shots `z >= 3.2`) — NEVER inside `x in [-0.5, 0.5] & z in [-0.45, 0.25]`.
5. `custom_prop_ts` Rules (TypeScript strict mode — MUST pass `npx tsc --noEmit`!):
   - Export `CustomPropRig` (`group: THREE.Group; update: (state: string, p: number, t: number, word: string) => void;`) and `buildCustomProp(parent: THREE.Object3D): CustomPropRig` (MUST call `parent.add(group)`).
   - Build recognizable, multi-part Three.js meshes inside local bounds `x in [-0.72, 0.72]`, `y in [0.05, 0.78]`, `z in [-0.36, 0.36]` — note `y = 0` IS ALREADY the tabletop/stage surface (`world.ts` raises `group.position.y` onto the workbench/plinth automatically), so keep prop centers around `y = 0.32..0.52`!
   - Animate visibly per `prop_state` across story beats (e.g., `hook_act`, `panic_fail`, `reveal_mechanism`, `payoff_win`).
   - Strict TypeScript (`noUnusedLocals`, `noUnusedParameters`): omit unused trailing args in `update`, e.g. `update: (state, p, t) => {{ ... }}`.

JSON schema:
{{
  "slug": "kebab-case-slug",
  "title": "Short Title",
  "yt_title": "Why He Used Odd Object #Shorts",
  "yt_description": "2-sentence story summary + #Engineering #History #Shorts",
  "yt_tags": ["Shorts", "Engineering", "TrueStory", "ScienceFacts"],
  "voice": "am_puck",
  "speed": 1.21,
  "music_mode": "marimba",
  "music_bpm": 124,
  "script": "195-230 word third-person true-story script with You see, pivot...",
  "cast": {{
    "hero": {{"body": "#1d3557", "shirt": "#f4f1de", "apron": "#d65a31", "hat": "goggles", "hatColor": "#e9c46a", "hair": "#3a2618", "blush": true}},
    "skeptic": {{"body": "#e9c46a", "shirt": "#f4f1de", "hat": "tophat", "hatColor": "#1d3557", "hair": "#5c3c24", "mustache": true, "waistcoat": true}}
  }},
  "shots": [
    {{
      "id": "hook-act",
      "start_word": "__START__",
      "scene": "outdoor",
      "cam_from": [0.35, 1.55, 2.55],
      "cam_to": [0.0, 1.42, 2.15],
      "tgt_from": [0.0, 1.18, -0.25],
      "tgt_to": [0.0, 1.12, -0.25],
      "fov": 50,
      "prop_state": "hook_act",
      "diagram": {{
        "mode": "alert",
        "title": "8 MINUTES LEFT",
        "callout": "DO NOT JUMP"
      }},
      "actors": [
        {{"who": "hero", "x": -0.7, "z": -0.78, "face": "determined", "arms": "point", "turn": 0.4}},
        {{"who": "skeptic", "x": 0.72, "z": -0.82, "face": "shocked", "arms": "up", "turn": -0.35}}
      ]
    }}
  ],
  "sfx": [["boom.wav", "firstDramaticWord"], ["whoosh.wav", "pivotWord"], ["hammer_hit.wav", "impactWord"], ["pop.wav", "see"], ["ding.wav", "finalPayoffWord"]],
  "custom_prop_ts": "import * as THREE from 'three';\\nexport interface CustomPropRig {{ group: THREE.Group; update: (state: string, p: number, t: number, word: string) => void; }}\\nexport function buildCustomProp(parent: THREE.Object3D): CustomPropRig {{ ... }}"
}}"""


def build_25d_prompt(topic_line: str, signals_block: str, past: list[str], err_note: str) -> str:
    return f"""You create 45-52s animated engineering/science story Shorts in a high-retention 5-beat narrative style for our **2.5D Canvas engine** (Sunlit Ochre `#e9c46a` & Cobalt `#1d3557`).
{topic_line}
{signals_block}
Already used topics (DO NOT REPEAT): {json.dumps(past)}
{err_note}

Return ONLY ONE valid JSON object containing episode metadata (`script`, `sfx`, etc.) AND complete bespoke JavaScript module code (`shots_25d_js`) for `canvas25d/src/shots.js`.
Script: 165-185 words (~45-51s at 218 WPM), 5 beats, 11-14 rapid shots (`at: 0` on Shot 1 with 100% Frame-0 `K.board`/`K.lens`/`K.tag` visibility).

JSON schema:
{{
  "slug": "kebab-case-slug",
  "title": "Short Title",
  "yt_title": "Catchy Title #Shorts",
  "yt_description": "2-sentence explanation + #Engineering #Physics #Shorts",
  "yt_tags": ["Shorts", "Engineering", "ScienceFacts", "Physics"],
  "voice": "am_puck",
  "speed": 1.18,
  "music_mode": "marimba",
  "music_bpm": 116,
  "script": "165-185 word script...",
  "sfx": [["hammer_hit.wav", "simpleWord"], ["whoosh.wav", "laterWord"], ["ding.wav", "payoffWord"]],
  "shots_25d_js": "import {{ ctx, C, clamp, lerp, seg, eo, eio, eob, Wd, bigText }} from './core.js';\\nimport * as K from './core.js';\\nexport function buildShots() {{ const S = []; S.push({{ id: 's1', at: 0, bg: 'workshop', draw(lt, d, t) {{ ... }} }}); return {{ shots: S }}; }}"
}}"""


def generate_episode(requested_topic: str = "", engine: str = "3d") -> Path:
    api_key = os.environ.get("GEMINI_API_KEY", "").lstrip("\ufeff").strip()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY")

    topic_line, signals_block, past, slot_idx = build_topic_context(requested_topic)
    prev_prop = CUSTOM_PROP_FILE.read_text(encoding="utf-8") if CUSTOM_PROP_FILE.exists() else ""
    prev_shots = SHOTS_25D_FILE.read_text(encoding="utf-8") if SHOTS_25D_FILE.exists() else ""
    check_novelty = not bool(requested_topic)

    err_note = ""
    attempts = 4
    for attempt in range(attempts):
        prompt = (
            build_3d_prompt(topic_line, signals_block, past, err_note)
            if engine == "3d"
            else build_25d_prompt(topic_line, signals_block, past, err_note)
        )
        model, text = call_gemini(prompt, api_key)
        try:
            raw = extract_json(text)
            if engine == "3d":
                ep, prop_ts = validate_3d_episode(raw, past_titles=past, check_novelty=check_novelty, slot_idx=slot_idx)
                CUSTOM_PROP_FILE.write_text(prop_ts + "\n", encoding="utf-8")
                ok, ts_err = verify_typescript()
                if not ok:
                    raise ValueError(f"TypeScript check failed on custom_prop_ts:\n{ts_err[:1200]}")
            else:
                ep, shots_js = validate_25d_episode(raw, past_titles=past, check_novelty=check_novelty)
                SHOTS_25D_FILE.write_text(shots_js + "\n", encoding="utf-8")
                ok, v_err = verify_25d_js()
                if not ok:
                    raise ValueError(f"shots_25d_js verification failed:\n{v_err[:1000]}")

            EP_DIR.mkdir(parents=True, exist_ok=True)
            out_path = EP_DIR / "episode.json"
            out_path.write_text(json.dumps(ep, indent=2, ensure_ascii=False), encoding="utf-8")
            (EP_DIR / "script.txt").write_text(ep["script"], encoding="utf-8")
            print(f"Generated {engine.upper()} episode '{ep['title']}' ({len(ep['script'].split())} words) via {model}", flush=True)
            return out_path
        except Exception as exc:
            err_note = f"\nPrevious attempt failed validation: {exc}. Fix this carefully."
            print(f"Attempt {attempt + 1} rejected: {exc}", flush=True)

    if engine == "3d" and prev_prop:
        CUSTOM_PROP_FILE.write_text(prev_prop, encoding="utf-8")
    if engine == "25d" and prev_shots:
        SHOTS_25D_FILE.write_text(prev_shots, encoding="utf-8")
    raise RuntimeError(f"Failed to generate valid {engine} episode after {attempts} attempts")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("topic", nargs="*", help="Optional requested topic")
    ap.add_argument("--engine", choices=["3d", "25d"], default=os.environ.get("RENDER_ENGINE", "3d"))
    args = ap.parse_args()
    generate_episode(" ".join(args.topic).strip(), engine=args.engine)
