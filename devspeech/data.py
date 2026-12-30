"""Load the sentences, the glossary and the folder of recordings."""

import json
import re
import wave
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SENTENCES = ROOT / "data" / "sentences.tsv"
GLOSSARY = ROOT / "data" / "glossary.tsv"

_MARK = re.compile(r"\[([^\]|]+)(?:\|(\w+))?\]")
KINDS = {"word", "file", "command", "name"}


@dataclass(frozen=True)
class Term:
    text: str
    kind: str


@dataclass(frozen=True)
class Sentence:
    id: str
    set: str  # "tune" or "test"
    topic: str
    text: str  # written form, without marks
    terms: tuple[Term, ...]
    say: str  # how to read it aloud, when the written form is not obvious


@dataclass(frozen=True)
class Clip:
    speaker: str
    kind: str  # "human" or "synthetic"
    split: str  # "tune" or "test"
    sentence_id: str
    path: Path


def load_sentences(path: Path = SENTENCES) -> dict[str, Sentence]:
    sentences = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines()[1:], start=2):
        fields = line.split("\t")
        if len(fields) != 5:
            raise ValueError(f"{path}:{number}: expected 5 tab-separated fields, got {len(fields)}")
        id_, set_, topic, marked, say = fields
        terms = tuple(Term(m[1], m[2] or "word") for m in _MARK.finditer(marked))
        text = _MARK.sub(lambda m: m[1], marked)
        if id_ in sentences:
            raise ValueError(f"{path}:{number}: duplicate id {id_}")
        if set_ not in ("tune", "test"):
            raise ValueError(f"{path}:{number}: set must be tune or test")
        if "[" in text or "]" in text or not {t.kind for t in terms} <= KINDS:
            raise ValueError(f"{path}:{number}: bad term mark")
        sentences[id_] = Sentence(id_, set_, topic, text, terms, say or text)
    return sentences


def write_speaker(folder: Path, *, kind: str, split: str, **extra) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    info = {"speaker": folder.name, "kind": kind, "split": split, **extra}
    text = json.dumps(info, ensure_ascii=False, indent=2)
    (folder / "speaker.json").write_text(text + "\n", encoding="utf-8")


def load_clips(folder: Path) -> list[Clip]:
    """Each speaker is one sub-folder: speaker.json plus <sentence id>.wav files.

    The split belongs to the speaker, not to a clip, so one speaker cannot be in both splits.
    """
    clips = []
    for info_path in sorted(folder.glob("*/speaker.json")):
        info = json.loads(info_path.read_text(encoding="utf-8"))
        if info["kind"] not in ("human", "synthetic") or info["split"] not in ("tune", "test"):
            raise ValueError(f"{info_path}: bad kind or split")
        for wav in sorted(info_path.parent.glob("*.wav")):
            clips.append(Clip(info_path.parent.name, info["kind"], info["split"], wav.stem, wav))
    if not clips:
        raise ValueError(f"no recordings found in {folder}")
    if len({clip.kind for clip in clips}) > 1:
        raise ValueError(f"{folder} mixes human and synthetic speech; use separate folders")
    return clips


def wav_seconds(path: Path) -> float:
    with wave.open(str(path)) as wav:
        return wav.getnframes() / wav.getframerate()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    path.write_text(lines, encoding="utf-8")
