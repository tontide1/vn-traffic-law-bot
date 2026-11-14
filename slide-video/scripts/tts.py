"""Sinh lời bình cho 24 slide bằng VieNeu-TTS, rồi ghi lại độ dài thật vào
src/data/audio.json.

Chạy: ~/coding/VieNeu-TTS/.venv/bin/python scripts/tts.py [--voice "Hải Đăng"] [--force]
Bỏ qua slide đã có tệp, nên chạy lại chỉ sinh phần thiếu.
"""

import argparse
import json
import wave
from pathlib import Path

from vieneu import Vieneu

ROOT = Path(__file__).resolve().parent.parent
AUDIO_DIR = ROOT / "public" / "audio"
NARRATION = ROOT / "src" / "data" / "narration.json"
DURATIONS = ROOT / "src" / "data" / "audio.json"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--voice", default="Hải Đăng")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    slides = json.loads(NARRATION.read_text(encoding="utf-8"))
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    tts = Vieneu()

    durations: dict[str, float] = {}
    total = 0.0
    for slide in slides:
        path = AUDIO_DIR / f"{slide['id']}.wav"
        if args.force or not path.exists():
            audio = tts.infer(slide["narration"], voice=args.voice)
            tts.save(audio, str(path))
        with wave.open(str(path)) as handle:
            seconds = handle.getnframes() / handle.getframerate()
        durations[slide["id"]] = round(seconds, 3)
        total += seconds
        print(f"{slide['id']}  {seconds:5.2f}s  {slide['narration'][:52]}…", flush=True)

    DURATIONS.write_text(json.dumps(durations, indent=2) + "\n", encoding="utf-8")
    print(f"\ntổng {total:.1f}s audio cho {len(durations)} slide")


if __name__ == "__main__":
    main()
