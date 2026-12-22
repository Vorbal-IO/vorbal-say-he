"""Maps word tokens to recording files."""

from __future__ import annotations

from typing import Iterable, Mapping
from urllib.parse import quote


class MissingSoundError(LookupError):
    """Raised when the tokens need a word that the sound set has no recording for."""

    def __init__(self, tokens: list[str]):
        self.tokens = tokens
        super().__init__("no recording for: " + ", ".join(tokens))


class SoundSet:
    """A set of recordings: which file says each word.

    ``files`` maps a token to a file name without its extension, or to ``None`` when the
    set has no recording for that word yet.
    """

    def __init__(self, files: Mapping[str, str | None], extension: str = ".mp3"):
        self._files = dict(files)
        self.extension = extension

    def with_files(self, files: Mapping[str, str | None]) -> "SoundSet":
        """A copy with some words added or replaced, for example newly recorded ones."""
        return SoundSet({**self._files, **files}, self.extension)

    def missing(self, tokens: Iterable[str]) -> list[str]:
        """The tokens in ``tokens`` that have no recording, without repeats."""
        out: list[str] = []
        for token in tokens:
            if self._files.get(token) is None and token not in out:
                out.append(token)
        return out

    def files(self, tokens: Iterable[str]) -> list[str]:
        """File names, with extension, in playing order."""
        tokens = list(tokens)
        missing = self.missing(tokens)
        if missing:
            raise MissingSoundError(missing)
        return [self._files[t] + self.extension for t in tokens]

    def urls(self, tokens: Iterable[str], base_url: str) -> list[str]:
        """Full URLs of the recordings, for a playback request."""
        base = base_url.rstrip("/") + "/"
        return [base + quote(name) for name in self.files(tokens)]


def _asterisk_he() -> dict[str, str | None]:
    files: dict[str, str | None] = {"zero": "0"}
    for i in range(1, 20):
        files[f"f{i}"] = f"f-{i:02d}"
        files[f"m{i}"] = f"m-{i:02d}"
    for i in range(2, 10):
        files[str(i * 10)] = str(i * 10)
    for i in range(1, 10):
        files[str(i * 100)] = str(i * 100)
        files[str(i * 1000)] = f"{i}k"
        files[str(i * 100_000)] = f"{i * 100}k"
    files.update(
        {
            "10000": "10k",
            "thousand": "1k",
            "million": "million",
            "million2": "2m",
            "and_ve": "ve",
            "and_u": "uu",
            "and_va": "va",
            # The set's "shtei" says שתיים (it is the same recording as "2"); "shtay" says שתי.
            "shtei": "shtay",
            # Not in the Asterisk set. Taken from the FreeSWITCH Hebrew set "Daniel"
            # (digits/shney, currency/shekel, shekels, agora, agorot), a different speaker.
            "shnei": "shnei",
            "shekel": "shekel",
            "shekels": "shkalim",
            "agora": "agora",
            "agorot": "agorot",
        }
    )
    return files


ASTERISK_HE = SoundSet(_asterisk_he(), extension=".wav")
"""The Hebrew Asterisk sounds (asterisk-hebrew 1.0.5, Noam Aviram and Nir Simionovich, CC BY-ND 3.0).

Expects the files as converted in ``sounds-asterisk-he/``: 8 kHz mono 16-bit WAV, one per
word, named after the Asterisk file. Covers every number up to 999,999,999 in both genders,
digits, and shekel amounts. The Asterisk set has no currency words and no masculine
construct "two" (שני); those five words come from the FreeSWITCH Hebrew set "Daniel",
recorded by a different speaker.
"""
