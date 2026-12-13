"""Generate a Google Flow (9:16) scene prompt pack + 45-50s @RicksClips3000 narration script.

Uses live trending signals + GEMINI_API_KEY when available, or curated high-performing
everyday engineering archetypes when run offline without GEMINI_API_KEY.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FLOW_ROOT = ROOT / "flow"
HISTORY_FILE = ROOT / "history.json"

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

CURATED_PACKS = {
    "why-manhole-covers-are-round": {
        "slug": "why-manhole-covers-are-round",
        "title": "Why Manhole Covers Are Round",
        "yt_title": "Why Manhole Covers Are Round 🕳️ #Engineering #Shorts",
        "yt_description": "Make a manhole cover square instead of round and one slip drops 100 pounds of iron straight into the tunnel. Here is the simple geometry saving cities every day. #Engineering #Physics #Shorts",
        "yt_tags": ["Shorts", "Engineering", "Physics", "ScienceFacts", "HowItWorks"],
        "voice": "am_puck",
        "speed": 1.18,
        "music_mode": "marimba",
        "music_bpm": 116,
        "script": (
            "Drop a square manhole cover sideways and it plunges straight onto workers below. "
            "For decades, builders assumed four straight corners were cheaper and easier to stack on street grids. "
            "So crews poured heavy square frames across early avenues. "
            "Wait until a pry bar slipped on Tuesday morning. "
            "Tilt a square plate diagonally and its narrow side fits clean through its wider diagonal gap! "
            "One wobble drops a hundred pounds of solid cast iron ten feet down onto concrete pipes. "
            "Even worse, sharp corners concentrated truck tire impacts until edges chipped and cracked apart. "
            "So engineers locked in one unbreakable rule of pure geometry. "
            "Measure a circle across any angle you pick, and the width stays identical every single millimeter. "
            "Because no orientation shrinks below the opening, a round lid physically cannot fall down its own hole. "
            "Plus crews simply roll heavy iron lids across pavement like giant coins instead of lifting. "
            "A single curve solved gravity, cracks, and geometry forever."
        ),
        "sfx": [
            ["boom.wav", "plunges"],
            ["hammer_hit.wav", "slipped"],
            ["whoosh.wav", "geometry"],
            ["ding.wav", "circle"],
        ],
        "scenes": [
            {
                "idx": 1,
                "label": "Hook: Square cover danger drop",
                "duration_s": 5.5,
                "prompt": "Vertical 9:16 3D stylized Pixar-meets-blueprint animation, bright sunlit morning city street, dramatic close-up of a heavy square cast-iron manhole cover tilting diagonally over an open street shaft about to slip inward, high-contrast rim light, kinetic handheld camera push-in, crisp dark outlines, vibrant warm ochre and cobalt palette, no text",
            },
            {
                "idx": 2,
                "label": "Setup: Square stacking myth",
                "duration_s": 6.5,
                "prompt": "Vertical 9:16 3D stylized animation, sunny engineering workshop, neat stacks of square iron street covers gleaming under warm sunlight, two stylized workers measuring corners with brass calipers, smooth orbiting camera move, crisp colors, no text",
            },
            {
                "idx": 3,
                "label": "Escalation: Diagonal pry bar slip",
                "duration_s": 7.5,
                "prompt": "Vertical 9:16 3D stylized animation, sunlit street construction zone, a steel crowbar prying up a square manhole cover, slow-motion tilt showing the square edge rotating diagonally narrower than the square frame opening, tense handheld camera jitter, no text",
            },
            {
                "idx": 4,
                "label": "Failure: Heavy iron crash & chipped corners",
                "duration_s": 8.0,
                "prompt": "Vertical 9:16 3D stylized animation, dramatic vertical angle looking down an underground concrete utility tunnel as a heavy square iron lid clatters down, bright dust puffs and cracked glowing red corner fracture on pavement above, snappy whip-pan cut, no text",
            },
            {
                "idx": 5,
                "label": "Twist: Pure circle geometry reveal",
                "duration_s": 8.0,
                "prompt": "Vertical 9:16 3D stylized animation, bright airy science studio, glowing golden round manhole cover levitating above a matching circular iron rim, rotating 360 degrees with luminous teal laser calipers confirming constant width at every angle, smooth push-in zoom, no text",
            },
            {
                "idx": 6,
                "label": "Payoff: Effortless rolling & snap lock",
                "duration_s": 7.5,
                "prompt": "Vertical 9:16 3D stylized animation, golden hour sunlit city avenue, cheerful worker effortlessly rolling a round iron manhole cover upright like a giant coin across smooth asphalt before dropping it cleanly onto its rim with a satisfying lock, warm sunlit glow, no text",
            },
        ],
    },
    "why-escalators-have-side-brushes": {
        "slug": "why-escalators-have-side-brushes",
        "title": "Why Escalators Have Side Brushes",
        "yt_title": "Why Escalators Have Side Brushes 🪜 #Engineering #Shorts",
        "yt_description": "Think those stiff bristles along an escalator are for polishing your sneakers? Step close without them and steel teeth pull laces straight inside. #Engineering #Physics #Shorts",
        "yt_tags": ["Shorts", "Engineering", "Physics", "Safety", "HowItWorks"],
        "voice": "am_puck",
        "speed": 1.18,
        "music_mode": "marimba",
        "music_bpm": 116,
        "script": (
            "Use those escalator brushes to shine your shoes and you trigger the exact trap they stop. "
            "Millions assume mall owners mounted soft bristles just to sweep dust off sneakers for free. "
            "So builders once ran bare smooth metal skirts beside moving staircase steps. "
            "Watch what happens when one untied shoelace drifts toward that hairline edge. "
            "Because steps move while outer metal panels stay frozen, any narrow gap works like spinning scissors! "
            "Rubber soles or loose fabric catch tight and drag straight down into crushing steel gears below. "
            "A fraction of an inch was enough to ruin shoes and snap escalators in seconds. "
            "So safety engineers borrowed a sneaky trick straight from human psychology. "
            "Instead of adding bulky steel guards, they bolted stiff nylon bristles right above the gap. "
            "Wait until your sneaker barely grazes those prickly bristles. "
            "Your reflex pulls your foot safely toward the center before steel can touch it. "
            "Those brushes never clean your shoes—they protect you."
        ),
        "sfx": [
            ["whoosh.wav", "trap"],
            ["hammer_hit.wav", "scissors"],
            ["pop.wav", "psychology"],
            ["ding.wav", "protect"],
        ],
        "scenes": [
            {
                "idx": 1,
                "label": "Hook: Sneaker touching escalator brushes",
                "duration_s": 5.5,
                "prompt": "Vertical 9:16 3D stylized Pixar-meets-blueprint animation, bright modern sunlit shopping atrium, tight low-angle close-up of a crisp sneaker pressing right against stiff black nylon escalator skirt brushes while steel stairs glide upward, subtle handheld motion, no text",
            },
            {
                "idx": 2,
                "label": "Setup: Bare gap danger demo",
                "duration_s": 6.5,
                "prompt": "Vertical 9:16 3D stylized animation, clean bright escalator staircase with no side brushes showing a thin dark metallic gap between moving ribbed metal steps and the stationary steel side wall, crisp cobalt and warm ochre lighting, slow push-in, no text",
            },
            {
                "idx": 3,
                "label": "Escalation: Shoelace drifting toward seam",
                "duration_s": 7.5,
                "prompt": "Vertical 9:16 3D stylized animation, dramatic close-up of a vibrant red shoelace sliding dangerously close to the moving metal gap on a bare escalator edge, glowing amber danger pulse around the seam, tense tracking camera, no text",
            },
            {
                "idx": 4,
                "label": "Failure: Cutaway mechanical steel gears",
                "duration_s": 7.5,
                "prompt": "Vertical 9:16 3D stylized X-ray cutaway animation showing heavy interlocking steel drive gears and chains rotating swiftly directly underneath the moving escalator steps with sparks flashing inside, fast dynamic camera move, no text",
            },
            {
                "idx": 5,
                "label": "Twist: Stiff nylon bristle deflector installed",
                "duration_s": 8.0,
                "prompt": "Vertical 9:16 3D stylized animation, bright engineering workshop reveal of a thick row of stiff angled nylon safety brushes snapping cleanly along the escalator steel rail right over the gap, glossy cobalt and gold highlights, smooth camera arc, no text",
            },
            {
                "idx": 6,
                "label": "Payoff: Foot naturally nudged to safety center",
                "duration_s": 8.0,
                "prompt": "Vertical 9:16 3D stylized animation, bright airy mall escalator view from front-above showing sneakers brushing lightly against the side bristles and gliding smoothly back to the safe center yellow-lined zone of the step, warm upbeat daylight, no text",
            },
        ],
    },
}


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:64] or "flow-short"


def generate_pack_with_gemini(topic: str) -> dict:
    from generate_episode import VALID_SFX, call_gemini, extract_json

    api_key = os.environ.get("GEMINI_API_KEY", "").lstrip("\ufeff").strip()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY")

    history = json.loads(HISTORY_FILE.read_text(encoding="utf-8")) if HISTORY_FILE.exists() else {"topics": [], "uploads": []}
    past = list({*history.get("topics", []), *[u.get("title", "") for u in history.get("uploads", []) if u.get("title")]})

    signals_block = ""
    if not topic:
        try:
            from trending_topics import gather_topic_signals
            sig = gather_topic_signals()
            ricks = "\n".join(f"- [{r['views']:,} views] {r['title']}" for r in sig.get("ricks_clips", [])[:8])
            trends = "\n".join(f"- [{r['views']:,} views] {r['title']} ({r['channel']})" for r in sig.get("trending", [])[:10])
            winners = "\n".join(f"- [WINNER {r['views']:,} views] {r['title']}" for r in sig.get("channel_winners", []) if r["views"] >= 400)
            signals_block = (
                "\nSIGNALS:\n"
                + (f"Channel Top Performers (emulate this iconic everyday-object mystery style):\n{winners}\n" if winners else "")
                + (f"@RicksClips3000 hits:\n{ricks}\n" if ricks else "")
                + (f"Trending English engineering Shorts:\n{trends}\n" if trends else "")
            )
        except Exception:
            pass

    topic_rule = f"Use this exact topic: {topic}" if topic else (
        "Pick ONE viral everyday-object engineering/geometry curiosity topic matching "
        "'Why Golf Balls Need Dents' & 'Why Tape Measures Are Curved', and NOT in Already used topics."
    )

    prompt = f"""Create a 45-50s YouTube Short episode + 6 copy-paste Google Flow (Veo) vertical 9:16 prompts.
{topic_rule}
{signals_block}
Already used topics (DO NOT REPEAT): {json.dumps(past)}

Script Rules (strict @RicksClips3000 5-beat pacing):
- 165-185 words spoken cleanly at ~215 WPM (~45-50s), ZERO CTAs.
- Beat 1 (0-3.5s): start IN MEDIA RES with a bold physical danger or counter-intuitive claim.
- Beats 2-5: Myth/shortcut -> Dramatic failure -> Re-hook geometry/physics twist -> Clean payoff.
- `yt_title` <= 65 chars + `#Engineering #Shorts` or `#Shorts`.

Google Flow Scene Prompt Rules (6 scenes totaling ~46s):
- Every prompt starts with: "Vertical 9:16 3D stylized Pixar-meets-blueprint animation, bright sunlit lighting, ..."
- Keep a unified warm ochre & cobalt engineering palette, clear focal object, dynamic camera motion, and end EVERY prompt with ", no text".

Return ONLY JSON:
{{
  "slug": "kebab-case-slug",
  "title": "Short Title",
  "yt_title": "Why X Are Y #Engineering #Shorts",
  "yt_description": "2 sentences + #Engineering #Physics #Shorts",
  "yt_tags": ["Shorts", "Engineering", "Physics", "ScienceFacts"],
  "voice": "am_puck",
  "speed": 1.18,
  "music_mode": "marimba",
  "music_bpm": 116,
  "script": "165-185 word script...",
  "sfx": [["hammer_hit.wav", "simpleWord"], ["whoosh.wav", "laterWord"], ["ding.wav", "payoffWord"]],
  "scenes": [
    {{"idx": 1, "label": "Hook: ...", "duration_s": 5.5, "prompt": "Vertical 9:16 ... , no text"}}
  ]
}}"""

    _, text = call_gemini(prompt, api_key)
    pack = extract_json(text)
    words = (pack.get("script") or "").split()
    if not (145 <= len(words) <= 215):
        raise ValueError(f"Script word count {len(words)} outside 145-215 range")
    script_norm = {re.sub(r"[^\w']", "", w).lower() for w in words}
    pack["sfx"] = [
        [ev[0], ev[1], 0.04, -3, None, 0.08]
        for ev in pack.get("sfx", [])[:5]
        if isinstance(ev, list) and len(ev) >= 2 and ev[0] in VALID_SFX and re.sub(r"[^\w']", "", str(ev[1])).lower() in script_norm
    ]
    yt_title = (pack.get("yt_title") or pack.get("title") or "Engineering Secret").strip()
    if "#shorts" not in yt_title.lower():
        yt_title = yt_title[:92].rstrip() + " #Shorts"
    pack["yt_title"] = yt_title[:100]
    pack["slug"] = slugify(pack.get("slug") or pack.get("title") or "flow-short")
    return pack


def normalize_sfx(sfx: list) -> list:
    out = []
    for ev in sfx or []:
        if isinstance(ev, list) and len(ev) >= 6:
            out.append(ev)
        elif isinstance(ev, list) and len(ev) >= 2:
            out.append([ev[0], ev[1], 0.04, -3, None, 0.08])
    return out


def save_pack(pack: dict) -> Path:
    slug = slugify(pack["slug"])
    pack["slug"] = slug
    pack["sfx"] = normalize_sfx(pack.get("sfx", []))
    out_dir = FLOW_ROOT / slug
    clips_dir = out_dir / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "pack.json").write_text(json.dumps(pack, indent=2, ensure_ascii=False), encoding="utf-8")

    md = [
        f"# Google Flow Prompt Pack: {pack['title']}",
        "",
        f"- **YouTube Title:** `{pack['yt_title']}`",
        f"- **Target Length:** ~{sum(float(s.get('duration_s', 7.5)) for s in pack['scenes']):.0f}s ({len(pack['script'].split())} spoken words)",
        f"- **Settings in Google Flow:** Aspect Ratio **9:16 (Portrait)** · Model **Veo 3.1 Fast / Quality**",
        f"- **Drop Downloaded Clips Here:** `{clips_dir}` as `01.mp4`, `02.mp4`, ...",
        "",
        "## Narration Script (Auto-Spoken by Kokoro `am_puck`)",
        f"> {pack['script']}",
        "",
        "## Scene Prompts (Copy & Paste into Google Flow)",
    ]
    for s in pack["scenes"]:
        idx = int(s["idx"])
        md.extend([
            f"### {idx:02d}. {s['label']} (~{s['duration_s']}s) -> save as `{idx:02d}.mp4`",
            "```text",
            s["prompt"],
            "```",
            "",
        ])
    md.extend([
        "## Next Step After Downloading Clips",
        "```powershell",
        f"python scripts/build_flow_short.py flow/{slug}",
        f"# Or build + upload directly:",
        f"python scripts/build_flow_short.py flow/{slug} --upload --privacy public",
        "```",
    ])
    (out_dir / "PROMPTS.md").write_text("\n".join(md), encoding="utf-8")
    return out_dir


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", default="", help="Topic title or leave blank to auto-pick")
    ap.add_argument("--preset", choices=sorted(CURATED_PACKS), default="", help="Use an offline curated prompt pack")
    ap.add_argument("--from-json", default="", help="Load pack JSON from file")
    args = ap.parse_args()

    if args.from_json:
        pack = json.loads(Path(args.from_json).read_text(encoding="utf-8-sig"))
    elif args.preset:
        pack = CURATED_PACKS[args.preset]
    elif os.environ.get("GEMINI_API_KEY", "").strip():
        pack = generate_pack_with_gemini(args.topic.strip())
    else:
        req = args.topic.strip().lower()
        match = next(
            (v for k, v in CURATED_PACKS.items() if req and (req in k or req in v["title"].lower())),
            CURATED_PACKS["why-manhole-covers-are-round"],
        )
        if req and req not in match["title"].lower() and req not in match["slug"]:
            print("Note: GEMINI_API_KEY not set locally; using closest curated pack. Set GEMINI_API_KEY for custom Gemini topics.", flush=True)
        pack = match

    out_dir = save_pack(pack)
    print(f"Saved Google Flow prompt pack: {out_dir}", flush=True)
    print(f"Open prompts: {out_dir / 'PROMPTS.md'}", flush=True)
    print(f"Drop clips into: {out_dir / 'clips'}", flush=True)


if __name__ == "__main__":
    main()
