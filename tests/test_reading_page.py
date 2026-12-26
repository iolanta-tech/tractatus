"""Check the reading page in Chromium against the use cases in docs/AGENTS.md.

Install the browser once: playwright install --only-shell chromium
"""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from mkdocs.commands.build import build
from mkdocs.config import load_config
from playwright.sync_api import expect, sync_playwright

ENGLISH = "pears-mcguinness"
DESKTOP = {"viewport": {"width": 1440, "height": 900}}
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
        expect(menu.get_by_role("link", name="Roadmap")).to_be_visible()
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
