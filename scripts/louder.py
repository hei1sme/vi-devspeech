"""Copy recordings at a normal speech level, to check whether quiet audio explains the errors.

python scripts/louder.py recordings louder     (needs numpy)
"""

import shutil
import sys
import wave
from pathlib import Path

import numpy as np

TARGET_DB = -20  # level of the louder parts of each clip, relative to full scale

source, target = Path(sys.argv[1]), Path(sys.argv[2])
if source.resolve() == target.resolve():
    sys.exit("Choose another folder: the original recordings must stay as they are.")
for info in source.glob("*/speaker.json"):
    folder = target / info.parent.name
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copy(info, folder)
    for path in info.parent.glob("*.wav"):
        with wave.open(str(path)) as wav:
            settings, rate = wav.getparams(), wav.getframerate()
            sound = np.frombuffer(wav.readframes(wav.getnframes()), np.int16) / 32768
        step = rate // 50
        level = [np.sqrt(np.mean(sound[i : i + step] ** 2)) for i in range(0, len(sound), step)]
        gain = 10 ** (TARGET_DB / 20) / np.percentile(level, 90)
        with wave.open(str(folder / path.name), "wb") as wav:
            wav.setparams(settings)
            louder = np.clip(sound * gain, -0.99, 0.99) * 32767
            wav.writeframes(louder.astype(np.int16).tobytes())
print("Saved to", target)
