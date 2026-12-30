from base64 import b64encode
from collections import Counter
from io import BytesIO
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageChops
from pikepdf import Name, Pdf, PdfImage, Stream
from playwright.sync_api import sync_playwright
import typer
import yaml

from jeeves.book import _MARK, _MARK_REMARKS, _broken_remarks, _computer_fonts, _is_shrunk, _marks, _pdf, _with_jpeg, print_book

PLATES = yaml.safe_load(
    (Path(__file__).resolve().parents[1] / "docs/illustrated/index.md").read_text(encoding="utf-8").split("---\n")[1]
)["plates"]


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
                    self.assertEqual(_is_shrunk(_pdf(page)), shrunk)

    def test_a_remark_that_breaks_between_pages_is_named(self):
        with sync_playwright() as playwright, playwright.chromium.launch() as browser:
            page = browser.new_page()
            page.set_content(
                "<style>@page { size: 180mm 240mm; margin: 20mm } * { margin: 0 }</style>"
                + "".join(
                    f'<div class="remark" data-level="{len(number) // 2}" data-remark="{number}"><div class="passage" hidden>other edition</div>'
                    f'<div class="passage"><a href="https://example.org/">link</a><p style="height: {height}mm"></p></div></div>'
                    for number, height in (("1", 100), ("1.1", 60), ("1.11", 60), ("1.12", 60))
                )
            )
            page.evaluate(_MARK_REMARKS, _MARK)
            pdf = _pdf(page)
        with Pdf.open(BytesIO(pdf)) as book:
            marks = [str(mark.A.URI).removeprefix(_MARK) for page in book.pages for mark in _marks(page)]
        self.assertCountEqual(marks, [f"{end}/{number}" for end in ("start", "end") for number in ("1.1", "1.11", "1.12")])
        self.assertEqual(_broken_remarks(pdf), ["1.11"])
        # The book keeps its own links and loses the marks.
        with Pdf.open(BytesIO(_with_jpeg(pdf))) as book:
            links = [str(link.A.URI) for page in book.pages for link in page.get("/Annots", [])]
        self.assertEqual(links, ["https://example.org/"] * 4)

    def test_an_edition_becomes_a_book(self):
        with TemporaryDirectory() as directory:
            print_book(["german"], Path(directory))
            [book] = Path(directory).iterdir()
            self.assertEqual(book.name, "tractatus-german.pdf")
            pdf = book.read_bytes()
        self.assertEqual(_computer_fonts(pdf), [])
        pages = re.findall(rb"/MediaBox \[ ?0 0 (\S+) (\S+?) ?\]", pdf)
        self.assertGreater(len(pages), 100)
        for width, height in pages:
            self.assertAlmostEqual(float(width) / float(height), 3 / 4, delta=0.01)
        # The remarks that the text names are links to their pages.
        with Pdf.open(BytesIO(pdf)) as opened:
            targets = Counter(
                str(link.get("/Dest", link.get("/A", {}).get("/D", ""))).removeprefix("/")
                for page in opened.pages for link in page.get("/Annots", []) if "/URI" not in link.get("/A", {})
            )
        # Each remark has a link at its own number. 5.101 also has one in the key to the signs.
        self.assertEqual([targets[number] for number in ("4.31", "4.442", "5.101")], [2, 2, 3])
        # Each picture is a JPEG file with the pixels of its drawing.
        with Pdf.open(BytesIO(pdf)) as opened:
            pictures = Counter(
                (int(item.Width), int(item.Height))
                for item in opened.objects
                if isinstance(item, Stream) and item.get("/Filter") == Name.DCTDecode
            )
        drawings = Counter((plate["width"], plate["height"]) for plate in PLATES.values())
        self.assertEqual(pictures, drawings)
        self.assertLess(len(pdf), 200e6)

    def test_a_picture_keeps_its_transparency_and_colors_as_jpeg(self):
        # Colored lines on soft shades, with a transparent border.
        shade = Image.linear_gradient("L").resize((600, 400))
        drawing = Image.merge("RGB", (shade, shade.transpose(Image.Transpose.ROTATE_180), Image.new("L", shade.size, 90)))
        for left in range(100, 500, 9):
            drawing.paste(("crimson", "navy", "olive")[left % 3 - 1 if left % 2 else 0], (left, 100, left + 3, 300))
        drawing.putalpha(Image.radial_gradient("L").resize(shade.size).point(lambda distance: 255 - distance))
        file = BytesIO()
        drawing.save(file, "PNG")
        with sync_playwright() as playwright, playwright.chromium.launch() as browser:
            page = browser.new_page()
            page.set_content(f'<img src="data:image/png;base64,{b64encode(file.getvalue()).decode()}">')
            page.evaluate("document.images[0].decode()")
            printed = _pdf(page)
        before, after = (self.pictures(pdf) for pdf in (printed, _with_jpeg(printed)))
        [(old, old_mask, _)], [(new, new_mask, kind)] = before, after
        self.assertEqual(kind, Name.DCTDecode)
        self.assertEqual(new_mask, old_mask)
        self.assertEqual(new.size, old.size)
        # Only the visible pixels count.
        mask = Image.frombytes("L", old.size, old_mask).point(lambda opacity: 255 if opacity > 32 else 0)
        difference = ImageChops.multiply(ImageChops.difference(old, new), Image.merge("RGB", [mask] * 3))
        self.assertLess(max(highest for _, highest in difference.getextrema()), 32)

    def pictures(self, pdf):
        """Give the pixels, the transparency mask and the storage of each picture with a mask."""
        with Pdf.open(BytesIO(pdf)) as opened:
            return [
                (PdfImage(item).as_pil_image().convert("RGB"), item.SMask.read_bytes(), item.Filter)
                for item in opened.objects
                if isinstance(item, Stream) and item.get("/Subtype") == Name.Image and "/SMask" in item
            ]

    def test_an_unknown_edition_is_refused(self):
        with TemporaryDirectory() as directory, self.assertRaisesRegex(typer.BadParameter, "klingon"):
            print_book(["klingon"], Path(directory))


if __name__ == "__main__":
    unittest.main()
