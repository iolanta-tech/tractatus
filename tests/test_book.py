from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from playwright.sync_api import sync_playwright
import typer

from jeeves.book import _computer_fonts, _is_shrunk, print_book


class BookTest(unittest.TestCase):
    def test_a_font_of_the_computer_is_named(self):
        pdf = b"/FontName /AAAAAA+EBGaramond-Regular\n/FontName /BAAAAA+LiberationSerif"
        self.assertEqual(_computer_fonts(pdf), ["LiberationSerif"])

    def test_a_shrunk_page_is_found(self):
        # Chromium shrinks a page when something is wider than its text area.
        with sync_playwright() as playwright, playwright.chromium.launch() as browser:
            page = browser.new_page()
            for width, shrunk in (("100mm", False), ("170mm", True)):
                with self.subTest(width=width):
                    page.set_content(
                        "<style>@page { size: 180mm 240mm; margin: 20mm }</style>"
                        f'<div style="width: {width}; background: red">words</div>'
                    )
                    self.assertEqual(_is_shrunk(page.pdf(prefer_css_page_size=True, print_background=True)), shrunk)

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
