"""Baseline term correction: put English terms back using the user's own glossary.

Three rules, in this order of trust:
1. same letters, different spacing or case   "type script"  -> "TypeScript"
2. a form listed in the glossary             "com mít"      -> "commit"
3. similar sound, above a threshold          "bachend"      -> "backend"

Rule 3 only looks at word groups that contain something that is not a possible Vietnamese
syllable. That is the guard for ordinary Vietnamese: "tết" is never turned into "test".
Words separated by punctuation are never joined.

Other apps can use it on its own:
    glossary = load_glossary(Path("glossary.tsv"))
    fixed, changes = correct("sửa com mít này", glossary)
"""

import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path

from devspeech.text import is_vietnamese_syllable

MAX_WORDS = 5  # longest word group to look at
MIN_KEY = 4  # shorter terms are too easy to confuse by sound
DEFAULT_THRESHOLD = 0.85  # see docs/conventions.md for how it was chosen

_WORD = re.compile(r"[^\W_]+")


@dataclass(frozen=True)
class Entry:
    term: str
    heard: tuple[str, ...]


@dataclass(frozen=True)
class Change:
    start: int
    end: int
    before: str
    after: str
    rule: str


def load_glossary(path: Path) -> list[Entry]:
    entries = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip() or line.startswith("#") or line.rstrip() == "term\theard":
            continue
        term, _, heard = line.partition("\t")
        forms = tuple(form.strip() for form in heard.split("|") if form.strip())
        for form in forms:
            if len(_words(form)) == 1 and is_vietnamese_syllable(form):
                raise ValueError(
                    f"{path}:{number}: '{form}' is a possible Vietnamese word on its own; "
                    f"replacing it with '{term}' everywhere would damage normal sentences"
                )
        entries.append(Entry(term.strip(), forms))
    return entries


def _words(text: str) -> list[str]:
    return [m[0].lower() for m in _WORD.finditer(unicodedata.normalize("NFC", text))]


def _joined(text: str) -> str:
    return "".join(_words(text))


def sound_key(text: str) -> str:
    """A rough sound spelling: no diacritics, and one letter for letters that sound alike."""
    text = unicodedata.normalize("NFD", _joined(text).replace("đ", "d"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    for old, new in (("ph", "f"), ("qu", "kw"), ("ck", "k"), ("c", "k"), ("q", "k"), ("y", "i")):
        text = text.replace(old, new)
    return re.sub(r"(.)\1+", r"\1", text)


def correct(
    text: str, glossary: list[Entry], threshold: float = DEFAULT_THRESHOLD
) -> tuple[str, list[Change]]:
    """Return the corrected text and the list of changes, so a user interface can undo them."""
    text = unicodedata.normalize("NFC", text)
    spelling, heard, keys, known = _prepare(tuple(glossary))

    words = list(_WORD.finditer(text))
    candidates = []  # (rule rank, -score, start, end, term, rule)
    for i in range(len(words)):
        for j in range(i, min(i + MAX_WORDS, len(words))):
            if j > i and text[words[j - 1].end() : words[j].start()].strip(" .-_/"):
                break  # punctuation such as a comma: not one spoken term
            start, end = words[i].start(), words[j].end()
            if _inside_longer_name(text, start, end):
                continue  # "json" in "package.json" must keep its case
            group = [word[0].lower() for word in words[i : j + 1]]
            joined, spaced = "".join(group), " ".join(group)
            foreign = not all(is_vietnamese_syllable(word) for word in group)
            if joined in spelling and foreign:
                candidates.append((0, -len(joined), start, end, spelling[joined], "spelling"))
            elif spaced in heard:
                candidates.append((1, -len(joined), start, end, heard[spaced], "glossary"))
            elif foreign:
                score, term = _closest(sound_key(joined), keys, threshold)
                extra = [w for w in group if w in known and w not in _words(term)]
                if term and not extra:
                    candidates.append((2, -score, start, end, term, "sound"))

    chosen: list[Change] = []
    for _, _, start, end, term, rule in sorted(candidates):
        if all(end <= change.start or start >= change.end for change in chosen):
            chosen.append(Change(start, end, text[start:end], term, rule))
    chosen.sort(key=lambda change: change.start)
    changes = [c for c in chosen if not _same_spelling(c.before, c.after)]
    for change in reversed(changes):
        text = text[: change.start] + change.after + text[change.end :]
    return text, changes


@lru_cache(maxsize=8)
def _prepare(glossary: tuple[Entry, ...]):
    """Lookup tables, built once per glossary."""
    spelling = {_joined(entry.term): entry.term for entry in glossary}
    heard = {" ".join(_words(form)): entry.term for entry in glossary for form in entry.heard}
    keys = [(sound_key(entry.term), entry.term) for entry in glossary]
    keys = [(key, term) for key, term in keys if len(key) >= MIN_KEY]
    known = {word for entry in glossary for word in _words(entry.term)}
    return spelling, heard, keys, known


def _closest(key: str, keys: list[tuple[str, str]], threshold: float) -> tuple[float, str]:
    """The most similar term at or above the threshold, or an empty string."""
    best = (0.0, "")
    for term_key, term in keys:
        # The best possible similarity depends on length alone, so most terms are skipped here.
        limit = 2 * min(len(key), len(term_key)) / (len(key) + len(term_key))
        if limit >= threshold and limit > best[0]:
            score = SequenceMatcher(None, key, term_key, autojunk=False).ratio()
            if score >= threshold and score > best[0]:
                best = (score, term)
    return best


def _inside_longer_name(text: str, start: int, end: int) -> bool:
    return bool(re.search(r"\w[._/-]$", text[:start]) or re.match(r"[._/-]\w", text[end:]))


def _same_spelling(before: str, after: str) -> bool:
    """Keep a capital letter at the start of a sentence: "Commit" is already right."""
    return before == after or (after.islower() and before.lower() == after)
