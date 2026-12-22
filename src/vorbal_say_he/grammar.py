"""Hebrew grammar for spoken numbers.

Turns a number into a list of word *tokens* in the order they are spoken. A token names
a word, not a file: ``SoundSet`` (``sounds.py``) maps tokens to the recordings you have.

Tokens
------
``zero``                     אפס
``f1`` .. ``f19``            1-19, feminine (אחת, שתיים ... תשע עשרה)
``m1`` .. ``m19``            1-19, masculine (אחד, שניים ... תשעה עשר)
``20`` .. ``90``             tens (עשרים ... תשעים)
``100`` .. ``900``           hundreds (מאה, מאתיים, שלוש מאות ...)
``1000`` .. ``10000``        whole thousands (אלף, אלפיים, שלושת אלפים ... עשרת אלפים)
``100000`` .. ``900000``     whole hundreds of thousands (מאה אלף ... תשע מאות אלף)
``thousand``                 אלף, after a count of 11 or more (אחד עשר אלף)
``million`` / ``million2``   מיליון / שני מיליון
``and_ve`` ``and_u`` ``and_va``  the conjunction ו, pronounced וְ, וּ or וַ
``shtei`` / ``shnei``        construct "two" before a noun (שתי, שני)
``shekel`` ``shekels`` ``agora`` ``agorot``  currency words
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

FEMININE = "f"
MASCULINE = "m"
MAX_NUMBER = 999_999_999

# Which form of ו the next word takes. וּ before a shva and before ב, מ, פ; וְ otherwise.
# Keyed by the first token of the word that follows. The formal rule also gives וַ before a
# hataf patah (וַחֲמִשִּׁים), but on a phone line it sounds wrong: people say וְחמישים. So וַ
# is never chosen; the and_va token stays only for sound sets that want it.
_AND_U = frozenset(
    "f2 f8 f12 f13 f17 f18 f19 m2 m3 m8 m12 m13 m18 30 80 100 200 300 700 800 900 "
    "3000 8000 100000 200000 300000 700000 800000 900000 shtei shnei million million2".split()
)
_AND_VA: frozenset[str] = frozenset()


def and_token(next_token: str) -> str:
    """The form of ו ("and") that comes before ``next_token``."""
    if next_token in _AND_U:
        return "and_u"
    if next_token in _AND_VA:
        return "and_va"
    return "and_ve"


def _check_gender(gender: str) -> None:
    if gender not in (FEMININE, MASCULINE):
        raise ValueError("gender must be 'f' or 'm'")


def _below_1000(n: int, gender: str) -> list[list[str]]:
    """The spoken parts of 1-999: hundreds, tens, units (or 11-19) as separate parts."""
    parts: list[list[str]] = []
    hundreds, rest = divmod(n, 100)
    if hundreds:
        parts.append([str(hundreds * 100)])
    if rest:
        if rest < 20:
            parts.append([f"{gender}{rest}"])
        else:
            tens, units = divmod(rest, 10)
            parts.append([str(tens * 10)])
            if units:
                parts.append([f"{gender}{units}"])
    return parts


def _join(parts: list[list[str]]) -> list[str]:
    """Joins parts, with ו before the last one: מאה עשרים וחמש."""
    out: list[str] = []
    for i, part in enumerate(parts):
        if i and i == len(parts) - 1:
            out.append(and_token(part[0]))
        out.extend(part)
    return out


def number_tokens(n: int, gender: str = FEMININE) -> list[str]:
    """Tokens for a whole number from 0 to 999,999,999.

    ``gender`` is the grammatical gender of what is counted. Use ``'f'`` (the default) for
    a bare number, as when counting or reading a code, and ``'m'`` for masculine nouns.
    Thousands and millions are always counted in the masculine, as Hebrew requires.
    """
    _check_gender(gender)
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an int")
    if not 0 <= n <= MAX_NUMBER:
        raise ValueError(f"n must be between 0 and {MAX_NUMBER:,}")
    if n == 0:
        return ["zero"]

    millions, rest = divmod(n, 1_000_000)
    thousands, rest = divmod(rest, 1000)
    parts: list[list[str]] = []

    if millions == 1:
        parts.append(["million"])
    elif millions == 2:
        parts.append(["million2"])
    elif millions:
        parts.append(_join(_below_1000(millions, MASCULINE)) + ["million"])

    if thousands and (thousands <= 10 or thousands % 100 == 0):
        parts.append([str(thousands * 1000)])
    elif thousands:
        parts.append(_join(_below_1000(thousands, MASCULINE)) + ["thousand"])

    parts.extend(_below_1000(rest, gender))
    return _join(parts)


def digits_tokens(text: str) -> list[str]:
    """Tokens for reading digits one by one, such as a phone number or a code.

    Spaces, hyphens, dots and a leading plus sign are skipped. Digits are read in the
    feminine, as Hebrew speakers read numbers aloud: אפס חמש שתיים.
    """
    out: list[str] = []
    for ch in str(text):
        if ch in " -.+()":
            continue
        if not ch.isdigit() or not ch.isascii():
            raise ValueError(f"not a digit: {ch!r}")
        out.append("zero" if ch == "0" else f"f{ch}")
    if not out:
        raise ValueError("no digits to read")
    return out


def money_tokens(amount: int | float | str | Decimal) -> list[str]:
    """Tokens for an amount in shekels, rounded to whole agorot.

    ``12.3`` is "שנים עשר שקלים ושלושים אגורות", ``1`` is "שקל אחד", ``2`` is "שני שקלים",
    ``0.5`` is "חמישים אגורות".
    """
    try:
        value = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise ValueError(f"not an amount: {amount!r}") from None
    if value < 0:
        raise ValueError("amount must not be negative")
    shekels = int(value)
    agorot = int((value - shekels) * 100)
    if shekels > MAX_NUMBER:
        raise ValueError(f"amount must be below {MAX_NUMBER + 1:,}")

    out: list[str] = []
    if shekels or not agorot:
        if shekels == 0:
            out = ["zero", "shekels"]
        elif shekels == 1:
            out = ["shekel", "m1"]
        elif shekels == 2:
            out = ["shnei", "shekels"]
        else:
            out = number_tokens(shekels, MASCULINE) + ["shekels"]

    if agorot:
        if agorot == 1:
            part = ["agora", "f1"]
        elif agorot == 2:
            part = ["shtei", "agorot"]
        else:
            part = number_tokens(agorot, FEMININE) + ["agorot"]
        if out:
            out.append(and_token(part[0]))
        out.extend(part)
    return out


# --- Text, for logs, tests and checking what will be played -------------------------------

_FEM = "אחת שתיים שלוש ארבע חמש שש שבע שמונה תשע עשר".split()
_FEM_TEENS = [w + " עשרה" for w in "אחת שתים שלוש ארבע חמש שש שבע שמונה תשע".split()]
_MASC = "אחד שניים שלושה ארבעה חמישה שישה שבעה שמונה תשעה עשרה".split()
_MASC_TEENS = [w + " עשר" for w in "אחד שנים שלושה ארבעה חמישה שישה שבעה שמונה תשעה".split()]
_TENS = "עשרים שלושים ארבעים חמישים שישים שבעים שמונים תשעים".split()
_HUNDREDS = ["מאה", "מאתיים"] + [w + " מאות" for w in "שלוש ארבע חמש שש שבע שמונה תשע".split()]
_THOUSANDS = ["אלף", "אלפיים"] + [
    w + " אלפים" for w in "שלושת ארבעת חמשת ששת שבעת שמונת תשעת עשרת".split()
]

TEXT: dict[str, str] = {
    "zero": "אפס",
    "thousand": "אלף",
    "million": "מיליון",
    "million2": "שני מיליון",
    "shtei": "שתי",
    "shnei": "שני",
    "shekel": "שקל",
    "shekels": "שקלים",
    "agora": "אגורה",
    "agorot": "אגורות",
}
for _i, _w in enumerate(_FEM + _FEM_TEENS, 1):
    TEXT[f"f{_i}"] = _w
for _i, _w in enumerate(_MASC + _MASC_TEENS, 1):
    TEXT[f"m{_i}"] = _w
for _i, _w in enumerate(_TENS, 2):
    TEXT[str(_i * 10)] = _w
for _i, _w in enumerate(_HUNDREDS, 1):
    TEXT[str(_i * 100)] = _w
    TEXT[str(_i * 100_000)] = _w + " אלף"
for _i, _w in enumerate(_THOUSANDS, 1):
    TEXT[str(_i * 1000)] = _w


def to_text(tokens: list[str]) -> str:
    """The Hebrew text of ``tokens``, such as "אלף מאתיים וחמישים"."""
    words: list[str] = []
    pending_and = False
    for token in tokens:
        if token.startswith("and_"):
            pending_and = True
            continue
        word = TEXT[token]
        words.append("ו" + word if pending_and else word)
        pending_and = False
    return " ".join(words)
