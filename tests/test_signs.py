"""Check the key to the logical signs against the edition that it quotes."""

from html import unescape
from pathlib import Path
import re
import unittest

import yaml

from tractatus.signs import _DOTS, _SIGNS

# The saved transcription has characters where the key has TeX commands.
SIGNS = {
    r"\mathbin": "", r"\text": "", r"\sim": "~", r"\vee": "∨", r"\vert": "|", r"\supset": "⊃",
    r"\equiv": "≡", r"\exists": "∃", r"\xi": "ξ", "'": "’", r"\,": "", r"\;": "",
}


def normal(text):
    """Reduce HTML or TeX to the signs alone, without tags, braces and spaces."""
    text = unescape(re.sub(r"<[^>]+>", "", text))
    for command, sign in SIGNS.items():
        text = text.replace(command, sign)
    return re.sub(r"[\s{}]", "", text)


class SignsTest(unittest.TestCase):
    def test_each_remark_of_the_key_has_the_formula_that_the_key_quotes(self):
        edition = Path(__file__).resolve().parents[1] / "docs/editions/pears-mcguinness/en.yamlld"
        passages = yaml.load(edition.read_text(encoding="utf-8"), Loader=yaml.CSafeLoader)["passages"]
        remarks = {passage["number"]: normal(passage.get("text", "")) for passage in passages}
        quoted = [(sign, number) for sign, _, _, number in _SIGNS]
        quoted += [(formula, number) for formula, _, number in _DOTS]
        for formula, number in quoted:
            with self.subTest(remark=number, formula=formula):
                self.assertIn(normal(formula), remarks[number])


if __name__ == "__main__":
    unittest.main()
