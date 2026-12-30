"""Check the reading page in Chromium against the use cases in docs/AGENTS.md.

Install the browser once: playwright install --only-shell chromium
"""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from mkdocs.commands.build import build
from mkdocs.config import load_config
from playwright.sync_api import expect, sync_playwright
import yaml

from jeeves.book import _pdf
from tractatus.macros import _place
from tractatus.signs import _DOTS, _SIGNS

ENGLISH = "pears-mcguinness"
DESKTOP = {"viewport": {"width": 1440, "height": 900}}
PLATES = yaml.safe_load(
    (Path(__file__).resolve().parents[1] / "docs/illustrated/index.md").read_text(encoding="utf-8").split("---\n")[1]
)["plates"]
PHONE = {"viewport": {"width": 375, "height": 812}, "has_touch": True, "is_mobile": True}

FIND_WORD = """(passage, word) => {
  const walker = document.createTreeWalker(passage, NodeFilter.SHOW_TEXT);
  for (let node; (node = walker.nextNode());) {
    const start = node.data.indexOf(word);
    if (start < 0) continue;
    const range = new Range();
    range.setStart(node, start);
    range.setEnd(node, start + word.length);
    const box = range.getClientRects()[0];
    return {x: box.x + box.width / 2, y: box.y + box.height / 2};
  }
  throw new Error(`"${word}" is not in the passage`);
}"""


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *arguments):
        pass


class ReadingPageTest(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        site = cls.enterClassContext(TemporaryDirectory())
        build(load_config(str(root / "mkdocs.yml"), site_dir=site))
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=site))
        cls.addClassCleanup(server.server_close)
        Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.shutdown)
        cls.address = f"http://127.0.0.1:{server.server_port}/"
        cls.browser = cls.enterClassContext(sync_playwright()).chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def open(self, query, device=DESKTOP):
        context = self.browser.new_context(**device)
        self.addCleanup(context.close)
        # Fonts and other outside files must not affect the result.
        context.route(lambda url: not url.startswith(self.address), lambda route: route.abort())
        self.page = context.new_page()
        errors = []
        self.page.on("pageerror", errors.append)
        self.addCleanup(lambda: self.assertEqual(errors, []))
        self.page.goto(self.address + query)
        self.label = self.page.locator("#term-clear")

    def remark(self, number):
        return self.page.locator(f'[data-remark="{number}"]')

    def center(self, number):
        self.remark(number).evaluate("remark => remark.scrollIntoView({block: 'center'})")
        self.settle()

    def settle(self):
        """Let the page finish the changes that follow an event, such as a restored scroll."""
        self.page.wait_for_timeout(300)

    def stop_clock(self):
        """Let the page's timers run only when a test advances the clock."""
        self.page.clock.install(time=0)
        self.page.clock.pause_at(1000)

    def word(self, number, word, edition=ENGLISH):
        passage = self.remark(number).locator(f'.passage[data-edition="{edition}"]')
        point = passage.evaluate(FIND_WORD, word)
        return point["x"], point["y"]

    def follow(self, number, word, edition=ENGLISH):
        self.page.mouse.click(*self.word(number, word, edition))
        expect(self.label).to_be_visible()
        self.settle()

    def top(self, number):
        return self.remark(number).locator(".remark-number").bounding_box()["y"]

    def shown(self):
        return self.page.locator("[data-remark]:not([hidden])").evaluate_all(
            "remarks => remarks.map(remark => remark.id)"
        )

    def assert_place(self, number, top):
        self.assertAlmostEqual(self.top(number), top, delta=2)

    def test_following_a_word_keeps_the_reading_position(self):
        self.open(f"?edition={ENGLISH}")
        self.center("2.06")
        top = self.top("2.06")
        self.follow("2.06", "reality")
        expect(self.label).to_have_text("Wirklichkeit (26)")
        shown = self.shown()
        self.assertEqual(len(shown), 26)
        self.assertIn("4.05", shown)
        self.assertNotIn("5.64", shown)
        self.assert_place("2.06", top)

    def test_longest_term_under_the_pointer_wins(self):
        self.open(f"?edition={ENGLISH}")
        self.center("2.172")
        self.follow("2.172", "form")
        expect(self.label).to_have_text("Form der Abbildung (7)")
        self.assertEqual(self.shown(), ["2.15", "2.151", "2.17", "2.172", "2.181", "2.2", "2.22"])
        entries = self.page.evaluate("history.length")
        self.page.mouse.click(*self.word("2.172", "form"))
        self.settle()
        expect(self.label).to_have_text("Form der Abbildung (7)")
        self.assertEqual(self.page.evaluate("history.length"), entries)

    def test_phrase_leads_to_its_term_only_where_the_german_has_it(self):
        self.open("?edition=ogden-ramsey")
        self.center("2.174")
        self.follow("2.174", "form", "ogden-ramsey")
        expect(self.label).to_have_text("Form (77)")
        marked = self.remark("2.172").evaluate("""remark => Array.from(CSS.highlights.get("term"))
            .filter(range => remark.contains(range.startContainer)).map(String)""")
        self.assertEqual(marked, ["form"])
        self.follow("2.172", "representation", "ogden-ramsey")
        expect(self.label).to_have_text("Form der Abbildung (7)")

    def test_back_and_forward_restore_the_term_and_position(self):
        self.open(f"?edition={ENGLISH}")
        self.center("2.06")
        top = self.top("2.06")
        self.follow("2.06", "reality")
        self.follow("2.06", "states of affairs")
        expect(self.label).to_have_text("Sachverhalt (34)")
        self.assert_place("2.06", top)
        self.page.go_back()
        self.settle()
        expect(self.label).to_have_text("Wirklichkeit (26)")
        self.assert_place("2.06", top)
        self.page.mouse.wheel(0, 600)
        self.settle()
        self.page.go_back()
        self.settle()
        expect(self.label).to_be_hidden()
        self.assertEqual(len(self.shown()), 526)
        self.assert_place("2.06", top)
        self.page.go_forward()
        self.settle()
        expect(self.label).to_have_text("Wirklichkeit (26)")

    def test_clearing_the_term_keeps_the_reading_position(self):
        self.open(f"?edition={ENGLISH}")
        self.center("2.06")
        top = self.top("2.06")
        self.follow("2.06", "reality")
        self.label.click()
        self.settle()
        expect(self.label).to_be_hidden()
        self.assertEqual(len(self.shown()), 526)
        self.assert_place("2.06", top)

    def test_selecting_text_does_not_follow_a_term(self):
        self.open(f"?edition={ENGLISH}")
        self.center("2.06")
        self.stop_clock()
        point = self.word("2.06", "reality")
        self.page.mouse.click(*point)
        self.page.clock.run_for(100)
        self.page.mouse.click(*point, click_count=2)
        self.page.clock.run_for(1000)
        self.assertEqual(self.page.evaluate("getSelection().toString().trim()"), "reality")
        expect(self.label).to_be_hidden()
        self.page.evaluate("getSelection().removeAllRanges()")
        self.page.mouse.move(*self.word("2.06", "existence"))
        self.page.mouse.down()
        self.page.mouse.move(*self.word("2.06", "reality"))
        self.page.mouse.up()
        self.page.clock.run_for(1000)
        self.assertIn("states of affairs is", self.page.evaluate("getSelection().toString()"))
        expect(self.label).to_be_hidden()

    def test_a_word_without_the_german_term_does_not_react(self):
        self.open(f"?edition={ENGLISH}")
        self.center("5.64")
        self.stop_clock()
        self.page.mouse.click(*self.word("5.64", "reality"))
        self.page.clock.run_for(1000)
        expect(self.label).to_be_hidden()
        self.center("2.06")
        self.page.mouse.click(*self.word("2.06", "reality"))
        self.page.clock.run_for(1000)
        expect(self.label).to_be_visible()

    def test_a_copied_address_opens_the_remark_editions_and_term(self):
        self.open(f"?edition={ENGLISH}&compare=german")
        self.center("4.05")
        self.follow("4.05", "Wirklichkeit", "german")
        self.open(self.page.url.removeprefix(self.address))
        self.settle()
        expect(self.label).to_have_text("Wirklichkeit (26)")
        remark = self.remark("4.05")
        expect(remark).to_be_in_viewport()
        for edition in (ENGLISH, "german"):
            expect(remark.locator(f'.passage[data-edition="{edition}"]')).to_be_visible()

    def below_header(self, number):
        header = self.page.locator(".md-header").bounding_box()
        return self.top(number) - header["y"] - header["height"]

    def test_the_address_names_the_edition_from_the_first_visit(self):
        self.open("#2.06")
        self.assertTrue(self.page.url.endswith(f"?edition={ENGLISH}#2.06"))
        number = self.remark("2.061").locator(".remark-number")
        self.assertTrue(number.evaluate("link => link.href").endswith(f"?edition={ENGLISH}#2.061"))

    def test_back_keeps_the_edition_that_the_reader_chose(self):
        self.open("")
        self.remark("1").locator(".remark-number").click()
        self.page.locator("#reading-edition").select_option("german")
        self.page.go_back()
        self.settle()
        expect(self.page.locator("#reading-edition")).to_have_value("german")
        self.assertEqual(self.page.url, f"{self.address}?edition=german")

    def test_a_result_link_opens_the_result_with_its_editions_and_term(self):
        for device in (DESKTOP, PHONE):
            with self.subTest(width=device["viewport"]["width"]):
                self.open("?edition=german&compare=ogden-ramsey&term=wirklichkeit#2.06", device)
                self.page.context.grant_permissions(["clipboard-read", "clipboard-write"])
                self.page.get_by_role("button", name="Copy link to 4.05 in these results").click()
                expect(self.page.locator("#copy-status")).to_have_text("Copied the link to 4.05")
                link = self.page.evaluate("navigator.clipboard.readText()")
                self.assertEqual(
                    link, f"{self.address}?edition=german&compare=ogden-ramsey&term=wirklichkeit#4.05"
                )
                self.open(link.removeprefix(self.address), device)
                self.settle()
                expect(self.label).to_have_text("Wirklichkeit (26)")
                expect(self.page.locator("#reading-edition")).to_have_value("german")
                expect(self.page.locator("#comparison-edition")).to_have_value("ogden-ramsey")
                for edition in ("german", "ogden-ramsey"):
                    passage = self.remark("4.05").locator(f'.passage[data-edition="{edition}"]')
                    expect(passage).to_be_visible()
                self.assertGreaterEqual(self.below_header("4.05"), 0)
                self.assertLess(self.below_header("4.05"), 60)

    def test_a_remark_that_the_text_names_is_a_link_in_each_edition(self):
        for path in ("", "illustrated/"):
            self.open(path)
            choice = self.page.locator("#reading-edition")
            for edition in choice.locator("option").evaluate_all("options => options.map(option => option.value)"):
                with self.subTest(path=path, edition=edition):
                    choice.select_option(edition)
                    links = self.page.locator(".remark-reference:visible").evaluate_all(
                        "links => links.map(link => [link.closest('.remark').id, link.textContent, link.getAttribute('href')])"
                    )
                    self.assertEqual(links, [["5.151", "5.101", "#5.101"], ["5.31", "4.31", "#4.31"], ["5.31", "4.442", "#4.442"]])
            self.remark("5.31").get_by_role("link", name="4.442").last.click()
            expect(self.page).to_have_url(re.compile(r"#4[.]442$"))
            self.settle()
            self.assertGreaterEqual(self.below_header("4.442"), 0)

    def test_a_remark_that_a_result_names_opens_in_the_full_text(self):
        self.open(f"?edition={ENGLISH}&term=elementarsatz")
        expect(self.remark("4.442")).to_be_hidden()
        self.remark("5.31").get_by_role("link", name="4.442").click()
        expect(self.page).to_have_url(f"{self.address}?edition={ENGLISH}#4.442")
        expect(self.remark("4.442")).to_be_visible()
        expect(self.label).to_be_hidden()
        self.page.go_back()
        expect(self.label).to_contain_text("Elementarsatz")

    def test_a_result_opens_in_context_without_a_reload(self):
        self.open(f"?edition=german&compare={ENGLISH}&term=wirklichkeit#2.06")
        self.center("4.05")
        top = self.top("4.05")
        self.page.evaluate("window.samePage = true")
        self.remark("4.05").locator(".remark-number").click()
        self.settle()
        self.assertTrue(self.page.evaluate("window.samePage"))
        self.assertEqual(len(self.shown()), 526)
        self.assert_place("4.05", top)
        self.assertEqual(self.page.url, f"{self.address}?edition=german&compare={ENGLISH}#4.05")
        self.assertEqual(self.page.locator(".copy-link:visible").count(), 0)
        self.page.go_back()
        self.settle()
        expect(self.label).to_have_text("Wirklichkeit (26)")
        self.assert_place("4.05", top)

    def test_back_after_an_edition_change_keeps_the_reading_position(self):
        self.open("")
        self.center("4.05")
        first = self.page.evaluate("history.state")
        self.remark("4.06").locator(".remark-number").click()
        self.center("5.5")
        self.page.locator("#reading-edition").select_option("hindi")
        self.page.go_back()
        self.settle()
        self.assertAlmostEqual(self.below_header(first["remark"]), first["offset"], delta=2)

    def test_forward_returns_to_the_place_that_the_reader_scrolled_to(self):
        self.open(f"?edition={ENGLISH}&term=wirklichkeit#2.06")
        self.center("4.05")
        self.remark("4.05").locator(".remark-number").click()
        self.center("5.5")
        top = self.top("5.5")
        self.page.go_back()
        self.settle()
        self.page.go_forward()
        self.settle()
        expect(self.label).to_be_hidden()
        self.assert_place("5.5", top)

    def test_back_restores_the_comparison_with_the_edition_now_read(self):
        self.open(f"?edition={ENGLISH}&compare=german")
        self.center("2.06")
        self.follow("2.06", "reality")
        self.page.locator("#reading-edition").select_option("german")
        self.page.go_back()
        self.settle()
        expect(self.page.locator("#reading-edition")).to_have_value("german")
        expect(self.page.locator("#comparison-edition")).to_have_value(ENGLISH)

    def test_a_modified_click_opens_the_context_in_another_tab(self):
        self.open(f"?edition={ENGLISH}&term=wirklichkeit#2.06")
        with self.page.context.expect_page() as opened:
            self.remark("2.06").locator(".remark-number").click(modifiers=["ControlOrMeta"])
        expect(opened.value).to_have_url(f"{self.address}?edition={ENGLISH}#2.06")
        expect(self.label).to_have_text("Wirklichkeit (26)")

    def test_an_edition_without_an_index_follows_a_term_from_the_comparison(self):
        self.open("?edition=hindi")
        hint = self.page.locator("#term-hint")
        expect(hint).to_be_hidden()
        self.page.locator("#comparison-edition").select_option("german")
        expect(hint).to_contain_text("Wirklichkeit")
        self.center("2.06")
        self.follow("2.06", "Wirklichkeit", "german")
        self.assertEqual(len(self.shown()), 26)
        expect(self.remark("2.06").locator('.passage[data-edition="hindi"]')).to_be_visible()

    def test_the_phone_header_does_not_cover_the_followed_word(self):
        self.open(f"?edition={ENGLISH}#2.06", PHONE)
        self.settle()
        self.page.touchscreen.tap(*self.word("2.06", "reality"))
        expect(self.label).to_have_text("Wirklichkeit (26)")
        self.settle()
        header = self.page.locator(".md-header").bounding_box()
        edge = header["y"] + header["height"]
        self.assertGreaterEqual(self.top("2.06"), edge)
        self.assertGreater(self.word("2.06", "reality")[1], edge)

    def test_a_remark_number_works_with_the_keyboard(self):
        self.open(f"?edition={ENGLISH}")
        number = self.remark("2.061").locator(".remark-number")
        number.focus()
        number.press("Enter")
        self.settle()
        self.assertTrue(self.page.url.endswith("#2.061"))
        self.assertGreaterEqual(self.below_header("2.061"), 0)

    def test_clearing_a_term_names_the_remark_where_the_reader_followed_it(self):
        self.open(f"?edition={ENGLISH}#2.06")
        self.center("4.05")
        self.follow("4.05", "Reality")
        self.label.click()
        self.settle()
        self.assertTrue(self.page.url.endswith("#4.05"))

    def test_the_header_has_the_edition_lists_on_the_reading_page_only(self):
        for device in (DESKTOP, PHONE):
            with self.subTest(width=device["viewport"]["width"]):
                self.open("", device)
                header = self.page.locator(".md-header")
                expect(header.get_by_label("Reading edition", exact=True)).to_be_visible()
                expect(header.get_by_label("Compare with", exact=True)).to_be_visible()
                self.open("project/", device)
                expect(self.page.locator(".md-header")).to_be_visible()
                expect(self.page.locator(".edition-field")).to_have_count(0)
                expect(self.page.locator(".md-header .md-logo")).to_be_visible()

    def open_illustrated(self, device=DESKTOP):
        self.open(f"?edition={ENGLISH}", device)
        if device is PHONE:
            self.page.locator('.md-header label[for="__drawer"]').tap()
            self.page.locator(".md-sidebar--primary").get_by_role("link", name="Illustrated").tap()
        else:
            self.page.locator(".md-header").get_by_role("link", name="Illustrated").click()

    def test_the_illustrated_page_has_the_text_and_the_plate(self):
        for device in (DESKTOP, PHONE):
            with self.subTest(width=device["viewport"]["width"]):
                self.open_illustrated(device)
                expect(self.page).to_have_url(f"{self.address}illustrated/?edition={ENGLISH}")
                self.assertEqual(len(self.shown()), 526)
                plate = self.remark("1").locator("img.plate")
                plate.scroll_into_view_if_needed()
                expect(plate).to_be_visible()
                expect(plate).to_have_js_property("naturalWidth", 1122)
                expect(self.page.locator("img.plate")).to_have_count(len(PLATES))
                expect(self.page.locator("article h1")).to_have_text("Tractatus Logico-Philosophicus")
                illustrator = self.page.locator(".illustrator")
                expect(illustrator).to_have_text("Illustrated by Anatoly Scherbakov with ChatGPT & Claude")
                expect(illustrator.get_by_role("link", name="Anatoly Scherbakov")).to_have_attribute("href", "https://yeti.sh/")
                expect(illustrator.locator("svg")).to_have_count(2)
                for logo in illustrator.locator("svg").all():
                    expect(logo).to_be_visible()
                self.assertLessEqual(
                    self.page.evaluate("document.documentElement.scrollWidth"), device["viewport"]["width"]
                )

    def printed_pages(self):
        """Print the page, give the size of each sheet, and keep the print styles on."""
        size = rb"/MediaBox \[0 0 (\S+) (\S+)\]"
        pages = re.findall(size, _pdf(self.page))
        self.page.emulate_media(media="print")
        return [(float(width), float(height)) for width, height in pages]

    def test_the_illustrated_page_prints_as_a_book(self):
        self.open(f"illustrated/?edition={ENGLISH}")
        pages = self.printed_pages()
        self.assertGreater(len(pages), 50)
        for width, height in pages:
            self.assertAlmostEqual(width / height, 3 / 4, delta=0.01)
        for part in (".md-header", ".md-sidebar--secondary", ".source-page"):
            self.assertEqual(self.page.locator(f"{part}:visible").count(), 0, part)
        opener = self.remark("1")
        expect(opener).to_have_css("break-before", "page")
        expect(opener).to_have_css("break-after", "page")
        sheet, plate = (opener.locator(part).bounding_box() for part in (":scope", ".plate"))
        words = opener.locator(".passage:visible").evaluate("""passage => {
            const text = document.createRange();
            text.selectNodeContents(passage);
            const {y, height} = text.getBoundingClientRect();
            return {y: y + scrollY, height};
        }""")
        sheet["y"] += self.page.evaluate("scrollY")
        plate["y"] += self.page.evaluate("scrollY")
        self.assertEqual(sheet, plate)
        self.assertGreater(words["y"], sheet["y"] + 0.75 * sheet["height"])
        self.assertLess(words["y"] + words["height"], sheet["y"] + sheet["height"])
        size = "item => parseFloat(getComputedStyle(item).fontSize)"
        self.page.emulate_media(media="screen")
        for width, height in ((1440, 900), (720, 450), (812, 375), (375, 812), (320, 640)):
            with self.subTest(width=width, height=height):
                self.page.set_viewport_size({"width": width, "height": height})
                words = [self.remark(number).locator(".passage:visible").evaluate(size) for number in ("1", "2.0121")]
                self.assertGreater(words[0], 1.1 * words[1])

    def test_the_opening_plate_looks_the_same_on_screen_and_in_print(self):
        self.open(f"illustrated/?edition={ENGLISH}")
        opener = self.remark("1")
        for media, width in (("screen", 1440), ("screen", 375), ("print", 1440)):
            with self.subTest(media=media, width=width):
                self.page.emulate_media(media=media)
                self.page.set_viewport_size({"width": width, "height": 812})
                sheet, number, words = (
                    opener.locator(part).bounding_box() for part in (".plate", ".remark-number", ".passage:visible")
                )
                self.assertAlmostEqual(sheet["width"] / sheet["height"], 3 / 4, delta=0.01)
                self.assertGreater(number["y"], sheet["y"] + 0.75 * sheet["height"])
                self.assertLess(number["x"] + number["width"], words["x"])
                self.assertGreater(number["x"], sheet["x"])
                self.assertLess(words["x"] + words["width"], sheet["x"] + sheet["width"])
                self.assertAlmostEqual(number["y"], words["y"], delta=1)
                # Without this, a printer leaves out the background of the number.
                expect(opener.locator(".remark-number")).to_have_css("print-color-adjust", "exact")

    def test_the_remarks_of_a_sheet_stand_on_its_calm_part_in_each_edition(self):
        shared = [plate for plate in PLATES.values() if "remarks" in plate]
        calm_parts = [
            [_place(plate)[0], float(plate.get("words_to", "100%").removesuffix("%")) / 100]
            for plate in shared
        ]
        self.open("illustrated/")
        sheets = self.page.locator(".sheet")
        self.assertEqual(
            sheets.evaluate_all(
                "sheets => sheets.map(sheet => [...sheet.querySelectorAll('.remark')].map(remark => remark.id))"
            ),
            [plate["remarks"] for plate in shared],
        )
        choice = self.page.locator("#reading-edition")
        editions = choice.locator("option").evaluate_all("options => options.map(option => option.value)")
        for edition in editions:
            self.page.emulate_media(media="screen")
            choice.select_option(edition)
            for media, width in (("screen", 1440), ("screen", 375), ("print", 1440)):
                self.page.emulate_media(media=media)
                self.page.set_viewport_size({"width": width, "height": 812})
                for sheet, (calm, end) in zip(sheets.all(), calm_parts, strict=True):
                    if media == "print" and "own-page" in sheet.get_attribute("class"):
                        continue
                    with self.subTest(edition=edition, media=media, width=width, calm=calm):
                        page, plate, first, last = sheet.evaluate("""sheet => [
                            sheet, sheet.querySelector(".plate"), sheet.querySelector(".remark"),
                            [...sheet.querySelectorAll(".remark")].at(-1),
                        ].map(part => part.getBoundingClientRect().toJSON())""")
                        self.assertAlmostEqual(plate["width"], page["width"], delta=1)
                        height = page["width"] * 4 / 3
                        self.assertAlmostEqual(first["top"], page["top"] + calm * height, delta=2)
                        # The words end above the drawing, or above the foot of the page.
                        self.assertLessEqual(last["bottom"], page["bottom"] - (1 - end) * height + 1)

    def test_the_drawing_of_a_long_remark_has_a_printed_page_of_its_own(self):
        self.open(f"illustrated/?edition={ENGLISH}")
        self.page.emulate_media(media="print")
        breaks = self.page.locator(".remark").evaluate_all(
            "remarks => [...new Set(remarks.map(remark => getComputedStyle(remark).breakInside))]"
        )
        self.assertEqual(breaks, ["avoid"])
        sheets = self.page.locator(".sheet.own-page")
        self.assertEqual(
            sheets.evaluate_all("sheets => sheets.map(sheet => sheet.querySelector('.remark').id)"),
            [number for number, plate in PLATES.items() if plate.get("own_page")],
        )
        for sheet in sheets.all():
            plate, first = sheet.locator(".plate"), sheet.locator(".remark").first
            expect(plate).to_have_css("break-after", "page")
            expect(plate).to_have_css("page", "plate")
            expect(first).to_have_css("page", "text")
            drawing, words = plate.bounding_box(), first.bounding_box()
            self.assertGreaterEqual(words["y"], drawing["y"] + drawing["height"])

    def test_remarks_look_the_same_on_a_plate_and_on_a_plain_page(self):
        self.open(f"illustrated/?edition={ENGLISH}")
        look = """remark => [".remark-number", ".passage:not([hidden])"].map(part => {
            const style = getComputedStyle(remark.querySelector(part));
            return ["fontFamily", "fontSize", "fontWeight", "lineHeight", "color", "backgroundColor", "textAlign", "hyphens"]
                .map(name => style[name]);
        })"""
        for media in ("screen", "print"):
            with self.subTest(media=media):
                self.page.emulate_media(media=media)
                plate, plain = (self.remark(number).evaluate(look) for number in ("1.1", "2.0121"))
                self.assertEqual(plate, plain)
                opener, *others = (self.remark(number).evaluate(look) for number in "1234567")
                for number, other in zip("234567", others):
                    with self.subTest(number=number):
                        self.assertEqual(opener, other)

    def test_a_number_stays_readable_under_the_pointer(self):
        self.open("illustrated/")
        for number in ("1", "1.1", "2.012"):
            with self.subTest(number=number):
                badge = self.remark(number).locator(".remark-number")
                badge.hover()
                self.settle()
                expect(badge).to_have_css("color", "rgb(252, 244, 230)")

    def test_each_page_has_the_paper_color_of_the_pictures(self):
        paper = "rgb(252, 244, 230)"
        self.open("illustrated/")
        for media in ("screen", "print"):
            with self.subTest(media=media):
                self.page.emulate_media(media=media)
                expect(self.page.locator("body")).to_have_css("background-color", paper)
                expect(self.page.locator(".sheet").first).to_have_css("background-color", paper)
        margins = self.page.evaluate("""() => [...document.styleSheets]
            .filter(sheet => sheet.href?.includes("book.css"))
            .flatMap(sheet => [...sheet.cssRules])
            .find(rule => rule instanceof CSSPageRule && !rule.selectorText).style.backgroundColor""")
        self.assertEqual(margins, paper)

    def test_the_button_downloads_the_book_in_the_chosen_edition(self):
        self.open("illustrated/?edition=german")
        button = self.page.get_by_role("link", name="Download as a PDF book")
        expect(button.locator("svg")).to_be_visible()
        address = "https://github.com/iolanta-tech/tractatus/releases/download/book/tractatus-{}.pdf"
        expect(button).to_have_attribute("href", address.format("german"))
        self.page.locator("#reading-edition").select_option("hindi")
        expect(button).to_have_attribute("href", address.format("hindi"))
        self.page.emulate_media(media="print")
        expect(button).to_be_hidden()

    def test_the_table_of_truth_functions_fits_on_one_printed_page(self):
        self.open("illustrated/")
        choice = self.page.locator("#reading-edition")
        editions = choice.locator("option").evaluate_all("options => options.map(option => option.value)")
        tables = 0
        for edition in editions:
            self.page.emulate_media(media="screen")
            choice.select_option(edition)
            self.page.emulate_media(media="print")
            self.page.evaluate("document.body.style.width = '140mm'")
            for table in self.remark("5.101").locator(".passage:visible table").all():
                with self.subTest(edition=edition):
                    tables += 1
                    self.assertLess(table.bounding_box()["height"], 196 / 25.4 * 96)
        self.assertGreater(tables, 4)

    def test_a_formula_stays_on_the_line_of_its_punctuation_in_each_edition(self):
        for address in ("", "illustrated/"):
            self.open(address, PHONE)
            broken = self.page.evaluate("""() => {
              const passages = [...document.querySelectorAll(".passage")];
              const broken = {};
              for (const edition of new Set(passages.map(passage => passage.dataset.edition))) {
                for (const passage of passages) passage.hidden = passage.dataset.edition !== edition;
                const formulas = [...document.querySelectorAll(".passage:not([hidden]) .unbroken")];
                broken[edition] = formulas.filter(formula => {
                  const maths = [...formula.querySelectorAll("math")].map(math => math.getBoundingClientRect());
                  const boxes = [];
                  const walker = document.createTreeWalker(formula, NodeFilter.SHOW_TEXT);
                  for (let node; (node = walker.nextNode());) {
                    if (node.parentElement.closest("math")) continue;
                    const range = new Range();
                    range.selectNodeContents(node);
                    boxes.push(...range.getClientRects());
                  }
                  const column = formula.closest("td, th, .passage").getBoundingClientRect();
                  // A transcription scrolls sideways on a phone.
                  const outside = !formula.closest(".transcription")
                    && maths.every(math => math.width < column.width)
                    && formula.getBoundingClientRect().right > column.right + 2;
                  const oneLine = boxes.every(box => maths.some(math => {
                    const middle = (math.top + math.bottom) / 2;
                    return box.top < middle && middle < box.bottom;
                  }));
                  const width = [...maths, ...boxes].reduce((sum, box) => sum + box.width, 0);
                  return outside || (!oneLine && width < column.width);
                }).map(formula => formula.closest(".remark").id);
                if (!formulas.length) broken[edition].push("no formulas");
              }
              return broken;
            }""")
            self.assertEqual({edition: found for edition, found in broken.items() if found}, {}, address)

    def test_the_truth_tables_of_a_remark_stand_apart(self):
        for address in ("", "illustrated/"):
            self.open(f"{address}?edition=pears-mcguinness")
            for media in ("screen", "print"):
                self.page.emulate_media(media=media)
                boxes = [table.bounding_box() for table in self.remark("4.31").locator(".passage:visible .truthtable").all()]
                with self.subTest(address=address, media=media):
                    self.assertEqual(len(boxes), 3)
                    for left, right in zip(boxes, boxes[1:]):
                        self.assertGreater(right["x"] - left["x"] - left["width"], 2 * 16)
            self.open(f"{address}?edition=pears-mcguinness", PHONE)
            boxes = [table.bounding_box() for table in self.remark("4.31").locator(".passage:visible .truthtable").all()]
            for left, right in zip(boxes, boxes[1:]):
                self.assertGreater(right["x"] - left["x"] - left["width"], 8, address)

    def test_the_tables_of_the_1922_edition_stand_side_by_side(self):
        for edition in ("german", "ogden-ramsey"):
            for device in (DESKTOP, PHONE):
                with self.subTest(edition=edition, device=device):
                    self.open(f"illustrated/?edition={edition}", device)
                    passage = self.remark("4.31").locator(".passage:visible")
                    tables = [table.bounding_box() for table in passage.locator(".truthtable").all()]
                    self.assertEqual(len(tables), 3)
                    for left, right in zip(tables, tables[1:]):
                        self.assertAlmostEqual(left["y"], right["y"], delta=1)
                        self.assertGreater(right["x"] - left["x"] - left["width"], 8)
                    row = tables[0]["height"] / 9
                    for table, rows in zip(tables, (9, 5, 3)):
                        self.assertAlmostEqual(table["height"], rows * row, delta=row / 2)
                    column = passage.bounding_box()
                    self.assertLessEqual(tables[-1]["x"] + tables[-1]["width"], column["x"] + column["width"] + 1)

    def test_the_quoted_table_of_the_1922_edition_has_its_lines_and_quotation_marks(self):
        for edition, opening_is_high in (("german", False), ("ogden-ramsey", True)):
            with self.subTest(edition=edition):
                self.open(f"illustrated/?edition={edition}")
                schemata = self.remark("4.442").locator(".passage:visible .schemata")
                table = schemata.locator("table").bounding_box()
                opening, closing = (mark.bounding_box() for mark in schemata.locator("> span").all())
                self.assertLessEqual(opening["x"] + opening["width"], table["x"] + 1)
                self.assertGreaterEqual(closing["x"], table["x"] + table["width"] - 1)
                middle = table["y"] + table["height"] / 2
                self.assertEqual(opening["y"] + opening["height"] < middle, opening_is_high)
                self.assertEqual(closing["y"] > middle, opening_is_high)
                expect(schemata.locator("th").first).to_have_css("border-bottom-style", "double")
                expect(schemata.locator("td").first).to_have_css("border-bottom-style", "solid")
                expect(schemata.locator("td").first).to_have_css("border-right-style", "solid")
                fonts = "(cell) => getComputedStyle(cell.querySelector('math')).fontFamily === getComputedStyle(cell).fontFamily"
                self.assertTrue(schemata.locator("th").first.evaluate(fonts))

    def test_the_truth_tables_leave_room_on_the_printed_page(self):
        # The text area of a printed page: 140 by 196 mm, at 96 pixels per inch.
        self.open("illustrated/")
        self.page.set_viewport_size({"width": 529, "height": 740})
        choice = self.page.locator("#reading-edition")
        for edition in choice.locator("option").evaluate_all("options => options.map(option => option.value)"):
            self.page.emulate_media(media="screen")
            choice.select_option(edition)
            self.page.emulate_media(media="print")
            self.page.evaluate("document.body.style.width = '140mm'")
            with self.subTest(edition=edition):
                self.assertLess(self.remark("4.31").bounding_box()["height"], 740)
                # The text of 4.442 fills the page. Its height depends on the font, so only the table counts here.
                for table in self.remark("4.442").locator(".passage:visible .truthtable").all():
                    self.assertLess(table.bounding_box()["height"], 130)

    def test_only_printed_paragraphs_without_formulas_are_justified(self):
        self.open("illustrated/")
        self.page.emulate_media(media="print")
        justified, ragged, plain = self.page.evaluate("""() => {
          const justified = new Set(), ragged = new Set();
          let plain = 0;
          const inline = item => getComputedStyle(item).display.startsWith("inline");
          for (const passage of document.querySelectorAll('.remark:not([data-level="0"]) .passage')) {
            const name = `${passage.closest(".remark").id} ${passage.dataset.edition}`;
            const blocks = new Map();
            const walker = document.createTreeWalker(passage, NodeFilter.SHOW_TEXT);
            for (let node; (node = walker.nextNode());) {
              if (!node.data.trim() || node.parentElement.closest(".source-page")) continue;
              const math = node.parentElement.closest("math");
              // A displayed formula has lines of its own.
              if (math?.matches('[display="block"], div.equation *, div.arithmatex *')) continue;
              let block = (math ?? node).parentElement;
              while (block !== passage && inline(block)) block = block.parentElement;
              blocks.set(block, blocks.get(block) || Boolean(math));
            }
            for (const [block, formula] of blocks) {
              const align = getComputedStyle(block).textAlign;
              if (formula && align === "justify") justified.add(name);
              if (formula || !block.matches(".passage, .passage > p")) continue;
              plain += 1;
              if (align !== "justify") ragged.add(name);
            }
          }
          return [[...justified], [...ragged], plain];
        }""")
        self.assertEqual(justified, [])
        self.assertEqual(ragged, [])
        self.assertGreater(plain, 1000)

    def test_the_credits_of_each_edition_fit_on_the_printed_title_page(self):
        # The text area of a printed page: 140 by 196 mm, at 96 pixels per inch.
        self.open("illustrated/")
        self.page.set_viewport_size({"width": 529, "height": 740})
        choice = self.page.locator("#reading-edition")
        for edition in choice.locator("option").evaluate_all("options => options.map(option => option.value)"):
            with self.subTest(edition=edition):
                self.page.emulate_media(media="screen")
                choice.select_option(edition)
                self.page.emulate_media(media="print")
                illustrator, top, bottom = self.page.evaluate("""() => {
                    const text = document.createRange();
                    text.selectNodeContents(document.querySelector(".edition-metadata"));
                    const {top, bottom} = text.getBoundingClientRect();
                    const illustrator = document.querySelector(".illustrator a").getBoundingClientRect().bottom;
                    return [illustrator, top, bottom].map(edge => edge + scrollY);
                }""")
                self.assertGreater(top, illustrator)
                credit = self.page.locator(".edition-metadata [data-edition]:not([hidden])")
                self.assertEqual(credit.locator(".site-file:visible").count(), 0)
                self.assertGreater(credit.locator("a:visible").count(), 0)
                for link in credit.locator("a:visible").all():
                    address = link.evaluate("link => getComputedStyle(link, '::after').content")
                    self.assertRegex(address, r'^": [a-z.]+[.](com|edu|org)/')
                self.assertLess(bottom, 740)

    def test_each_link_of_the_key_leads_to_a_remark_of_the_home_page(self):
        self.open("signs/")
        links = self.page.locator("article a[href*='/#']").evaluate_all(
            "links => links.map(link => [link.textContent, link.href])"
        )
        # One link for each row of the two tables, and two in the paragraph about letters.
        self.assertEqual(len(links), len(_SIGNS) + len(_DOTS) + 2)
        self.page.goto(self.address)
        for number, address in links:
            with self.subTest(remark=number):
                self.assertEqual(address, f"{self.address}#{number}")
                expect(self.page.locator(f'[id="{number}"][data-remark="{number}"]')).to_have_count(1)

    def test_the_key_is_a_page_of_the_printed_book_only(self):
        # The text area of a printed page: 140 by 196 mm, at 96 pixels per inch.
        self.open("illustrated/")
        section = self.page.locator("section.signs")
        expect(section).to_be_hidden()
        self.page.set_viewport_size({"width": 529, "height": 740})
        choice = self.page.locator("#reading-edition")
        for edition in choice.locator("option").evaluate_all("options => options.map(option => option.value)"):
            with self.subTest(edition=edition):
                self.page.emulate_media(media="screen")
                choice.select_option(edition)
                expect(section).to_be_hidden()
                self.page.emulate_media(media="print")
                expect(section).to_be_visible()
                expect(section).to_have_css("break-before", "page")
                expect(section.locator(".signs-wikisource")).to_be_visible(visible=edition == "wikisource-spanish")
                # Material's boxes around a table must not reach into the margins or hide a part of it.
                left, right, height, clipped = section.evaluate("""section => {
                    const boxes = [section, ...section.querySelectorAll("*")]
                        .filter(item => item.checkVisibility() && item.getClientRects().length);
                    const edges = boxes.map(item => item.getBoundingClientRect());
                    return [
                        Math.min(...edges.map(edge => edge.left)),
                        Math.max(...edges.map(edge => edge.right)),
                        Math.max(...edges.map(edge => edge.bottom)) - section.getBoundingClientRect().top,
                        boxes.filter(item => item.clientWidth && item.scrollWidth > item.clientWidth + 1)
                            .map(item => item.outerHTML.slice(0, 80)),
                    ];
                }""")
                self.assertGreaterEqual(left, 0)
                self.assertLessEqual(right, 529)
                self.assertLessEqual(height, 740)
                self.assertEqual(clipped, [])

    def test_the_illustrated_page_links_to_the_key(self):
        self.open(f"illustrated/?edition={ENGLISH}")
        self.page.get_by_role("link", name="Key to the logical signs").click()
        expect(self.page).to_have_url(re.compile(rf"^{re.escape(self.address)}signs/(\?.*)?$"))
        expect(self.page.get_by_role("heading", level=1, name="Key to the signs")).to_be_visible()

    def test_the_illustrated_link_is_before_the_project_link(self):
        for address in ("", "illustrated/"):
            with self.subTest(address=address):
                self.open(address)
                names = self.page.locator(".header-link").evaluate_all(
                    "links => links.map(link => link.ariaLabel || link.textContent)"
                )
                self.assertEqual(names, ["Illustrated", "Project"])

    def test_the_illustrated_page_shares_the_reading_edition_with_the_home_page(self):
        self.open_illustrated()
        header = self.page.locator(".md-header")
        expect(header.get_by_label("Compare with", exact=True)).to_have_count(0)
        # The page holds the first remark under the header in place.
        self.remark("2.06").evaluate("remark => remark.scrollIntoView({block: 'start'})")
        self.settle()
        top = self.top("2.06")
        header.get_by_label("Reading edition", exact=True).select_option("german")
        self.settle()
        expect(self.remark("2.06").locator('.passage[data-edition="german"]')).to_be_visible()
        expect(self.remark("2.06").locator(f'.passage[data-edition="{ENGLISH}"]')).to_be_hidden()
        self.assert_place("2.06", top)
        self.assertIn("?edition=german", self.page.url)
        header.locator(".md-logo").click()
        expect(self.page.locator("#reading-edition")).to_have_value("german")

    def test_a_word_on_the_illustrated_page_does_not_react(self):
        self.open(f"illustrated/?edition={ENGLISH}&term=wirklichkeit")
        self.assertEqual(len(self.shown()), 526)
        self.center("2.06")
        point = self.word("2.06", "reality")
        self.page.mouse.move(*point)
        expect(self.page.locator("article")).not_to_have_class("over-term")
        self.page.mouse.click(*point)
        self.page.wait_for_timeout(600)
        self.assertEqual(len(self.shown()), 526)
        self.assertNotIn("term=", self.page.url)

    def test_the_illustrated_page_finds_the_files_of_the_editions(self):
        self.open("illustrated/")
        addresses = self.page.locator("article").evaluate("""article => [...new Set(
            [...article.querySelectorAll("a[href], img")].map(item => (item.href || item.src).split("#")[0]))]""")
        own = [address for address in addresses if address.startswith(self.address)]
        self.assertGreater(len(own), 5)
        for address in own:
            self.assertTrue(self.page.request.head(address).ok, address)

    def test_the_site_links_to_the_repository(self):
        address = 'a[href="https://github.com/iolanta-tech/tractatus"]'
        for page, named in (("", False), ("project/", True)):
            with self.subTest(page=page):
                self.open(page)
                link = self.page.locator(".md-header").locator(address)
                expect(link).to_be_visible()
                expect(link.locator(".md-source__repository")).to_be_visible(visible=named)
        self.open("", PHONE)
        self.page.locator('.md-header label[for="__drawer"]').tap()
        link = self.page.locator(".md-sidebar--primary").locator(address)
        expect(link.locator(".md-source__repository")).to_be_visible()

    def test_the_term_label_does_not_move_the_edition_lists(self):
        self.open(f"?edition={ENGLISH}")
        lists = self.page.locator(".edition-field")
        before = [field.bounding_box() for field in lists.all()]
        self.center("2.06")
        self.follow("2.06", "reality")
        self.assertEqual([field.bounding_box() for field in lists.all()], before)

    def test_the_edition_credits_link_to_the_origin_and_no_raw_files(self):
        self.open(f"?edition={ENGLISH}&compare=ogden-ramsey")
        credits = self.page.locator(".edition-metadata [data-edition]")
        addresses = {
            credit.get_attribute("data-edition"): credit.locator("a").evaluate_all(
                "links => links.map(link => link.getAttribute('href'))"
            )
            for credit in credits.all()
        }
        self.assertEqual(len(addresses), 8)
        licensed = {"spanish", "wikisource-spanish", "italian", "portuguese", "hindi"}
        for edition, links in addresses.items():
            with self.subTest(edition=edition):
                licenses = [link for link in links if "creativecommons.org" in link]
                self.assertEqual(len(licenses), int(edition in licensed))
                self.assertTrue([link for link in links if link.startswith("https://") and link not in licenses])
                for link in links:
                    self.assertNotRegex(link, r"\.(txt|tex|js)$")

    def test_the_pears_mcguinness_credit_names_the_rights_holder_and_links_to_the_book(self):
        self.open(f"?edition={ENGLISH}")
        credit = self.page.locator(f'.edition-metadata [data-edition="{ENGLISH}"]')
        self.assertTrue(credit.is_visible())
        self.assertIn("Translated by D. F. Pears and B. F. McGuinness.", credit.inner_text())
        self.assertIn("© 1961, 1974 Routledge & Kegan Paul.", credit.inner_text())
        book = credit.get_by_role("link", name="Routledge edition")
        self.assertRegex(book.get_attribute("href"), r"^https://www\.routledge\.com/.+/9780415254083$")

    def test_the_sources_page_lists_every_saved_file(self):
        self.open("project/decisions/use-published-editions/")
        sources = Path(__file__).resolve().parents[1] / "docs" / "sources"
        saved = self.page.locator("article table").last.locator("td:first-child")
        names = sorted(saved.all_text_contents())
        self.assertEqual(names, sorted(path.name for path in sources.iterdir() if path.suffix != ".yamlld"))
        links = saved.locator("a")
        withheld = "iowa-map-bundle.js.txt"
        self.assertEqual(sorted(links.all_text_contents()), [name for name in names if name != withheld])
        self.assertEqual(self.page.request.head(f"{self.address}sources/{withheld}").status, 404)
        for link in links.all():
            address = link.evaluate("link => link.href")
            self.assertTrue(self.page.request.head(address).ok, address)

    def test_the_project_page_is_in_the_navigation(self):
        self.open("")
        self.page.locator(".md-header").get_by_role("link", name="Project").click()
        expect(self.page).to_have_url(self.address + "project/")
        menu = self.page.locator(".md-sidebar--primary")
        expect(menu.get_by_role("link", name="Decisions")).to_be_visible()
        expect(menu.get_by_role("link", name="Sources")).to_be_visible()

    def test_the_phone_menu_opens_the_project_page(self):
        self.open("", PHONE)
        self.page.locator('.md-header label[for="__drawer"]').tap()
        menu = self.page.locator(".md-sidebar--primary")
        expect(menu.locator('.md-nav__link[for="__toc"]')).to_be_visible()
        menu.get_by_role("link", name="Project").tap()
        expect(self.page).to_have_url(self.address + "project/")

    def test_the_phone_menu_omits_the_outline_while_a_term_is_followed(self):
        self.open(f"?edition={ENGLISH}&term=wirklichkeit", PHONE)
        self.page.locator('.md-header label[for="__drawer"]').tap()
        menu = self.page.locator(".md-sidebar--primary")
        expect(menu.get_by_role("link", name="Tractatus Logico-Philosophicus").last).to_be_visible()
        expect(menu.locator('.md-nav__link[for="__toc"]')).to_be_hidden()


if __name__ == "__main__":
    unittest.main()
