import pytest

from devspeech.text import canonical, is_vietnamese_syllable


@pytest.mark.parametrize(
    ("written", "spoken"),
    [
        ("config.yaml", "config chấm yaml"),
        ("config.yaml", "Config dot YAML"),
        ("Python 3.12", "python ba chấm mười hai"),
        ("cổng 8080", "cổng tám không tám không"),
        ("cổng 8080", "cổng tám nghìn không trăm tám mươi"),
        ("lỗi 404", "lỗi bốn trăm linh bốn"),
        ("lỗi 500", "lỗi năm trăm"),
        ("cổng 3000", "cổng ba nghìn"),
        ("20 mục", "hai mươi mục"),
        ("25 mục", "hai lăm mục"),
        ("100 lần", "một trăm lần"),
        ("get_user_data", "get gạch dưới user gạch dưới data"),
        ("feature/login", "feature xuyệt login"),
        ("Xóa đi", "xoá đi"),
        (".env", "chấm env"),
    ],
)
def test_same_meaning_gives_same_tokens(written, spoken):
    assert canonical(written) == canonical(spoken)


def test_khong_as_not_stays_a_word():
    assert canonical("Mình không biết") == ["mình", "không", "biết"]
    assert canonical("cả ba không chạy") == ["cả", "3", "không", "chạy"]


def test_end_of_sentence_dot_is_not_spoken():
    assert canonical("Xong rồi.") == ["xong", "rồi"]


@pytest.mark.parametrize("word", ["tết", "nghiêng", "quyển", "cốt", "bút", "ăn", "gì", "yêu"])
def test_vietnamese_syllables(word):
    assert is_vietnamese_syllable(word)


@pytest.mark.parametrize("word", ["test", "commit", "log", "server", "cat", "push", "file"])
def test_english_words(word):
    assert not is_vietnamese_syllable(word)
