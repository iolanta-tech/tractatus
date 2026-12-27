from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

import typer

from jeeves.book import _computer_fonts, print_book


class BookTest(unittest.TestCase):
    def test_a_font_of_the_computer_is_named(self):
        pdf = b"/FontName /AAAAAA+EBGaramond-Regular\n/FontName /BAAAAA+LiberationSerif"
        self.assertEqual(_computer_fonts(pdf), ["LiberationSerif"])

    def test_an_edition_becomes_a_book(self):
        with TemporaryDirectory() as directory:
            print_book(["german"], Path(directory))
            [book] = Path(directory).iterdir()
            self.assertEqual(book.name, "tractatus-german.pdf")
            pdf = book.read_bytes()
        self.assertEqual(_computer_fonts(pdf), [])
        pages = re.findall(rb"/MediaBox \[0 0 (\S+) (\S+)\]", pdf)
        self.assertGreater(len(pages), 100)
        for width, height in pages:
            self.assertAlmostEqual(float(width) / float(height), 3 / 4, delta=0.01)

    def test_an_unknown_edition_is_refused(self):
        with TemporaryDirectory() as directory, self.assertRaisesRegex(typer.BadParameter, "klingon"):
            print_book(["klingon"], Path(directory))


if __name__ == "__main__":
    unittest.main()
