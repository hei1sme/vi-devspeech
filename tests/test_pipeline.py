"""From saved transcripts to a report, without any model."""

import json

import pytest

from devspeech.cli import main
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
