import pytest

from devspeech.data import Sentence, Term
from devspeech.score import (
    count_terms,
    ratio,
    score_clip,
    term_recall,
    term_recall_change,
    wer,
    wer_change,
    word_errors,
    written_instead,
)


def sentence(text, *terms, id_="1"):
    return Sentence(id_, "test", "git", text, tuple(Term(t, "word") for t in terms), text)


@pytest.mark.parametrize(
    ("reference", "output", "errors"),
    [("a b c", "a b c", 0), ("a b c", "a x c", 1), ("a b c", "a c", 1), ("a", "a b c", 2),
     ("a b", "", 2)],
)  # fmt: skip
def test_word_errors(reference, output, errors):
    assert word_errors(reference.split(), output.split()) == errors


def test_long_terms_are_counted_first():
    found = count_terms("viết unit test rồi chạy test".split(), {("test",), ("unit", "test")})
    assert found == {("unit", "test"): 1, ("test",): 1}


def test_spacing_only_counts_in_the_loose_score():
    score = score_clip("a", sentence("dùng TypeScript", "TypeScript"), "dùng type script", [])
    [(_, exact, loose)] = score.hits
    assert (exact, loose) == (False, True)


def test_a_term_said_twice_must_be_heard_twice():
    score = score_clip("a", sentence("commit rồi commit", "commit", "commit"), "commit rồi", [])
    assert [exact for _, exact, _ in score.hits] == [True, False]


def test_inserted_terms_are_reported():
    score = score_clip("a", sentence("Tết này nghỉ"), "test này nghỉ", ["test"])
    assert score.inserted_terms == 1
    assert not score.has_terms


def test_ratio_value_and_interval():
    cells = [("a", str(i), i % 2, 1) for i in range(100)]
    estimate = ratio(cells)
    assert estimate.value == 0.5
    assert 0.38 < estimate.low < 0.45 < 0.55 < estimate.high < 0.62


def test_more_repeats_of_one_sentence_do_not_shrink_the_interval():
    """Ten speakers reading two sentences is not twenty independent results."""
    cells = [(f"s{s}", str(i), i, 1) for s in range(10) for i in range(2)]
    estimate = ratio(cells)
    assert (estimate.low, estimate.high) == (0, 1)


def test_ratio_without_data():
    assert ratio([]) is None
    assert ratio([("a", "1", 0, 0)]) is None


def test_metrics_on_clips():
    good = score_clip("a", sentence("sửa bug này", "bug", id_="1"), "sửa bug này", [])
    bad = score_clip("a", sentence("sửa bug này", "bug", id_="1"), "sửa bất này", [])
    assert wer([bad]).value == pytest.approx(1 / 3)
    assert term_recall([good]).value == 1
    assert term_recall([bad]).value == 0
    assert wer_change([bad], [good]).value == pytest.approx(-1 / 3)


def test_what_was_written_instead_of_each_term():
    said = sentence("gộp commit rồi chạy unit test và test lại", "commit", "unit test", "test")
    assert written_instead(said, "gộp comment rồi chạy unit test và tết lại") == [
        "comment", "unit test", "tết"]  # fmt: skip
    assert written_instead(sentence("tạo branch mới", "branch"), "tạo mới") == [""]


def test_term_recall_change_is_paired():
    said = sentence("sửa commit và branch", "commit", "branch")
    before = [score_clip("a", said, "sửa com mít và branch", [])]
    after = [score_clip("a", said, "sửa commit và branch", [])]
    assert term_recall_change(before, after).value == 0.5
    assert term_recall_change(after, before).value == -0.5
