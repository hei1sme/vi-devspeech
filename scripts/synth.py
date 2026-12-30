"""Make synthetic speech for testing the pipeline. It is never a benchmark result.

Uses VieNeu-TTS v3 Nano (Apache-2.0) with its built-in voices, on the CPU. It is small and quick,
but its authors describe its English as weak, so scores on this audio say little about the models.
It gets its own environment, to keep its dependencies apart from the speech recognition ones:

    python3 -m venv .venv-tts
    .venv-tts/bin/pip install vieneu==3.9.2
    .venv-tts/bin/python scripts/synth.py
"""

import argparse
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from devspeech.data import ROOT, load_sentences, write_speaker  # noqa: E402

# The split belongs to the voice, exactly as it does for a person.
VOICES = {"tune": 1, "test": 2}


def save_wav(path: Path, samples: np.ndarray, rate: int) -> None:
    quiet = np.zeros(int(0.3 * rate), dtype="float32")  # people do not start at sample zero
    samples = np.concatenate([quiet, np.asarray(samples).reshape(-1), quiet])
    pcm = (np.clip(samples, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(pcm.tobytes())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "synthetic")
    parser.add_argument("--every", type=int, default=1, help="use only every Nth test sentence")
    args = parser.parse_args()

    from vieneu import Vieneu

    tts = Vieneu(mode="v3nano", threads=4)
    names = [voice_id for _, voice_id in tts.list_preset_voices()]
    sentences = load_sentences().values()
    for split, count in VOICES.items():
        chosen, names = names[:count], names[count:]
        for number, voice in enumerate(chosen, start=1):
            folder = args.out / f"synth-{split}-{number}"
            write_speaker(
                folder, kind="synthetic", split=split, voice=voice, tts="VieNeu-TTS v3 Nano"
            )
            step = args.every if split == "test" else 1
            for sentence in [s for s in sentences if s.set == split][::step]:
                path = folder / f"{sentence.id}.wav"
                if not path.exists():
                    samples = tts.infer(sentence.say, voice=voice, steps=8, sway=-1)
                    save_wav(path, samples, tts.sample_rate)
            print(folder, flush=True)


if __name__ == "__main__":
    main()
