"""Score saved transcripts and write the comparison tables."""

import json
from dataclasses import asdict
from pathlib import Path

from devspeech.correct import DEFAULT_THRESHOLD, Entry, correct
from devspeech.data import Sentence, read_jsonl
from devspeech.score import (
    ClipScore,
    Estimate,
    score_clip,
    term_recall,
    wer,
    wer_change,
)
from devspeech.text import canonical


def select(rows: list[dict], sentences: dict[str, Sentence], speakers: dict, split: str):
    """Keep rows whose speaker AND sentence both belong to the split."""
    return [
        row
        for row in rows
        if speakers[row["speaker"]]["split"] == split and sentences[row["id"]].set == split
    ]


def score_rows(rows, sentences, glossary: list[Entry], threshold: float | None) -> list[ClipScore]:
    """Score transcripts as they are (threshold None) or after term correction."""
    terms = [entry.term for entry in glossary]
    scores = []
    for row in rows:
        text = row["text"]
        if threshold is not None:
            text, _ = correct(text, glossary, threshold)
        scores.append(score_clip(row["speaker"], sentences[row["id"]], text, terms))
    return scores


def tune_threshold(rows, sentences, glossary, grid=(0.7, 0.75, 0.8, 0.85, 0.9, 0.95)):
    """Total word errors for each threshold. The caller passes tuning rows only."""
    return {t: sum(s.errors for s in score_rows(rows, sentences, glossary, t)) for t in grid}


def summarise(raw: list[ClipScore], fixed: list[ClipScore], glossary: list[Entry]) -> dict:
    listed = {tuple(canonical(entry.term)) for entry in glossary}

    def in_glossary(term) -> bool:
        return tuple(canonical(term.text)) in listed

    plain_raw = [s for s in raw if not s.has_terms]
    plain_fixed = [s for s in fixed if not s.has_terms]
    pairs = [
        (before, after)
        for b, a in zip(raw, fixed, strict=True)
        for (_, before, _), (_, after, _) in zip(b.hits, a.hits, strict=True)
    ]

    def block(scores) -> dict:
        kinds = sorted({term.kind for s in scores for term, _, _ in s.hits})
        return {
            "wer": wer(scores),
            "term_recall": term_recall(scores),
            "term_recall_ignoring_spaces": term_recall(scores, ignore_spaces=True),
            "term_recall_in_glossary": term_recall(scores, keep=in_glossary),
            "term_recall_not_in_glossary": term_recall(scores, keep=lambda t: not in_glossary(t)),
            "term_recall_by_kind": {
                kind: term_recall(scores, keep=lambda t, kind=kind: t.kind == kind)
                for kind in kinds
            },
            "wer_without_terms": wer([s for s in scores if not s.has_terms]),
        }

    return {
        "clips": len(raw),
        "raw": block(raw),
        "corrected": block(fixed),
        "correction": {
            "wer_change": wer_change(raw, fixed),
            "terms_fixed": sum(after and not before for before, after in pairs),
            "terms_broken": sum(before and not after for before, after in pairs),
            "clips_without_terms": len(plain_raw),
            "clips_without_terms_made_worse": sum(
                a.errors > b.errors for b, a in zip(plain_raw, plain_fixed, strict=True)
            ),
            "terms_inserted_in_clips_without_terms": sum(
                a.inserted_terms - b.inserted_terms
                for b, a in zip(plain_raw, plain_fixed, strict=True)
            ),
        },
        "by_speaker": {
            speaker: {
                "wer": wer([s for s in raw if s.speaker == speaker]),
                "term_recall": term_recall([s for s in raw if s.speaker == speaker]),
            }
            for speaker in sorted({s.speaker for s in raw})
        },
    }


def build(run: Path, sentences, glossary, threshold: float = DEFAULT_THRESHOLD) -> tuple[dict, str]:
    meta = json.loads((run / "meta.json").read_text(encoding="utf-8"))
    speakers = {s["speaker"]: s for s in meta["speakers"]}
    result = {"synthetic": meta["synthetic"], "threshold": threshold, "models": {}}
    for model in meta["models"]:
        rows = read_jsonl(run / f"{model['name']}.jsonl")
        rows = select(rows, sentences, speakers, "test")
        if not rows:
            raise ValueError(f"{model['name']}: no clip belongs to the test split")
        raw = score_rows(rows, sentences, glossary, None)
        fixed = score_rows(rows, sentences, glossary, threshold)
        result["models"][model["name"]] = summarise(raw, fixed, glossary)
    return result, _markdown(result, meta)


def to_json(result: dict) -> str:
    def default(value):
        if isinstance(value, Estimate):
            return asdict(value)
        raise TypeError(type(value))

    return json.dumps(result, ensure_ascii=False, indent=2, default=default) + "\n"


def _percent(estimate: Estimate | None) -> str:
    if estimate is None:
        return "–"
    return f"{estimate.value:.1%} [{estimate.low:.1%}, {estimate.high:.1%}]"


def _points(estimate: Estimate) -> str:
    return f"{estimate.value * 100:+.1f} [{estimate.low * 100:+.1f}, {estimate.high * 100:+.1f}]"


def _table(head: list[str], rows: list[list]) -> list[str]:
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return lines + ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows] + [""]


def _markdown(result: dict, meta: dict) -> str:
    models = result["models"]
    speakers = sorted({name for m in models.values() for name in m["by_speaker"]})
    lines = ["# Results", ""]
    if result["synthetic"]:
        lines += [
            "> **Synthetic speech. This only shows that the pipeline runs.**",
            "> It does not say how well any model understands people.",
            "",
        ]
    if len(speakers) == 1:
        lines += [
            f"> These results describe **one speaker only** ({speakers[0]}). The intervals cover "
            "the choice of sentences, not other people.",
            "",
        ]
    elif len(speakers) < 5:
        lines += [
            f"> Only {len(speakers)} speakers. Intervals over so few speakers are rough.",
            "",
        ]
    lines += ["Test split only. 95% bootstrap intervals over speakers and sentences.", ""]

    lines += ["## Models", ""]
    lines += _table(
        ["Model", "WER", "Term recall", "Term recall, spaces ignored", "WER, no-term sentences"],
        [
            [
                name,
                _percent(m["raw"]["wer"]),
                _percent(m["raw"]["term_recall"]),
                _percent(m["raw"]["term_recall_ignoring_spaces"]),
                _percent(m["raw"]["wer_without_terms"]),
            ]
            for name, m in models.items()
        ],
    )
    lines += ["## Term correction", "", f"Sound threshold {result['threshold']}.", ""]
    lines += _table(
        ["Model", "Term recall after", "In glossary: before → after", "WER change (points)",
         "Terms fixed / broken", "No-term clips made worse"],
        [
            [
                name,
                _percent(m["corrected"]["term_recall"]),
                f"{_percent(m['raw']['term_recall_in_glossary'])} → "
                f"{_percent(m['corrected']['term_recall_in_glossary'])}",
                _points(m["correction"]["wer_change"]),
                f"{m['correction']['terms_fixed']} / {m['correction']['terms_broken']}",
                f"{m['correction']['clips_without_terms_made_worse']}"
                f" of {m['correction']['clips_without_terms']}",
            ]
            for name, m in models.items()
        ],
    )  # fmt: skip
    lines += ["## By speaker, before correction", ""]
    lines += _table(
        ["Model", "Speaker", "WER", "Term recall"],
        [
            [name, speaker, _percent(s["wer"]), _percent(s["term_recall"])]
            for name, m in models.items()
            for speaker, s in m["by_speaker"].items()
        ],
    )
    lines += ["## Memory and speed", "", "One clip at a time, greedy decoding.", ""]
    if any(m.get("cpu_load", 0) > 0.7 for m in meta["models"]):
        lines += ["> Other programs were using the CPU during this run, so it looks too slow.", ""]
    if any((m.get("gpu_clock") or 1) < 0.5 for m in meta["models"]):
        lines += [
            "> **The GPU was slowed down** (a laptop on battery does this). Memory is right, but "
            "do not use the speed numbers.",
            "",
        ]
    lines += _table(
        ["Model", "Licence", "Device", "Peak VRAM", "Median time per clip", "× real time"],
        [
            [m["name"], m["licence"], m["device"],
             f"{m['peak_vram_gb']} GB" if m["peak_vram_gb"] else "–",
             f"{m['median_latency_ms']} ms", m["times_real_time"]]
            for m in meta["models"]
        ],
    )  # fmt: skip
    return "\n".join(lines).rstrip() + "\n"
