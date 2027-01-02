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
2. Schedule `powershell -ExecutionPolicy Bypass -File scripts\run_local_daily.ps1` once a day in Windows Task Scheduler (e.g., 4:30 PM IST -> schedules YouTube `publishAt` for 8:30 PM IST).

### Option B: Cloud Queue (`ubuntu-latest` GitHub Actions)
1. Batch-render episodes locally into `queue/<slug>/` (`renders/*.mp4` + `script.json`) and push to a new private GitHub repo.
2. Add GitHub Secrets: `YT_CLIENT_SECRET_JSON`, `YT_TOKEN_JSON` (contents of `channel2_token.json`), and `GEMINI_API_KEY`.
3. `.github/workflows/daily-short.yml` runs daily at `11:00 UTC` (4:30 PM IST) and schedules 1 Short/day for `15:00 UTC` (8:30 PM IST).

## 3. Pre-loaded Ready-to-Upload Episodes in `queue/`
- `queue/01-why-golf-balls-need-dents/`
- `queue/02-why-airplane-windows-have-a-tiny-hole/` (copy once `Window v2` finishes)

<!-- DASHBOARD_START -->
## Live Upload Report (Auto-Updated)

- **Channel:** Akkii Clips
- **Total Uploaded (YouTube):** 28
- **Total Cross-Posted (Instagram Reels):** 0
- **Total Runs Logged:** 28
- **Last Updated:** 2027-01-02 23:11:08 IST

| Date (IST) | Title | Status | YouTube | Instagram |
|---|---|---|---|---|
| 2027-01-02 23:11:06 IST | The Tiny Flap That Defied Physics #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/kFg9Ef4c5Jc) | - |
| 2027-01-02 19:54:27 IST | The Tiny Hump That Saved Zippers #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/CjKsAyp1wuM) | - |
| 2027-01-02 00:38:05 IST | The Bridge That Needed To Breathe #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/1WlB0zRN2hE) | - |
| 2027-01-01 21:11:25 IST | The Clamshell That Steers Ships #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/aUF90ghYT9Y) | - |
| 2026-12-31 21:17:19 IST | The Fire Nozzle That Used Mist #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/COxuh6B97Ho) | - |
| 2026-12-31 16:50:44 IST | Why Silent Rooms Have Spikes #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/GWGXBLaIH0w) | - |
| 2026-12-31 00:02:55 IST | Why Planes Have Tiny Needles #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/gvuxq_BzpG8) | - |
| 2026-12-30 00:26:42 IST | Why Overhead Wires Zig Zag #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/YlRXIzAE8IU) | - |
| 2026-12-29 03:19:35 IST | The Wasp Waist Aviation Secret #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/1H_5862Nx_8) | - |
| 2026-12-26 22:42:08 IST | Why He Layered The Steel #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/RxPwyZWe61w) | - |
| 2026-12-25 23:34:21 IST | Why Train Wheels Are Cones #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/gR5ZhVi-rrY) | - |
| 2026-12-24 23:33:08 IST | Why Ships Have Giant Noses #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/1Wuyyr7UIl0) | - |
| 2026-12-23 23:45:46 IST | The Tool That Saved Firefighting #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/v1iyOsueFMA) | - |
| 2026-12-22 23:58:32 IST | Fresnel Lighthouse Lens Secret #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/H-zw_NiZrVE) | - |
| 2026-12-22 02:04:14 IST | The Curved Wrench That Saved Trains #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/OoLAnFRcCv8) | - |
| 2026-12-20 22:00:02 IST | The Sand Barrels That Save Lives #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/qPUlRY5LyRg) | - |
| 2026-12-17 23:08:14 IST | Why Tennis Balls Need Fuzz #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/xPMi1cmvPQ8) | - |
| 2026-12-16 11:07:30 IST | Why Pringles Are Saddle Shaped #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/Nq6UIvLAG2c) | - |
| 2026-12-16 03:01:50 IST | Why Roller Coaster Loops Are Teardrops #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/Ct2-vth4wlE) | - |
| 2026-12-13 08:32:42 IST | Why Shipping Containers Are Ribbed #Shorts #Engineering | uploaded | [Watch Short](https://youtube.com/shorts/0SosmMmh4gA) | - |
| 2026-12-12 09:50:22 IST | Why Wine Bottles Need Dents #Shorts #Engineering | uploaded | [Watch Short](https://youtube.com/shorts/PsRyOMKbfzo) | - |
| 2026-12-11 10:01:57 IST | Why Soda Cans Have Domed Bottoms #Engineering #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/gxlcTcXcJQo) | - |
| 2026-12-10 07:07:50 IST | Why Straight Pipes are Dangerous 🏗️ #Engineering #Physics | uploaded | [Watch Short](https://youtube.com/shorts/6jWK2g67db4) | - |
| 2026-12-09 00:57:35 IST | Why This Gas Can Has 3 Handles ⛽️ #Engineering | uploaded | [Watch Short](https://youtube.com/shorts/JIb5k1h58bE) | - |
| 2026-12-09 00:57:34 IST | Why Gas Pumps Stop Automatically ⛽️ #Engineering #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/z5l6F_w0QgI) | - |
| 2026-12-07 18:17:31 IST | Why Tape Measures Are Curved 📏 #Engineering #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/_wSkm64J-6M) | - |
| 2026-12-05 23:07:39 IST | Why Airplane Windows Have a Tiny Hole #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/Tey90HvF0e8) | - |
| 2026-12-05 23:00:17 IST | Why Golf Balls Need Dents #Shorts | uploaded | [Watch Short](https://youtube.com/shorts/eEj591C3P7A) | - |
<!-- DASHBOARD_END -->
