# Daily 3D Shorts Automation (`@RicksClips3000`-style 5-Beat Engineering Channel)

Automated daily 60–65 s animated Shorts pipeline built on **Remotion 4 + three.js**, **Kokoro-82M** (\$0 local voice), **Whisper** word timings, and **YouTube Data API v3**.

- **Original identity (`PILES.md`):** Stylized chibi-engineers (`headShape: 'chibi'`), Sunlit Ochre & Cobalt palette, `Inter Black` 1-word captions (`y=70.5%`, `-0.13s` lead), rhythmic marimba/synth beds (`-14.1 LUFS`).
- **Keep rules:** `60–65s`, `0.0s` in-media-res hook, 5-beat story arc, `~215–225 WPM`, continuous camera drift/flights, 8-frame cross-dissolves, `0` CTAs.

## 1. Authorize Your New YouTube Channel (One-Time)

Reuse your existing **In production** Google Cloud app (`client_secret.json` in `C:\Users\Dell\faceless-shorts\`), and save a separate token for this new channel:

```powershell
& "$env:USERPROFILE\.faceless-shorts\venv\Scripts\python.exe" upload_to_youtube.py --auth-only
```

In the browser sign-in prompt, **select your new YouTube channel**. It saves `C:\Users\Dell\faceless-shorts\channel2_token.json` without affecting PopZap Science's `token.json`.

## 2. Two Ways to Run Daily Automation

### Option A: Local GPU Daily Task *(Recommended for full `--quality 1` 3D motion blur)*
1. Create `.env` in this folder with `GEMINI_API_KEY=your_key`.
2. Schedule `powershell -ExecutionPolicy Bypass -File scripts\run_local_daily.ps1` once a day in Windows Task Scheduler (e.g., 2:30 PM IST -> schedules YouTube `publishAt` for 6:30 PM IST).

### Option B: Cloud Queue (`ubuntu-latest` GitHub Actions)
1. Batch-render episodes locally into `queue/<slug>/` (`renders/*.mp4` + `script.json`) and push to a new private GitHub repo.
2. Add GitHub Secrets: `YT_CLIENT_SECRET_JSON`, `YT_TOKEN_JSON` (contents of `channel2_token.json`), and `GEMINI_API_KEY`.
3. `.github/workflows/daily-short.yml` runs daily at `09:00 UTC` (2:30 PM IST) and schedules 1 Short/day for `13:00 UTC` (6:30 PM IST).

## 3. Pre-loaded Ready-to-Upload Episodes in `queue/`
- `queue/01-why-golf-balls-need-dents/`
- `queue/02-why-airplane-windows-have-a-tiny-hole/` (copy once `Window v2` finishes)

<!-- DASHBOARD_START -->
## Live Upload Report (Auto-Updated)

- **Channel:** Daily 3D Science
- **Total Uploaded:** 0
- **Total Runs Logged:** 0
- **Last Updated:** 2026-12-05 22:36:59 IST

| Date (IST) | Title | Status | Link |
|---|---|---|---|
<!-- DASHBOARD_END -->
