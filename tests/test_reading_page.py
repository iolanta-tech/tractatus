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

    def test_the_phone_settings_bar_does_not_cover_the_followed_word(self):
        self.open(f"?edition={ENGLISH}#2.06", PHONE)
        self.settle()
        self.page.touchscreen.tap(*self.word("2.06", "reality"))
        expect(self.label).to_have_text("Wirklichkeit (26)")
        self.settle()
        bar = self.page.locator(".reader-controls").bounding_box()
        edge = bar["y"] + bar["height"]
        self.assertGreaterEqual(self.top("2.06"), edge)
        self.assertGreater(self.word("2.06", "reality")[1], edge)


if __name__ == "__main__":
    unittest.main()
