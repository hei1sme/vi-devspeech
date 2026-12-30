"""Word error rate, recall of English terms, and confidence intervals."""

import random
from collections import Counter
from dataclasses import dataclass
from difflib import SequenceMatcher

from devspeech.data import Sentence, Term
from devspeech.text import canonical


def word_errors(reference: list[str], hypothesis: list[str]) -> int:
    """Smallest number of substituted, deleted and inserted words."""
    row = list(range(len(hypothesis) + 1))
    for i, ref_word in enumerate(reference, start=1):
        previous, row[0] = row[0], i
        for j, hyp_word in enumerate(hypothesis, start=1):
            previous, row[j] = (
                row[j],
                min(row[j] + 1, row[j - 1] + 1, previous + (ref_word != hyp_word)),
            )
    return row[-1]


def count_terms(tokens: list[str], terms: set[tuple[str, ...]], *, ignore_spaces=False) -> Counter:
    """Count each term in the tokens. Longer terms go first, so "test" is not counted inside
    "unit test". With ignore_spaces, "type script" counts as "typescript"."""
    used = [False] * len(tokens)
    found: Counter = Counter()
    for term in sorted(terms, key=lambda term: (-len("".join(term)), term)):
        target = "".join(term)
        for start in range(len(tokens)):
            end = start + len(term)
            if ignore_spaces:
                end, length = start, 0
                while end < len(tokens) and length < len(target):
                    length += len(tokens[end])
                    end += 1
                match = "".join(tokens[start:end]) == target
            else:
                match = tuple(tokens[start:end]) == term
            if match and not any(used[start:end]):
                used[start:end] = [True] * (end - start)
                found[term] += 1
    return found


def written_instead(sentence: Sentence, hypothesis: str) -> list[str]:
    """For each marked term, the words the model wrote in its place (an approximate alignment)."""
    reference, output = canonical(sentence.text), canonical(hypothesis)
    blocks = SequenceMatcher(None, reference, output, autojunk=False).get_opcodes()
    found, start = [], 0
    for term in sentence.terms:
        key = canonical(term.text)
        while reference[start : start + len(key)] != key:  # terms are in sentence order
            start += 1
        end = start + len(key)
        words = []
        for _, i1, i2, j1, j2 in blocks:
            if max(i1, start) >= min(i2, end):
                continue
            if i2 - i1 == j2 - j1:  # same length: word for word
                words += output[j1 + max(start, i1) - i1 : j1 + min(end, i2) - i1]
            else:
                words += output[j1:j2]
        found.append(" ".join(words))
        start = end
    return found


@dataclass(frozen=True)
class ClipScore:
    speaker: str
    sentence_id: str
    errors: int
    words: int
    hits: tuple[tuple[Term, bool, bool], ...]  # term, exact hit, hit when spaces are ignored
    inserted_terms: int  # glossary terms in the output that nobody said

    @property
    def has_terms(self) -> bool:
        return bool(self.hits)


def score_clip(
    speaker: str, sentence: Sentence, hypothesis: str, glossary_terms: list[str]
) -> ClipScore:
    reference, output = canonical(sentence.text), canonical(hypothesis)
    keys = [tuple(canonical(term.text)) for term in sentence.terms]
    exact = count_terms(output, set(keys))
    loose = count_terms(output, set(keys), ignore_spaces=True)
    hits = []
    for term, key in zip(sentence.terms, keys, strict=True):
        hits.append((term, exact[key] > 0, loose[key] > 0))
        exact[key] -= 1
        loose[key] -= 1
    known = {tuple(canonical(term)) for term in glossary_terms} | set(keys)
    extra = count_terms(output, known) - count_terms(reference, known)
    return ClipScore(
        speaker=speaker,
        sentence_id=sentence.id,
        errors=word_errors(reference, output),
        words=len(reference),
        hits=tuple(hits),
        inserted_terms=sum(extra.values()),
    )


@dataclass(frozen=True)
class Estimate:
    value: float
    low: float
    high: float
    numerator: int
    denominator: int


def ratio(
    cells: list[tuple[str, str, int, int]], *, samples: int = 2000, seed: int = 0
) -> Estimate | None:
    """Sum of numerators over sum of denominators, with a 95% bootstrap interval.

    A cell is (speaker, sentence id, numerator, denominator). Speakers and sentences are both
    resampled, because clips of one speaker, or of one sentence, are not independent.
    With one speaker only the sentences vary, so the interval says nothing about other speakers.
    """
    cells = [cell for cell in cells if cell[3]]
    if not cells:
        return None
    speakers = sorted({cell[0] for cell in cells})
    position = {id_: i for i, id_ in enumerate(sorted({cell[1] for cell in cells}))}
    top = {speaker: [0] * len(position) for speaker in speakers}
    bottom = {speaker: [0] * len(position) for speaker in speakers}
    for speaker, sentence, numerator, denominator in cells:
        top[speaker][position[sentence]] += numerator
        bottom[speaker][position[sentence]] += denominator

    rng = random.Random(seed)
    values = []
    for _ in range(samples):
        picked = rng.choices(range(len(position)), k=len(position))
        numerator = denominator = 0
        for speaker in rng.choices(speakers, k=len(speakers)):
            numerator += sum(map(top[speaker].__getitem__, picked))
            denominator += sum(map(bottom[speaker].__getitem__, picked))
        if denominator:
            values.append(numerator / denominator)
    values.sort()
    numerator, denominator = sum(c[2] for c in cells), sum(c[3] for c in cells)
    return Estimate(
        value=numerator / denominator,
        low=values[int(0.025 * (len(values) - 1))],
        high=values[round(0.975 * (len(values) - 1))],
        numerator=numerator,
        denominator=denominator,
    )


def wer(scores: list[ClipScore], **options) -> Estimate | None:
    return ratio([(s.speaker, s.sentence_id, s.errors, s.words) for s in scores], **options)


def term_recall(
    scores: list[ClipScore], *, ignore_spaces=False, keep=lambda term: True, **options
) -> Estimate | None:
    cells = []
    for s in scores:
        hits = [loose if ignore_spaces else exact for term, exact, loose in s.hits if keep(term)]
        cells.append((s.speaker, s.sentence_id, sum(hits), len(hits)))
    return ratio(cells, **options)


def wer_change(before: list[ClipScore], after: list[ClipScore], **options) -> Estimate | None:
    """WER after minus WER before on the same clips. Below zero means fewer errors."""
    cells = [
        (b.speaker, b.sentence_id, a.errors - b.errors, b.words)
        for b, a in zip(before, after, strict=True)
    ]
    return ratio(cells, **options)


def term_recall_change(
    before: list[ClipScore], after: list[ClipScore], **options
) -> Estimate | None:
    """Term recall after minus term recall before on the same clips."""
    cells = [
        (
            b.speaker,
            b.sentence_id,
            sum(hit for _, hit, _ in a.hits) - sum(hit for _, hit, _ in b.hits),
            len(b.hits),
        )
        for b, a in zip(before, after, strict=True)
    ]
    return ratio(cells, **options)
