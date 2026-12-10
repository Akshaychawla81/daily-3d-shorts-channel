"""Generate an original 58-63s engineering/science paradox episode.json AND word-synced 2.5D Canvas shots.js
using GEMINI_API_KEY, validated with capture.mjs check (0 JS errors, 100% topic-specific visuals)."""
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
SHOTS_25D_FILE = ROOT / "canvas25d" / "src" / "shots.js"
CAPTURE_25D = ROOT / "canvas25d" / "tools" / "capture.mjs"
DEFAULT_MODELS = [
    m.strip()
    for m in os.environ.get(
        "GEMINI_MODELS",
        "gemini-3-flash-preview,gemini-flash-latest,gemini-2.5-flash-lite",
    ).split(",")
    if m.strip()
]

VALID_SFX = {"hammer_hit.wav", "whoosh.wav", "pop.wav", "ding.wav", "boom.wav"}


def call_gemini(prompt: str, api_key: str) -> tuple[str, str]:
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.75, "maxOutputTokens": 12288},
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


def validate_episode(ep: dict) -> tuple[dict, str]:
    shots_js = (ep.pop("shots_25d_js", "") or "").strip()
    if "buildShots" not in shots_js or "export function buildShots" not in shots_js:
        raise ValueError("Missing shots_25d_js exporting buildShots()")

    script = (ep.get("script") or "").strip()
    words = script.split()
    if not (150 <= len(words) <= 215):
        raise ValueError(f"Script word count {len(words)} outside 150-215 range for 45-52s Short")
    upper = script.upper()
    for banned in ("SUBSCRIBE", "FOLLOW FOR MORE", "LIKE AND", "LINK IN BIO", "RICKS CLIPS", "POPZAP"):
        if banned in upper:
            raise ValueError(f"Banned CTA/brand phrase in script: {banned}")

    script_norm = {re.sub(r"[^\w']", "", w).lower() for w in words}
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
    yt_title = (ep.get("yt_title") or ep.get("title") or "Engineering Secret").strip()
    if "#shorts" not in yt_title.lower():
        suffix = " #Shorts"
        yt_title = yt_title[: 100 - len(suffix)].rstrip() + suffix
    ep["yt_title"] = yt_title[:100]
    return ep, shots_js


def verify_25d_js() -> tuple[bool, str]:
    chk = subprocess.run(["node", "--check", str(SHOTS_25D_FILE)], cwd=str(ROOT), capture_output=True, text=True)
    if chk.returncode != 0:
        return False, (chk.stdout + "\n" + chk.stderr).strip()
    if (ROOT / "src" / "films" / "episode" / "words.json").exists():
        sim = subprocess.run(["node", str(CAPTURE_25D), "check"], cwd=str(ROOT), capture_output=True, text=True)
        if sim.returncode != 0 or "CHECK OK" not in sim.stdout:
            return False, (sim.stdout + "\n" + sim.stderr).strip()
    return True, ""


def generate_episode(requested_topic: str = "") -> Path:
    api_key = os.environ.get("GEMINI_API_KEY", "").lstrip("\ufeff").strip()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY")

    history = json.loads(HISTORY_FILE.read_text(encoding="utf-8")) if HISTORY_FILE.exists() else {"topics": [], "uploads": []}
    past = list({*history.get("topics", []), *[u.get("title", "") for u in history.get("uploads", []) if u.get("title")]})

    signals_block = ""
    if not requested_topic:
        try:
            from trending_topics import gather_topic_signals
            sig = gather_topic_signals()
            ricks = "\n".join(f"- [{r['views']:,} views] {r['title']}" for r in sig.get("ricks_clips", [])[:10])
            trends = "\n".join(f"- [{r['views']:,} views] {r['title']} ({r['channel']})" for r in sig.get("trending", [])[:12])
            channel_vids = sig.get("channel_winners", [])
            top_winners = [v for v in channel_vids if v["views"] >= 400][:4] or channel_vids[:2]
            lower_vids = [v for v in channel_vids if v not in top_winners][-3:]
            winners_txt = "\n".join(f"- [WINNER {r['views']:,} views] {r['title']}" for r in top_winners)
            losers_txt = "\n".join(f"- [LOWER {r['views']:,} views] {r['title']}" for r in lower_vids)
            if ricks or trends or winners_txt:
                signals_block = (
                    "\nLIVE YOUTUBE TRENDING & CHANNEL PERFORMANCE SIGNALS:\n"
                    + (f"Akkii Clips TOP PERFORMING WINNERS (MATCH THIS EXACT ICONIC SHAPE/EVERYDAY-OBJECT FORMULA):\n{winners_txt}\n" if winners_txt else "")
                    + (f"Akkii Clips lower-performing topics (avoid vague/multi-part industrial setups like these):\n{losers_txt}\n" if losers_txt else "")
                    + (f"@RicksClips3000 top viral hits:\n{ricks}\n" if ricks else "")
                    + (f"Trending YouTube English engineering/design Shorts:\n{trends}\n" if trends else "")
                )
        except Exception as exc:
            print(f"Warning: trending topic gather skipped ({exc})", flush=True)

    topic_line = f"Use this exact engineering/science paradox topic: {requested_topic}" if requested_topic else (
        "Pick ONE viral everyday-object engineering/geometry curiosity topic inspired by the live trending titles below AND strictly matching the proven formula of Akkii Clips' top performers ('Why Golf Balls Need Dents' & 'Why Tape Measures Are Curved').\n"
        "TOPIC SELECTION RULES:\n"
        "- MUST be an instantly recognizable everyday object with a counter-intuitive visible shape or detail viewers can picture in 1 second (examples of the archetype — DO NOT repeat past topics: escalator side brushes, round manhole covers, curved sofa/Pringles saddle geometry, train wheel cones, corrugated shipping containers, soda can domed bottoms, bridge expansion gaps, wine bottle punt dimples, tire tread channels, tiny holes in padlock bottoms, ribbed plastic bottles, airplane winglet tips).\n"
        "- NEVER pick abstract warnings or vague hardware jargon (bad examples: 'Straight Pipes are Dangerous', '3 Handles').\n"
        "- `yt_title` MUST be punchy and concise (<= 65 chars + `#Engineering #Shorts` or `#Shorts`) in the pattern: 'Why [Everyday Object] [Are/Have/Need] [Surprising Physical Feature] #Shorts'.\n"
        "- Make it 100% original (never copy another creator's script verbatim) and NOT in the Already used topics list."
    )

    err_note = ""
    for attempt in range(3):
        prompt = f"""You create 60-second animated engineering/science story Shorts in a high-retention 5-beat narrative style for our **2.5D Canvas engine** (Sunlit Ochre `#e9c46a` & Cobalt `#1d3557`).
{topic_line}
{signals_block}
Already used topics (DO NOT REPEAT): {json.dumps(past)}
{err_note}

Return ONLY ONE valid JSON object containing episode metadata (`script`, `sfx`, etc.) AND complete bespoke JavaScript module code (`shots_25d_js`) for `canvas25d/src/shots.js` that animates the EXACT physical subject and words spoken!

Available helpers inside `canvas25d/src/core.js` (imported via `import * as K from './core.js';` and `import {{ ctx, C, clamp, lerp, seg, eo, ei, eio, eob, rnd, Wd, wordAt, bigText }} from './core.js';`):
- Bright Sunlit Backgrounds (3-layer parallax + studio spotlights + warm floor/workbench at y~1080):
  - `K.bgWorkshop(parX, parY)`
  - `K.bgOutdoor(parX, parY, t)`
  - `K.bgLab(parX, parY)`
- Top explanatory ivory diagram card (fits cleanly at y=70..430, supports custom inline vector graphics via `drawGraphic`!):
  - `K.board({{ mode: 'diagram'|'compare'|'alert', title, sub, left, right, callout, pop, drawGraphic }})` (when providing `drawGraphic() {{ ... }}`, origin `(0,0)` is center of the white card: `x in [-410, 410]`, `y in [-45, 80]`)
- Magnifying Cutaway Lens (CRITICAL for self-explanatory close-ups of invisible physics — stresses, gaps, heat, friction, cross-sections!):
  - `K.lens(cx, cy, r, targetX, targetY, 'ZOOM TITLE', pop, (r) => {{ /* draw zoomed cross-section inside (0,0) */ }})`
- Expressive chibi engineers (`who: 'hero'|'skeptic'`):
  - `K.engineer({{ who, x, y: 1120, s: 0.95, face: 'neutral'|'determined'|'laugh'|'shock'|'worried'|'smug', armL, armR, talk: true|false, t }})`
  - Keep Hero near `x=185` and Skeptic near `x=895` so the center (`x=340..740`, `y=650..1080`) showcases the animated 2.5D physical mechanism!
- 2.5D perspective primitives & cel-shaded VFX (ALL take DIRECT SCREEN PIXEL coordinates! Center stage above workbench is `x=540, y=880`, range `x=360..720, y=540..1080`):
  - `K.box25(cx, cy, w, h, d, topCol, frontCol, sideCol, sideView=0.25)` — e.g. `K.box25(540, 860, 180, 420, 90, C.steel, C.cobalt, C.cobaltMid)`
  - `K.sphere25(cx, cy, r, col, hi)` — glossy cel-shaded sphere!
  - `K.pendulum25(pivX, pivY, len, angle, r, col)` — cable + swinging sphere!
  - `K.wheel25(cx, cy, rOuter, rInner, width, angle, facing, col, rimCol, flangeR)` — rotating cylinder/cone wheel!
  - `K.arrow25(x1, y1, x2, y2, col, label, lw)`
  - `K.tag(txt, x, y, tx, ty, sc, col)`
  - `K.heatGlow(x, y, power, t)`, `K.sparks(x, y, t, count, radius, col)`, `K.speedLines(cx, cy, strength, t)`, `K.sunGlow(...)`, `K.spotlight(...)`
  - `K.rr(x, y, w, h, r)`, `K.fillStroke(fill, lw, stroke)`
- Colors `C`: `C.ochre`, `C.cobalt`, `C.cobaltMid`, `C.chalk`, `C.cream`, `C.terra`, `C.terraDark`, `C.ink`, `C.teal`, `C.tealLight`, `C.red`, `C.redLight`, `C.gold`, `C.wood`, `C.steel`, `C.steelDark`.
- Word timing: `Wd('word', 0)` gives the exact start second of any word in `script`! Always guard monotonic shot cuts (e.g. `at: Math.max(prev + 1.5, Wd('word', 0) - 0.12)`). Never use hyphenated words in `Wd()` or `sfx`.

Story & High-Retention RicksClips Pacing Rules (WIN FRAME 0 — TARGET 60%+ STAYED TO WATCH!):
1. Script: 165-185 words (~45-51s at 218 WPM — ZERO filler so viewers finish & loop!), strict 5-beat tension:
   - Beat 1 (0-3.5s, 9-12 punchy opening words!): Start IN MEDIA RES with a bold challenge or visual shock ("Flatten that dimple and the whole bottle explodes...") — NEVER start with "Have you ever wondered...".
   - Beat 2 (3.5-14s): Skeptic tries the "obvious" smooth/flat version ("Just make it flat!").
   - Beat 3 (14-27s): Escalation & failure (`K.heatGlow`, `K.sparks`, stress cracks, `face: 'shock'`).
   - Beat 4 (27-38s): Re-hook & physics twist (`K.lens` zooming right into invisible stress/airflow/force vectors!).
   - Beat 5 (38-48s): Crisp mechanism payoff ending cleanly on the final punchline (NO CTAs).
2. Provide 11 to 14 distinct rapid-cut visual shots in `shots_25d_js` (~2.6-4.2s per shot, ~15 cuts/min!). Start shot 1 at `at: 0` and lock every cut to a spoken keyword via `Math.max(prev + 1.4, Wd('word', 0) - 0.13)`.
3. CRITICAL FRAME-0 HOOK RULE (FOR MUTE FEED SCROLLERS — NO FADE/POP-IN ON SHOT 1!):
   - On Shot 1 (`s1`, `at: 0`), draw `K.board({{ mode: 'compare'|'alert', title: '<4-6 WORDS>', left, right, callout, pop: 1 }})`, center prop, `K.arrow25`, and `K.tag` ALL at **100% scale from `lt = 0`** (NEVER use `seg(lt, 0, 0.3)` or `pop < 1` on Shot 1 — `t = 0.00s` is what decides Stayed-to-Watch!), and animate motion immediately from `lt = 0`.
4. EVERY single shot MUST set `bg: 'workshop'|'outdoor'|'lab'` (optionally `cam: [cx, cy]`) AND draw:
   a) `K.board({{ mode, title, sub, callout, pop }})` (include `sub` OR `left`+`right` OR rich `drawGraphic` — NEVER omit `K.board` or leave it empty!)
   b) BOTH or one `K.engineer(...)` beside the workbench (`x=185` / `x=895`, `y=1120`)
   c) A large unmistakable 2.5D subject RIGHT AT SCREEN CENTER (`cx=540, cy=780..1040`, width `~300..460px`) built from `K.box25` / `K.sphere25` / `K.pendulum25` / `K.wheel25` / custom `ctx` shapes + animated force arrows/tags synced to `lt` and `t`!
   d) At least 2 `K.lens(...)` magnifying zoom cutaways showing internal physics clearly!
   e) Remember `K.tag(txt, x, y, targetX, targetY, sc, col)`: always pass valid canvas coords `targetX, targetY` (e.g. `540, 880`) AND `sc`!
5. Captions render automatically at `y=1354` (70.5% height) — keep all characters, diagrams, and props above `y=1200`!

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

        model, text = call_gemini(prompt, api_key)
        try:
            ep, shots_js = validate_episode(extract_json(text))
            prev_shots = SHOTS_25D_FILE.read_text(encoding="utf-8") if SHOTS_25D_FILE.exists() else ""
            SHOTS_25D_FILE.write_text(shots_js + "\n", encoding="utf-8")
            ok, v_err = verify_25d_js()
            if not ok:
                if prev_shots:
                    SHOTS_25D_FILE.write_text(prev_shots, encoding="utf-8")
                raise ValueError(f"shots_25d_js verification failed:\n{v_err[:1000]}")

            ep_dir = ROOT / "src" / "films" / "episode"
            ep_dir.mkdir(parents=True, exist_ok=True)
            out_path = ep_dir / "episode.json"
            out_path.write_text(json.dumps(ep, indent=2, ensure_ascii=False), encoding="utf-8")
            (ep_dir / "script.txt").write_text(ep["script"], encoding="utf-8")
            print(f"Generated 2.5D episode '{ep['title']}' ({len(ep['script'].split())} words) via {model}", flush=True)
            return out_path
        except Exception as exc:
            err_note = f"\nPrevious attempt failed validation: {exc}. Fix this carefully."
            print(f"Attempt {attempt + 1} rejected: {exc}", flush=True)

    raise RuntimeError("Failed to generate valid 2.5D episode after 3 attempts")


if __name__ == "__main__":
    import sys
    generate_episode(" ".join(sys.argv[1:]).strip())
