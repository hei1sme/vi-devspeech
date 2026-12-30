import pytest

from devspeech.correct import correct, load_glossary
from devspeech.data import GLOSSARY, load_sentences

glossary = load_glossary(GLOSSARY)


@pytest.mark.parametrize(
    ("heard", "expected"),
    [
        ("dùng type script và git hub", "dùng TypeScript và GitHub"),
        ("sửa com mít này", "sửa commit này"),
        ("lỗi ở bachend", "lỗi ở backend"),
        ("Tạo pun ri quét.", "Tạo pull request."),
        ("Commit đi", "Commit đi"),
    ],
)
def test_fixes(heard, expected):
    assert correct(heard, glossary)[0] == expected


@pytest.mark.parametrize(
    "text",
    [
        "Tết này cả nhà về quê",
        "Ăn cơm, mít để tráng miệng",  # a comma separates two words
        "viết comment cho hàm này",  # English, but not a glossary term
        "sửa package.json",  # case matters in a file name
    ],
)
def test_leaves_alone(text):
    assert correct(text, glossary) == (text, [])


def test_reference_sentences_are_never_damaged():
    """A perfect transcript must stay perfect, with or without English terms."""
    for sentence in load_sentences().values():
        assert correct(sentence.text, glossary)[0] == sentence.text


def test_correcting_twice_changes_nothing_more():
    once, _ = correct("sửa com mít rồi đi ploi bachend", glossary)
    assert correct(once, glossary) == (once, [])


def test_glossary_rejects_a_plain_vietnamese_word(tmp_path):
    path = tmp_path / "glossary.tsv"
    path.write_text("test\ttết\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Vietnamese word"):
        load_glossary(path)
