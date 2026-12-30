"""Command line: devspeech <check|record|run|tune|report|correct|harm|paper>."""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from devspeech import report
from devspeech.correct import DEFAULT_THRESHOLD, correct, load_glossary
from devspeech.data import GLOSSARY, ROOT, load_clips, load_sentences, read_jsonl

PAPER = ROOT / "docs" / "technical-report.md"
HARM = ROOT / "examples" / "harm-fleurs.json"


def check(args) -> None:
    sentences = load_sentences()
    glossary = load_glossary(args.glossary)
    for name in ("tune", "test"):
        chosen = [s for s in sentences.values() if s.set == name]
        terms = sum(len(s.terms) for s in chosen)
        plain = sum(not s.terms for s in chosen)
        print(f"{name}: {len(chosen)} sentences, {terms} marked terms, {plain} without terms")
    print(f"glossary: {len(glossary)} terms")


def record(args) -> None:
    from devspeech.record import make_server

    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", args.speaker):
        raise SystemExit("Speaker: use lower-case letters, digits and '-' only.")
    server = make_server(
        load_sentences(), args.out / args.speaker, split=args.split, port=args.port
    )
    print(f"Open http://localhost:{args.port} in a browser. Press Ctrl+C here when you finish.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped. The recordings are in", args.out / args.speaker)


def run(args) -> None:
    from devspeech.models import MODELS, run_model

    sentences = load_sentences()
    clips = load_clips(args.audio)
    unknown = {clip.sentence_id for clip in clips} - set(sentences)
    if unknown:
        raise SystemExit(f"Clips without a sentence: {sorted(unknown)}")
    out = args.out or ROOT / "results" / datetime.now().strftime("%Y%m%d-%H%M%S")
    speakers = {
        clip.speaker: {"speaker": clip.speaker, "kind": clip.kind, "split": clip.split}
        for clip in clips
    }
    meta = {
        "synthetic": clips[0].kind == "synthetic",
        "speakers": list(speakers.values()),
        "models": [],
    }
    out.mkdir(parents=True, exist_ok=True)
    if (out / "meta.json").exists():  # add models to an earlier run on the same recordings
        earlier = json.loads((out / "meta.json").read_text(encoding="utf-8"))
        if earlier["speakers"] != meta["speakers"]:
            raise SystemExit(f"{out} holds a run with other speakers. Choose a new --out folder.")
        meta["models"] = [m for m in earlier["models"] if m["name"] not in args.models]
    for name in args.models:
        print(f"{name}: {len(clips)} clips ...", flush=True)
        info = run_model(MODELS[name], clips, out)
        meta["models"].append(info)
        print(f"  {info['times_real_time']}x real time, peak VRAM {info['peak_vram_gb']} GB")
        (out / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"Next: devspeech report {out}")


def tune(args) -> None:
    sentences, glossary = load_sentences(), load_glossary(args.glossary)
    meta = json.loads((args.run / "meta.json").read_text(encoding="utf-8"))
    speakers = {s["speaker"]: s for s in meta["speakers"]}
    rows = [row for m in meta["models"] for row in read_jsonl(args.run / f"{m['name']}.jsonl")]
    rows = report.select(rows, sentences, speakers, "tune")
    if not rows:
        raise SystemExit("No tuning speaker in this run. Test speakers are never used for tuning.")
    names = sorted({row["speaker"] for row in rows})
    print(f"{len(rows)} transcripts from tuning speakers {names}")
    for threshold, errors in report.tune_threshold(rows, sentences, glossary).items():
        print(f"threshold {threshold}: {errors} word errors")


def write_report(args) -> None:
    result, text = report.build(
        args.run, load_sentences(), load_glossary(args.glossary), args.threshold
    )
    (args.run / "report.json").write_text(report.to_json(result), encoding="utf-8")
    (args.run / "report.md").write_text(text, encoding="utf-8")
    print(text)


def fix(args) -> None:
    glossary = load_glossary(args.glossary)
    for line in sys.stdin:
        print(correct(line.rstrip("\n"), glossary, args.threshold)[0], flush=True)


def harm(args) -> None:
    """Run the correction on ordinary Vietnamese text and show every change it makes."""
    glossary = load_glossary(args.glossary)
    lines = [line for line in args.text.read_text(encoding="utf-8").splitlines() if line.strip()]
    changed, every = 0, []
    for line in lines:
        _, changes = correct(line, glossary, args.threshold)
        changed += bool(changes)
        every += [{"before": c.before, "after": c.after, "rule": c.rule} for c in changes]
        for change in changes:
            print(f"{change.before!r} -> {change.after!r} ({change.rule})")
    print(f"{changed} of {len(lines)} lines changed")
    if args.out:
        saved = {"threshold": args.threshold, "lines": len(lines), "changed": changed}
        text = json.dumps({**saved, "changes": every}, ensure_ascii=False, indent=2)
        args.out.write_text(text + "\n", encoding="utf-8")


def paper(args) -> None:
    """Fill the tables of the technical report from saved files. The prose is written by hand."""
    text = args.paper.read_text(encoding="utf-8")
    harm = json.loads(args.harm.read_text(encoding="utf-8"))
    text = report.fill(text, "harm", report.harm_markdown(harm))
    if args.run:
        result, tables = report.build(
            args.run, load_sentences(), load_glossary(args.glossary), harm["threshold"]
        )
        body = report.paper_results(result, tables)
        if args.second:
            second, _ = report.build(
                args.second, load_sentences(), load_glossary(args.glossary), harm["threshold"]
            )
            body += "\n" + report.compare_runs(result, second, args.second.name)
        text = report.fill(text, "results", body)
    args.paper.write_text(text, encoding="utf-8")
    print(f"Filled {args.paper}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="devspeech", description=__doc__)
    commands = parser.add_subparsers(required=True, metavar="command")

    def add(name, function, help_, *, glossary=False, threshold=False):
        command = commands.add_parser(name, help=help_)
        command.set_defaults(function=function)
        if glossary:
            command.add_argument("--glossary", type=Path, default=GLOSSARY)
        if threshold:
            command.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
        return command

    add("check", check, "validate the sentences and the glossary", glossary=True)

    command = add("record", record, "open the local recording page")
    command.add_argument("--speaker", required=True, help="a code such as hei or s02, not a name")
    command.add_argument("--split", choices=("test", "tune"), default="test")
    command.add_argument("--out", type=Path, default=ROOT / "recordings")
    command.add_argument("--port", type=int, default=8931)

    command = add("run", run, "transcribe the recordings with local models")
    command.add_argument("--audio", type=Path, default=ROOT / "recordings")
    command.add_argument("--out", type=Path, help="reuse a folder to add models to it")
    names = ["whisper-large-v3-turbo", "phowhisper-medium", "qwen3-asr-1.7b"]
    command.add_argument("--models", nargs="+", choices=names, default=names)

    command = add("tune", tune, "compare thresholds on tuning speakers only", glossary=True)
    command.add_argument("run", type=Path)

    command = add("report", write_report, "score a run", glossary=True, threshold=True)
    command.add_argument("run", type=Path)

    add("correct", fix, "correct text from standard input", glossary=True, threshold=True)

    command = add("harm", harm, "test correction on plain text", glossary=True, threshold=True)
    command.add_argument("text", type=Path)
    command.add_argument("--out", type=Path, help="also save the changes as JSON")

    command = add("paper", paper, "fill the technical report from saved results", glossary=True)
    command.add_argument("run", type=Path, nargs="?", help="a run on human speech")
    command.add_argument("--second", type=Path, help="a run on a changed copy, to compare")
    command.add_argument("--harm", type=Path, default=HARM)
    command.add_argument("--paper", type=Path, default=PAPER)

    args = parser.parse_args(argv)
    try:
        args.function(args)
    except (ValueError, FileNotFoundError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0
