import json
import unittest
from unittest import mock

from vorbal_say_he import (
    ASTERISK_HE,
    MissingSoundError,
    digits_tokens,
    money_tokens,
    number_tokens,
    play,
    playback_body,
    to_text,
)
from vorbal_say_he.grammar import TEXT

NUMBERS_F = {
    0: "אפס",
    1: "אחת",
    2: "שתיים",
    10: "עשר",
    11: "אחת עשרה",
    15: "חמש עשרה",
    20: "עשרים",
    21: "עשרים ואחת",
    28: "עשרים ושמונה",
    100: "מאה",
    101: "מאה ואחת",
    108: "מאה ושמונה",
    120: "מאה ועשרים",
    125: "מאה עשרים וחמש",
    200: "מאתיים",
    999: "תשע מאות תשעים ותשע",
    1000: "אלף",
    1001: "אלף ואחת",
    1100: "אלף ומאה",
    1250: "אלף מאתיים וחמישים",
    2000: "אלפיים",
    2002: "אלפיים ושתיים",
    2500: "אלפיים וחמש מאות",
    3021: "שלושת אלפים עשרים ואחת",
    10000: "עשרת אלפים",
    10500: "עשרת אלפים וחמש מאות",
    11000: "אחד עשר אלף",
    21000: "עשרים ואחד אלף",
    25300: "עשרים וחמישה אלף ושלוש מאות",
    100000: "מאה אלף",
    101000: "מאה ואחד אלף",
    125500: "מאה עשרים וחמישה אלף וחמש מאות",
    300000: "שלוש מאות אלף",
    1000000: "מיליון",
    1000001: "מיליון ואחת",
    1500000: "מיליון וחמש מאות אלף",
    2000000: "שני מיליון",
    3000000: "שלושה מיליון",
    12345678: "שנים עשר מיליון שלוש מאות ארבעים וחמישה אלף שש מאות שבעים ושמונה",
    999999999: "תשע מאות תשעים ותשעה מיליון תשע מאות תשעים ותשעה אלף תשע מאות תשעים ותשע",
}

NUMBERS_M = {
    1: "אחד",
    2: "שניים",
    3: "שלושה",
    12: "שנים עשר",
    21: "עשרים ואחד",
    105: "מאה וחמישה",
    1003: "אלף ושלושה",
}

MONEY = {
    0: "אפס שקלים",
    1: "שקל אחד",
    2: "שני שקלים",
    3: "שלושה שקלים",
    21: "עשרים ואחד שקלים",
    "0.5": "חמישים אגורות",
    "0.01": "אגורה אחת",
    "1.01": "שקל אחד ואגורה אחת",
    "2.02": "שני שקלים ושתי אגורות",
    "12.30": "שנים עשר שקלים ושלושים אגורות",
    "99.99": "תשעים ותשעה שקלים ותשעים ותשע אגורות",
    "1250.5": "אלף מאתיים וחמישים שקלים וחמישים אגורות",
    "0.005": "אגורה אחת",
}


class NumberText(unittest.TestCase):
    def test_feminine(self):
        for n, text in NUMBERS_F.items():
            with self.subTest(n=n):
                self.assertEqual(to_text(number_tokens(n)), text)

    def test_masculine(self):
        for n, text in NUMBERS_M.items():
            with self.subTest(n=n):
                self.assertEqual(to_text(number_tokens(n, "m")), text)

    def test_money(self):
        for amount, text in MONEY.items():
            with self.subTest(amount=amount):
                self.assertEqual(to_text(money_tokens(amount)), text)

    def test_digits(self):
        self.assertEqual(
            to_text(digits_tokens("052-123 4560")),
            "אפס חמש שתיים אחת שתיים שלוש ארבע חמש שש אפס",
        )

    def test_every_number_has_text_and_one_conjunction_per_group(self):
        for n in list(range(0, 3000)) + [10**6 + k for k in range(0, 2000, 7)] + [999_999_999]:
            tokens = number_tokens(n)
            text = to_text(tokens)  # raises KeyError on an unknown token
            self.assertNotIn("  ", text)
            self.assertFalse(tokens[0].startswith("and_"), n)
            self.assertFalse(tokens[-1].startswith("and_"), n)


class Conjunction(unittest.TestCase):
    def test_forms(self):
        cases = {
            120: ["100", "and_ve", "20"],
            1250: ["1000", "200", "and_ve", "50"],
            2500: ["2000", "and_ve", "500"],
            2002: ["2000", "and_u", "f2"],
            108: ["100", "and_u", "f8"],
            1100: ["1000", "and_u", "100"],
            105: ["100", "and_ve", "f5"],
        }
        for n, tokens in cases.items():
            with self.subTest(n=n):
                self.assertEqual(number_tokens(n), tokens)
        self.assertEqual(number_tokens(105, "m"), ["100", "and_ve", "m5"])

    def test_never_patah(self):
        # Nachman, 22.12.2026: וַחמישים sounds wrong on the line; people say וְחמישים.
        for n in range(0, 20000, 7):
            for gender in "fm":
                self.assertNotIn("and_va", number_tokens(n, gender))
        self.assertNotIn("and_va", money_tokens("1.5"))


class Errors(unittest.TestCase):
    def test_range_and_types(self):
        for bad in (-1, 1_000_000_000):
            with self.assertRaises(ValueError):
                number_tokens(bad)
        for bad in (1.5, "12", True):
            with self.assertRaises(TypeError):
                number_tokens(bad)
        with self.assertRaises(ValueError):
            number_tokens(5, "x")
        with self.assertRaises(ValueError):
            money_tokens("-3")
        with self.assertRaises(ValueError):
            money_tokens("abc")
        with self.assertRaises(ValueError):
            digits_tokens("12a")
        with self.assertRaises(ValueError):
            digits_tokens("٣")  # an Arabic-Indic digit is not read as 3


class AsteriskSet(unittest.TestCase):
    def test_numbers_need_no_missing_word(self):
        for n in list(range(0, 2100)) + [10**6, 2 * 10**6, 12_345_678, 999_999_999]:
            for gender in "fm":
                self.assertEqual(ASTERISK_HE.missing(number_tokens(n, gender)), [], n)

    def test_file_names(self):
        self.assertEqual(ASTERISK_HE.files(number_tokens(1250)), ["1k.wav", "200.wav", "ve.wav", "50.wav"])
        self.assertEqual(ASTERISK_HE.files(number_tokens(21000)), ["20.wav", "ve.wav", "m-01.wav", "1k.wav"])
        self.assertEqual(ASTERISK_HE.files(number_tokens(2_000_000)), ["2m.wav"])

    def test_money_needs_no_missing_word(self):
        # The five currency words come from the FreeSWITCH "Daniel" set; Nachman, 22.12.2026.
        for amount in ("0", "1", "2", "2.02", "0.01", "12.30", "99.99", "1250.5", "1000000"):
            self.assertEqual(ASTERISK_HE.missing(money_tokens(amount)), [], amount)
        self.assertEqual(
            ASTERISK_HE.files(money_tokens("2.02")),
            ["shnei.wav", "shkalim.wav", "uu.wav", "shtay.wav", "agorot.wav"],
        )

    def test_missing_sound_error(self):
        partial = ASTERISK_HE.with_files({"shekels": None, "agorot": None})
        with self.assertRaises(MissingSoundError) as ctx:
            partial.files(money_tokens("2.02"))
        self.assertEqual(ctx.exception.tokens, ["shekels", "agorot"])

    def test_with_files_fills_the_gap(self):
        full = ASTERISK_HE.with_files(
            {"shekel": "shekel", "shekels": "shkalim", "agora": "agora", "agorot": "agorot",
             "shtei": "shtei2", "shnei": "shnei"}
        )
        self.assertEqual(
            full.urls(money_tokens(1.5), "https://cdn.example.com/he/"),
            ["https://cdn.example.com/he/shekel.wav", "https://cdn.example.com/he/m-01.wav",
             "https://cdn.example.com/he/ve.wav", "https://cdn.example.com/he/50.wav",
             "https://cdn.example.com/he/agorot.wav"],
        )

    def test_every_token_has_text(self):
        for token in ASTERISK_HE._files:
            if not token.startswith("and_"):
                self.assertIn(token, TEXT)


class Playback(unittest.TestCase):
    def test_body(self):
        self.assertEqual(playback_body(["a.mp3", "b.mp3"]), {"type": "files", "urls": ["a.mp3", "b.mp3"]})
        with self.assertRaises(ValueError):
            playback_body([])

    def test_play_request(self):
        sent = {}

        class Resp:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return b'{"playback_id": "p1"}'

        def fake_urlopen(req, timeout):
            sent["url"], sent["method"] = req.full_url, req.get_method()
            sent["headers"], sent["body"] = dict(req.header_items()), json.loads(req.data)
            return Resp()

        with mock.patch("urllib.request.urlopen", fake_urlopen):
            out = play("KEY", "app_1", ["https://x/1.mp3"], session_uuid="s1", idempotency_key="k1")
        self.assertEqual(out, {"playback_id": "p1"})
        self.assertEqual(sent["url"], "https://api.vorbal.io/v1/apps/app_1/sessions/s1/playback/play")
        self.assertEqual(sent["method"], "POST")
        self.assertEqual(sent["headers"]["Authorization"], "Bearer KEY")
        self.assertEqual(sent["headers"]["Idempotency-key"], "k1")
        self.assertEqual(sent["body"], {"type": "files", "urls": ["https://x/1.mp3"]})

    def test_play_needs_one_target(self):
        with self.assertRaises(ValueError):
            play("K", "a", ["u"])
        with self.assertRaises(ValueError):
            play("K", "a", ["u"], session_uuid="s", room_id="r")


if __name__ == "__main__":
    unittest.main()
