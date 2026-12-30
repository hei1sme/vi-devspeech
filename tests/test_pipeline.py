"""From saved transcripts to a report, without any model."""

import json

import pytest

from devspeech import models
from devspeech.cli import PAPER, main
from devspeech.data import load_clips, load_sentences, write_jsonl, write_speaker

SENTENCES = load_sentences()


def make_run(folder, speakers, synthetic=False):
    rows = [
        {"speaker": s["speaker"], "id": i, "text": SENTENCES[i].text.replace("commit", "com mít")}
        for s in speakers
        for i in SENTENCES
    ]
    write_jsonl(folder / "fake.jsonl", rows)
    model = {"name": "fake", "licence": "none", "device": "cpu", "peak_vram_gb": None,
             "median_latency_ms": 1, "times_real_time": 1.0}  # fmt: skip
    meta = {"synthetic": synthetic, "speakers": speakers, "models": [model]}
    (folder / "meta.json").write_text(json.dumps(meta), encoding="utf-8")


def test_report_on_one_speaker(tmp_path):
    make_run(tmp_path, [{"speaker": "hei", "split": "test"}])
    assert main(["report", str(tmp_path)]) == 0
    text = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "one speaker only" in text
    assert "Synthetic speech" not in text
    model = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))["models"]["fake"]
    assert model["clips"] == 80  # test sentences only
    assert model["raw"]["term_recall"]["numerator"] == 119  # "commit" is said twice
    assert model["corrected"]["term_recall"]["numerator"] == 121
    assert model["correction"]["clips_without_terms_made_worse"] == 0


def test_tuning_speakers_stay_out_of_the_report_and_test_speakers_out_of_tuning(tmp_path, capsys):
    make_run(tmp_path, [{"speaker": "a", "split": "tune"}, {"speaker": "b", "split": "test"}], True)
    assert main(["report", str(tmp_path)]) == 0
    result = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert list(result["models"]["fake"]["by_speaker"]) == ["b"]
    assert "Synthetic speech" in (tmp_path / "report.md").read_text(encoding="utf-8")
    capsys.readouterr()
    assert main(["tune", str(tmp_path)]) == 0
    assert "20 transcripts from tuning speakers ['a']" in capsys.readouterr().out


def test_tuning_without_a_tuning_speaker_stops(tmp_path):
    make_run(tmp_path, [{"speaker": "hei", "split": "test"}])
    with pytest.raises(SystemExit, match="never used for tuning"):
        main(["tune", str(tmp_path)])


def test_human_and_synthetic_speech_cannot_be_mixed(tmp_path):
    for name, kind in (("a", "human"), ("b", "synthetic")):
        write_speaker(tmp_path / name, kind=kind, split="test")
        (tmp_path / name / "001.wav").touch()
    with pytest.raises(ValueError, match="mixes"):
        load_clips(tmp_path)


def test_running_models_one_by_one_builds_one_comparison(tmp_path, monkeypatch):
    def fake(spec, clips, out):
        rows = [
            {"speaker": c.speaker, "id": c.sentence_id, "text": SENTENCES[c.sentence_id].text}
            for c in clips
        ]
        write_jsonl(out / f"{spec.name}.jsonl", rows)
        return {"name": spec.name, "licence": spec.licence, "device": "cpu", "peak_vram_gb": None,
                "median_latency_ms": 1, "times_real_time": 1.0}  # fmt: skip

    monkeypatch.setattr(models, "run_model", fake)
    audio, out = tmp_path / "audio", tmp_path / "out"
    write_speaker(audio / "hei", kind="human", split="test")
    (audio / "hei" / "021.wav").touch()
    for name in ("phowhisper-medium", "qwen3-asr-1.7b", "phowhisper-medium"):
        assert main(["run", "--audio", str(audio), "--out", str(out), "--models", name]) == 0
    assert main(["report", str(out)]) == 0
    result = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert set(result["models"]) == {"phowhisper-medium", "qwen3-asr-1.7b"}

    write_speaker(audio / "s02", kind="human", split="test")
    (audio / "s02" / "021.wav").touch()
    with pytest.raises(SystemExit, match="other speakers"):
        main(["run", "--audio", str(audio), "--out", str(out), "--models", "qwen3-asr-1.7b"])


def test_report_lists_missed_terms_and_what_was_written(tmp_path):
    make_run(tmp_path, [{"speaker": "hei", "split": "test"}])
    main(["report", str(tmp_path)])
    text = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "| `commit` | missed 2 of 2, 0 after correction: `com mít` |" in text
    assert "No clip got worse." in text


def test_technical_report_takes_human_speech_only(tmp_path):
    paper = tmp_path / "paper.md"
    paper.write_text(PAPER.read_text(encoding="utf-8"), encoding="utf-8")
    for name, synthetic in (("human", False), ("synth", True)):
        (tmp_path / name).mkdir()
        make_run(tmp_path / name, [{"speaker": "hei", "split": "test"}], synthetic)

    original = paper.read_text(encoding="utf-8")
    assert main(["paper", str(tmp_path / "synth"), "--paper", str(paper)]) == 1
    assert paper.read_text(encoding="utf-8") == original

    for _ in range(2):  # filling twice gives the same text
        assert main(["paper", str(tmp_path / "human"), "--paper", str(paper)]) == 0
    filled = paper.read_text(encoding="utf-8")
    assert "Not measured yet" not in filled
    human = str(tmp_path / "human")
    assert main(["paper", human, "--second", human, "--paper", str(paper)]) == 0
    assert "### Second run: human" in paper.read_text(encoding="utf-8")
    assert filled.count("### Which terms go wrong") == 1
    assert "one speaker only" in filled
    assert "## 6. Limits" in filled


def test_harm_table_in_the_technical_report_matches_the_saved_file(tmp_path):
    paper = tmp_path / "paper.md"
    original = PAPER.read_text(encoding="utf-8")
    paper.write_text(original, encoding="utf-8")
    assert main(["paper", "--paper", str(paper)]) == 0
    assert paper.read_text(encoding="utf-8") == original


def test_harm_saves_every_change(tmp_path):
    text, out = tmp_path / "text.txt", tmp_path / "harm.json"
    text.write_text("sửa com mít này\n\nhôm nay trời đẹp\n", encoding="utf-8")
    assert main(["harm", str(text), "--out", str(out)]) == 0
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert (saved["lines"], saved["changed"]) == (2, 1)
    assert saved["changes"] == [{"before": "com mít", "after": "commit", "rule": "glossary"}]


def test_runaway_output_is_named_and_wer_is_also_shown_without_it(tmp_path):
    make_run(tmp_path, [{"speaker": "hei", "split": "test"}])
    rows = [json.loads(line) for line in (tmp_path / "fake.jsonl").read_text("utf-8").splitlines()]
    for row in rows:
        row["text"] = "có " * 400 if row["id"] == "022" else row["text"]
    write_jsonl(tmp_path / "fake.jsonl", rows)
    main(["report", str(tmp_path)])
    text = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "**fake ran away** on sentence 022" in text
    assert "có " * 20 not in text


def test_report_names_the_kind_of_error(tmp_path):
    make_run(tmp_path, [{"speaker": "hei", "split": "test"}])
    main(["report", str(tmp_path)])
    result = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    # Both "commit" were written as "com mít", which could be Vietnamese.
    assert result["models"]["fake"]["error_kinds"] == {"vietnamese": 2}
    assert [term.lower() for term in result["missed_by_every_model"]] == ["commit"] * 2
