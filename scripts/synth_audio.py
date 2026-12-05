"""Generate $0 original instrumental music bed and clean SFX WAVs for EpisodeSpec."""
import argparse
import json
import subprocess
from pathlib import Path
import numpy as np
from scipy.io import wavfile

SR = 44100


def write_wav(path: Path, x: np.ndarray):
    path.parent.mkdir(parents=True, exist_ok=True)
    x = x / (np.abs(x).max() + 1e-9) * 0.9
    wavfile.write(path, SR, (x * 32767).astype(np.int16))


def synth_bed(dur_s: float, bpm: float, root_hz: float, mode: str) -> np.ndarray:
    n = int(dur_s * SR)
    t = np.arange(n) / SR
    y = np.zeros(n, dtype=np.float64)
    beat_s = 60.0 / bpm
    step_s = beat_s / 2.0
    if mode == "marimba":
        prog = [0, 3, 7, 10, 7, 3, 5, 10]
        bass_prog = [0, 0, -5, -5, -7, -7, -2, -2]
    else:
        prog = [0, 7, 10, 12, 10, 7, 5, 3]
        bass_prog = [0, 0, -4, -4, -7, -7, -5, -5]

    total_steps = int(dur_s / step_s) + 1
    for i in range(total_steps):
        i0 = int(i * step_s * SR)
        if i0 >= n:
            break
        semi = prog[i % len(prog)] + (12 if (i % 16 in (4, 12)) else 0)
        f = root_hz * (2.0 ** (semi / 12.0))
        seg_len = min(int(0.32 * SR), n - i0)
        tt = np.arange(seg_len) / SR
        env = np.exp(-tt * 14.0) * (1.0 - np.exp(-tt * 350.0))
        tone = 0.75 * np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * 2 * f * tt)
        y[i0 : i0 + seg_len] += tone * env * (0.38 if i % 2 == 0 else 0.24)

        if i % 2 == 0:
            bsemi = bass_prog[(i // 2) % len(bass_prog)]
            bf = (root_hz * 0.5) * (2.0 ** (bsemi / 12.0))
            blen = min(int(0.45 * SR), n - i0)
            bt = np.arange(blen) / SR
            benv = np.exp(-bt * 6.5) * (1.0 - np.exp(-bt * 180.0))
            btone = 0.8 * np.sin(2 * np.pi * bf * bt) + 0.2 * np.tanh(1.5 * np.sin(2 * np.pi * bf * bt))
            y[i0 : i0 + blen] += btone * benv * 0.45

        if i % 2 == 1:
            tlen = min(int(0.05 * SR), n - i0)
            rng = np.random.default_rng(100 + i)
            nt = np.arange(tlen) / SR
            y[i0 : i0 + tlen] += rng.standard_normal(tlen) * np.exp(-nt * 85.0) * 0.05

    y += 0.14 * np.sin(2 * np.pi * root_hz * 0.5 * t) + 0.08 * np.sin(2 * np.pi * root_hz * 0.75 * t)
    return y


def synth_sfx(root: Path):
    rng = np.random.default_rng(42)
    t = np.arange(int(0.35 * SR)) / SR
    write_wav(root / "hammer_hit.wav", np.sin(2 * np.pi * (160 * np.exp(-t * 18) + 55) * t) * np.exp(-t * 16) + rng.standard_normal(len(t)) * np.exp(-t * 95) * 0.45)

    t = np.arange(int(0.38 * SR)) / SR
    env = np.exp(-((t - 0.16) / 0.065) ** 2)
    k = np.ones(18) / 18.0
    write_wav(root / "whoosh.wav", np.convolve(rng.standard_normal(len(t)), k, mode="same") * env)

    t = np.arange(int(0.16 * SR)) / SR
    write_wav(root / "pop.wav", np.sin(2 * np.pi * np.cumsum(320 + 540 * np.exp(-t * 45)) / SR) * np.exp(-t * 28))

    t = np.arange(int(0.55 * SR)) / SR
    write_wav(root / "ding.wav", (0.65 * np.sin(2 * np.pi * 1046.5 * t) + 0.35 * np.sin(2 * np.pi * 1567.98 * t)) * np.exp(-t * 7.5) * (1 - np.exp(-t * 500)))

    t = np.arange(int(0.50 * SR)) / SR
    write_wav(root / "boom.wav", np.sin(2 * np.pi * (95 * np.exp(-t * 10) + 38) * t) * np.exp(-t * 7.5))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--film", default="episode")
    a = ap.parse_args()
    proj = Path(__file__).resolve().parent.parent
    ep_p = proj / "src" / "films" / a.film / "episode.json"
    ep = json.loads(ep_p.read_text(encoding="utf-8")) if ep_p.exists() else {}
    mode = ep.get("music_mode", "marimba")
    bpm = float(ep.get("music_bpm", 116))
    hz = 220.0 if mode == "marimba" else 196.0

    pub = proj / "public" / a.film
    wav_p = pub / "music_tmp.wav"
    mp3_p = pub / "music.mp3"
    write_wav(wav_p, synth_bed(80.0, bpm, hz, mode))
    subprocess.run(["ffmpeg", "-y", "-i", str(wav_p), "-b:a", "192k", str(mp3_p)], check=True, capture_output=True)
    wav_p.unlink(missing_ok=True)
    synth_sfx(pub / "sfx")
    print(f"wrote {mp3_p} ({mode} {bpm} BPM) + sfx/")


if __name__ == "__main__":
    main()
