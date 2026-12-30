"""Turn a transcript into comparable tokens.

The same function runs on the reference and on the model output, so a model is not punished for
writing "ba" instead of "3" or "config chấm yaml" instead of "config.yaml".
The rules are explained in docs/conventions.md.
"""

import re
import unicodedata

# Old and new tone placement: "xoá" and "xóa" are the same word.
_TONE_PAIRS = {
    "oà": "òa", "oá": "óa", "oả": "ỏa", "oã": "õa", "oạ": "ọa",
    "oè": "òe", "oé": "óe", "oẻ": "ỏe", "oẽ": "õe", "oẹ": "ọe",
    "uỳ": "ùy", "uý": "úy", "uỷ": "ủy", "uỹ": "ũy", "uỵ": "ụy",
}  # fmt: skip
_TONE_RE = re.compile(r"(?<!q)(" + "|".join(_TONE_PAIRS) + r")\b")

# A speaker may say the separator inside a path or a name. It is dropped on both sides.
_SPOKEN_SEPARATORS = re.compile(
    r"\b(gạch chéo|gạch ngang|gạch dưới|gạch nối|xuyệt|xoẹt|slash|underscore|hyphen)\b"
)

_DIGITS = {
    "không": 0, "một": 1, "mốt": 1, "hai": 2, "ba": 3, "bốn": 4, "tư": 4, "năm": 5,
    "lăm": 5, "nhăm": 5, "sáu": 6, "bảy": 7, "bẩy": 7, "tám": 8, "chín": 9,
}  # fmt: skip
_SCALES = {"nghìn": 1_000, "ngàn": 1_000, "triệu": 1_000_000}
_CAN_START = {"một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "bẩy", "tám", "chín", "mười"}
_NUMBER_WORDS = set(_DIGITS) | set(_SCALES) | {"mười", "mươi", "trăm", "linh", "lẻ"}


def _cardinal(words: list[str]) -> int:
    """Read a spoken number such as "ba trăm hai mươi lăm"."""
    total = group = 0
    digit = None
    for word in words:
        if word in _DIGITS:
            digit = (digit or 0) * 10 + _DIGITS[word]  # "hai lăm" is 25
        elif word == "mười":
            group, digit = group + 10, None
        elif word == "mươi":
            group, digit = group + (digit or 1) * 10, None
        elif word == "trăm":
            group, digit = group + (1 if digit is None else digit) * 100, None
        elif word in _SCALES:
            total, group, digit = total + (group + (digit or 0) or 1) * _SCALES[word], 0, None
    return total + group + (digit or 0)


def _numbers_to_digits(tokens: list[str]) -> list[str]:
    out, i = [], 0
    while i < len(tokens):
        if tokens[i] not in _CAN_START:
            out.append(tokens[i])
            i += 1
            continue
        j = i
        while j < len(tokens) and tokens[j] in _NUMBER_WORDS:
            j += 1
        run = tokens[i:j]
        tail = []
        # "không" also means "not": keep it as a word at the end of a short run ("ba không").
        if run[-1] == "không" and len(run) < 3:
            tail = [run.pop()]
        if all(word in _DIGITS for word in run):
            out.append("".join(str(_DIGITS[word]) for word in run))  # "tám không tám không"
        else:
            out.append(str(_cardinal(run)))
        out += tail
        i = j
    return out


def canonical(text: str) -> list[str]:
    """Lower-case tokens without punctuation, with one spelling for numbers and dots in names."""
    text = unicodedata.normalize("NFC", text).lower()
    text = _TONE_RE.sub(lambda m: _TONE_PAIRS[m[1]], text)
    text = text.replace("%", " phần trăm ")
    text = re.sub(r"\.(?=\w)", " chấm ", text)  # config.yaml, 3.12, .env
    text = re.sub(r"[\W_]+", " ", text)
    text = _SPOKEN_SEPARATORS.sub(" ", text)
    tokens = ["chấm" if token == "dot" else token for token in text.split()]
    return _numbers_to_digits(tokens)


_ONSET = "ngh|ng|nh|gh|gi|kh|ph|qu|th|tr|ch|b|c|d|đ|g|h|k|l|m|n|p|r|s|t|v|x|"
_OPEN_RIMES = (
    "a ă â e ê i o ô ơ u ư y ai ao au ay âu ây eo êu ia iêu iu oa oai oay oe oi ôi ơi oeo ua ui "
    "uây uê uôi uơ uy uya uyu ưa ưi ươi ươu ưu yêu ya "
    "am ăm âm em êm im om ôm ơm um iêm oam oăm uôm ươm yêm "
    "an ăn ân en ên in on ôn ơn un iên oan oăn oen uân uên uôn uyên ươn yên uyn "
    "ang ăng âng eng ong ông ung ưng iêng oang oăng uâng uông ương anh ênh inh oanh uynh uênh"
).split()  # fmt: skip
_STOP_RIMES = (
    "ap ăp âp ep êp ip op ôp ơp up iêp oap ươp at ăt ât et êt it ot ôt ơt ut ưt iêt oat oăt oet "
    "uât uôt uyêt uyt ươt yêt ac ăc âc ec oc ôc uc ưc iêc oac oăc uôc ươc ach êch ich oach uych "
    "uêch"
).split()  # fmt: skip
_OPEN_RE = re.compile(f"({_ONSET})({'|'.join(_OPEN_RIMES)})")
_STOP_RE = re.compile(f"({_ONSET})({'|'.join(_STOP_RIMES)})")
_TONES = {"\u0300", "\u0301", "\u0303", "\u0309", "\u0323"}


def is_vietnamese_syllable(token: str) -> bool:
    """True when the token follows Vietnamese spelling rules ("tết" does, "test" does not)."""
    decomposed = unicodedata.normalize("NFD", token.lower())
    tones = [c for c in decomposed if c in _TONES]
    base = unicodedata.normalize("NFC", "".join(c for c in decomposed if c not in _TONES))
    if len(tones) > 1:
        return False
    if _STOP_RE.fullmatch(base):  # syllables ending in p, t, c, ch only take sắc or nặng
        return tones in (["\u0301"], ["\u0323"])
    return bool(_OPEN_RE.fullmatch(base))
