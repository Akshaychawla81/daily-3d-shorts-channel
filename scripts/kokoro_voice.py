"""Generate $0 local narration from src/films/<name>/script.txt using Kokoro-82M,
auto-downloading model files (~340 MB) into ~/.faceless-shorts/kokoro if missing."""
import argparse
import os
import re
import subprocess
import urllib.request
from pathlib import Path
import numpy as np
from scipy.io import wavfile

HOME = Path(os.environ.get("FACELESS_HOME", Path.home() / ".faceless-shorts"))
KDIR = HOME / "kokoro"
FILES = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}
SR = 24000


def ensure_models():
    KDIR.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        p = KDIR / name
        if p.exists() and p.stat().st_size > 1_000_000:
            continue
        print(f"downloading {name} (once)...", flush=True)
        tmp = p.with_suffix(".part")
        urllib.request.urlretrieve(url, tmp)
        tmp.rename(p)


def trim(x: np.ndarray, thr: float = 0.008) -> np.ndarray:
    idx = np.where(np.abs(x) > thr)[0]
    if not len(idx):
        return x
    a = max(0, idx[0] - int(0.01 * SR))
    b = min(len(x), idx[-1] + int(0.03 * SR))
    return x[a:b]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--film", default="episode")
    ap.add_argument("--voice", default="am_puck")
    ap.add_argument("--speed", type=float, default=1.18)
    ap.add_argument("--gap", type=float, default=0.08)
    ap.add_argument("--download", action="store_true", help="Only fetch Kokoro model files")
    a = ap.parse_args()

    ensure_models()
    if a.download:
        print(f"Kokoro models ready at {KDIR}")
        return

    from kokoro_onnx import Kokoro

    root = Path(__file__).resolve().parent.parent
    script_p = root / "src" / "films" / a.film / "script.txt"
    pub = root / "public" / a.film
    pub.mkdir(parents=True, exist_ok=True)

    text = script_p.read_text(encoding="utf-8").strip().replace("—", ", ")
    sentences = [s.strip() for s in re.split(r"(?<=[.?!])\s+", text) if s.strip()]

    k = Kokoro(str(KDIR / "kokoro-v1.0.onnx"), str(KDIR / "voices-v1.0.bin"))
    lang = "en-gb" if a.voice.startswith("b") else "en-us"

    parts = []
    gap_arr = np.zeros(int(a.gap * SR), dtype=np.float64)
    for i, sent in enumerate(sentences):
        wav, _ = k.create(sent, voice=a.voice, speed=a.speed, lang=lang)
        parts.append(trim(np.asarray(wav, dtype=np.float64)))
        if i < len(sentences) - 1:
            parts.append(gap_arr)

    parts.append(np.zeros(int(0.45 * SR), dtype=np.float64))
    y = np.concatenate(parts)
    y = y / (np.abs(y).max() + 1e-9) * 0.9

    tmp_wav = pub / "voice_24k.wav"
    out_wav = pub / "voice.wav"
    wavfile.write(tmp_wav, SR, (y * 32767).astype(np.int16))
    subprocess.run(["ffmpeg", "-y", "-i", str(tmp_wav), "-ac", "1", "-ar", "44100", str(out_wav)], check=True, capture_output=True)
    tmp_wav.unlink(missing_ok=True)
    dur = len(y) / SR
    wc = len(text.split())
    print(f"{a.film}: {out_wav} ({dur:.2f}s, {wc} words, ~{wc / max(1.0, dur - 0.45) * 60:.0f} WPM)")


if __name__ == "__main__":
    main()
