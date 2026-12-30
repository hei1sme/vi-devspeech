"""Score saved transcripts and write the comparison tables."""

import json
import re
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from devspeech.correct import DEFAULT_THRESHOLD, Change, Entry, correct
from devspeech.data import Sentence, read_jsonl
from devspeech.score import (
    ClipScore,
    Estimate,
    score_clip,
    term_recall,
    term_recall_change,
    wer,
    wer_change,
    written_instead,
)
from devspeech.text import canonical, is_vietnamese_syllable

ERROR_KINDS = {
    "vietnamese": "Only possible Vietnamese syllables",
    "other": "Something else, often another English word",
    "spacing": "Right letters, wrong spacing",
    "nothing": "Nothing",
    "runaway": "Lost in runaway output",
}


def select(rows: list[dict], sentences: dict[str, Sentence], speakers: dict, split: str):
    """Keep rows whose speaker AND sentence both belong to the split."""
    return [
        row
        for row in rows
        if speakers[row["speaker"]]["split"] == split and sentences[row["id"]].set == split
    ]


def score_rows(rows, sentences, glossary: list[Entry]) -> list[ClipScore]:
    terms = [entry.term for entry in glossary]
    return [score_clip(r["speaker"], sentences[r["id"]], r["text"], terms) for r in rows]


def correct_rows(rows, glossary, threshold: float) -> tuple[list[dict], list[list[Change]]]:
    pairs = [correct(row["text"], glossary, threshold) for row in rows]
    fixed = [{**row, "text": text} for row, (text, _) in zip(rows, pairs, strict=True)]
    return fixed, [changes for _, changes in pairs]


def tune_threshold(rows, sentences, glossary, grid=(0.7, 0.75, 0.8, 0.85, 0.9, 0.95)):
    """Total word errors for each threshold. The caller passes tuning rows only."""
    totals = {}
    for threshold in grid:
        fixed, _ = correct_rows(rows, glossary, threshold)
        totals[threshold] = sum(s.errors for s in score_rows(fixed, sentences, glossary))
    return totals


def missed_terms(rows, sentences, raw: list[ClipScore], fixed: list[ClipScore]) -> dict:
    """For each term: times said, times missed before and after correction, what was written."""
    spelling: dict[str, str] = {}  # "Commit" at the start of a sentence counts as "commit"
    for sentence in sentences.values():
        for term in sentence.terms:
            key = term.text.lower()
            spelling[key] = max(spelling.get(key, ""), term.text)
    table: dict[str, dict] = {}
    for row, before, after in zip(rows, raw, fixed, strict=True):
        written = written_instead(sentences[row["id"]], row["text"])
        for (term, hit, _), (_, hit_after, _), words in zip(
            before.hits, after.hits, written, strict=True
        ):
            entry = table.setdefault(
                spelling[term.text.lower()],
                {"said": 0, "missed": 0, "missed_after": 0, "written": Counter()},
            )
            entry["said"] += 1
            entry["missed"] += not hit
            entry["missed_after"] += not hit_after
            if not hit:
                entry["written"][words] += 1
    return table


def runs_away(row: dict, score: ClipScore) -> bool:
    return len(canonical(row["text"])) > 2 * score.words


def misses(rows, sentences, raw: list[ClipScore]) -> dict[tuple, str]:
    """Every missed term, as (speaker, sentence, position, term), with the kind of error."""
    found = {}
    for row, score in zip(rows, raw, strict=True):
        written = written_instead(sentences[row["id"]], row["text"])
        for position, ((term, hit, _), words) in enumerate(zip(score.hits, written, strict=True)):
            if hit:
                continue
            if runs_away(row, score):
                kind = "runaway"
            elif not words:
                kind = "nothing"
            elif words.replace(" ", "") == "".join(canonical(term.text)):
                kind = "spacing"
            elif all(is_vietnamese_syllable(word) for word in words.split()):
                kind = "vietnamese"
            else:
                kind = "other"
            found[score.speaker, score.sentence_id, position, term.text] = kind
    return found


def _letters(term) -> int:
    return len("".join(canonical(term.text)))


def summarise(
    raw: list[ClipScore],
    fixed: list[ClipScore],
    glossary: list[Entry],
    changes: list[list[Change]],
) -> dict:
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
            "term_recall_one_word": term_recall(scores, keep=lambda t: " " not in t.text),
            "term_recall_several_words": term_recall(scores, keep=lambda t: " " in t.text),
            "term_recall_up_to_4_letters": term_recall(scores, keep=lambda t: _letters(t) <= 4),
            "term_recall_5_to_7_letters": term_recall(scores, keep=lambda t: 5 <= _letters(t) <= 7),
            "term_recall_8_letters_or_more": term_recall(scores, keep=lambda t: _letters(t) >= 8),
            "wer_without_terms": wer([s for s in scores if not s.has_terms]),
        }

    return {
        "clips": len(raw),
        "raw": block(raw),
        "corrected": block(fixed),
        "correction": {
            "wer_change": wer_change(raw, fixed),
            "term_recall_change": term_recall_change(raw, fixed),
            "changes": sum(map(len, changes)),
            "clips_better": sum(a.errors < b.errors for b, a in zip(raw, fixed, strict=True)),
            "clips_worse": sum(a.errors > b.errors for b, a in zip(raw, fixed, strict=True)),
            "changes_in_worse_clips": [
                {"id": b.sentence_id, "before": c.before, "after": c.after, "rule": c.rule}
                for b, a, clip in zip(raw, fixed, changes, strict=True)
                if a.errors > b.errors
                for c in clip
            ],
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
    missed = []
    for model in meta["models"]:
        rows = read_jsonl(run / f"{model['name']}.jsonl")
        rows = select(rows, sentences, speakers, "test")
        if not rows:
            raise ValueError(f"{model['name']}: no clip belongs to the test split")
        fixed_rows, changes = correct_rows(rows, glossary, threshold)
        raw = score_rows(rows, sentences, glossary)
        fixed = score_rows(fixed_rows, sentences, glossary)
        summary = summarise(raw, fixed, glossary, changes)
        summary["terms"] = missed_terms(rows, sentences, raw, fixed)
        missed.append(misses(rows, sentences, raw))
        summary["error_kinds"] = Counter(missed[-1].values())
        summary["runaway"] = [
            {"speaker": s.speaker, "id": s.sentence_id, "errors": s.errors}
            for row, s in zip(rows, raw, strict=True)
            if runs_away(row, s)
        ]
        summary["wer_without_runaway"] = wer(
            [s for row, s in zip(rows, raw, strict=True) if not runs_away(row, s)]
        )
        result["models"][model["name"]] = summary
    result["missed_by_every_model"] = [
        key[-1] for key in missed[0] if all(key in other for other in missed)
    ]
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


def _count(estimate: Estimate | None) -> str:
    if estimate is None:
        return "–"
    return f"{estimate.numerator} / {estimate.denominator} ({estimate.value:.0%})"


def _code(text: str) -> str:
    text = text if len(text) <= 40 else text[:40] + "…"
    return f"`{text}`" if text else "(nothing)"


def _missed_rows(models: dict) -> list[list[str]]:
    missed: Counter = Counter()
    for m in models.values():
        for term, entry in m["terms"].items():
            missed[term] += entry["missed"]
    rows = []
    for term, total in sorted(missed.items(), key=lambda item: (-item[1], item[0].lower())):
        if not total:
            continue
        row = [_code(term)]
        for m in models.values():
            entry = m["terms"].get(term)
            if entry is None:
                row.append("–")
            elif not entry["missed"]:
                row.append("ok")
            else:
                written = ", ".join(_code(words) for words in entry["written"])
                left = entry["missed_after"]
                after = "" if left == entry["missed"] else f", {left} after correction"
                row.append(f"missed {entry['missed']} of {entry['said']}{after}: {written}")
        rows.append(row)
    return rows


def _points(estimate: Estimate | None) -> str:
    if estimate is None:
        return "–"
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
    clips = ", ".join(f"{name} {m['clips']}" for name, m in models.items())
    lines += [
        f"Test split only. Clips scored: {clips}. "
        "95% bootstrap intervals over speakers and sentences.",
        "",
    ]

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
    for name, m in models.items():
        if m["runaway"]:
            clips = ", ".join(f"{r['id']} ({r['errors']} errors)" for r in m["runaway"])
            without = _percent(m["wer_without_runaway"])
            lines += [
                f"**{name} ran away** on sentence {clips}: the output is more than twice "
                f"as long as what was said. Without it, WER is {without}.",
                "",
            ]
    lines += ["## Which terms go wrong, before correction", ""]
    groups = [("All terms", "term_recall"), ("One word", "term_recall_one_word"),
              ("Several words", "term_recall_several_words"),
              ("In the glossary", "term_recall_in_glossary"),
              ("Not in the glossary", "term_recall_not_in_glossary"),
              ("Up to 4 letters", "term_recall_up_to_4_letters"),
              ("5 to 7 letters", "term_recall_5_to_7_letters"),
              ("8 letters or more", "term_recall_8_letters_or_more")]  # fmt: skip
    kinds = sorted({kind for m in models.values() for kind in m["raw"]["term_recall_by_kind"]})
    lines += ["Terms found / terms said.", ""]
    lines += _table(
        ["Group", *models],
        [[label, *(_count(m["raw"][key]) for m in models.values())] for label, key in groups]
        + [
            [f"Kind: {kind}"]
            + [_count(m["raw"]["term_recall_by_kind"].get(kind)) for m in models.values()]
            for kind in kinds
        ],
    )
    lines += ["What the models wrote for the terms they missed:", ""]
    lines += _table(
        ["Written instead", *models],
        [
            [label, *(m["error_kinds"].get(kind, 0) for m in models.values())]
            for kind, label in ERROR_KINDS.items()
            if any(m["error_kinds"].get(kind) for m in models.values())
        ],
    )
    if len(models) > 1:
        shared = Counter(term.lower() for term in result["missed_by_every_model"])
        lines += [
            f"**Missed by every model: {shared.total()}** of the terms said. "
            + ", ".join(_code(t) + (f" ×{n}" if n > 1 else "") for t, n in sorted(shared.items())),
            "",
        ]
    lines += [
        "Every term that at least one model missed, most missed first, with what was written "
        "instead (the alignment is approximate). Each term is said only a few times, so this is a "
        "list of errors, not a ranking of difficulty.",
        "",
    ]
    lines += _table(["Term", *models], _missed_rows(models))
    lines += ["## Term correction", "", f"Sound threshold {result['threshold']}.", ""]
    lines += _table(
        ["Model", "Term recall change (points)", "Changes made", "Clips better / worse"],
        [
            [
                name,
                _points(m["correction"]["term_recall_change"]),
                m["correction"]["changes"],
                f"{m['correction']['clips_better']} / {m['correction']['clips_worse']}",
            ]
            for name, m in models.items()
        ],
    )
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
    harmful = [
        [name, c["id"], _code(c["before"]), _code(c["after"]), c["rule"]]
        for name, m in models.items()
        for c in m["correction"]["changes_in_worse_clips"]
    ]
    if harmful:
        lines += ["Changes in clips that got worse:", ""]
        lines += _table(["Model", "Sentence", "Before", "After", "Rule"], harmful)
    else:
        lines += ["No clip got worse.", ""]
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


def harm_markdown(harm: dict) -> str:
    """The harm check on ordinary text, from the file that `devspeech harm --out` saved."""
    kinds = Counter((c["before"], c["after"], c["rule"]) for c in harm["changes"])
    lines = [
        f"At sound threshold {harm['threshold']}, the correction changed "
        f"**{harm['changed']} of {harm['lines']:,}** ordinary sentences. Every change:",
        "",
    ]
    return "\n".join(
        lines
        + _table(
            ["Before", "After", "Rule", "Times"],
            [[_code(b), _code(a), rule, n] for (b, a, rule), n in sorted(kinds.items())],
        )
    ).rstrip()


def fill(paper: str, block: str, text: str) -> str:
    """Replace the text between <!-- block:start --> and <!-- block:end -->."""
    start, end = f"<!-- {block}:start -->", f"<!-- {block}:end -->"
    if paper.count(start) != 1 or paper.count(end) != 1:
        raise ValueError(f"the paper needs exactly one {start} and one {end}")
    head, rest = paper.split(start)
    return f"{head}{start}\n\n{text.strip()}\n\n{end}{rest.split(end)[1]}"


def paper_results(result: dict, markdown: str) -> str:
    """The report as sections of the technical report. Synthetic speech is never a result."""
    if result["synthetic"]:
        raise ValueError("this run is synthetic speech; the technical report takes human speech")
    body = markdown.split("\n", 1)[1]  # drop the title
    return re.sub(r"^## ", "### ", body, flags=re.MULTILINE)


def compare_runs(first: dict, second: dict, name: str) -> str:
    """The same measures for a second run on a changed copy of the same recordings."""
    rows = []
    for model, m in first["models"].items():
        other = second["models"][model]
        for label, x in (("main run", m), (name, other)):
            rows.append(
                [
                    model,
                    label,
                    _percent(x["raw"]["wer"]),
                    _percent(x["raw"]["term_recall"]),
                    _points(x["correction"]["term_recall_change"]),
                ]
            )
    head = ["Model", "Run", "WER", "Term recall", "Change after correction (points)"]
    return "\n".join([f"### Second run: {name}", "", *_table(head, rows)]).rstrip()
