"""Check that the reading selects text from the available edition graphs."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from sparqld import Sparqld

from tractatus.hooks import on_page_content
from tractatus.macros import PassageHTML, define_env
import yaml


class ReadingQueryTest(unittest.TestCase):
    def test_toc_label_follows_visible_passage_words(self):
        parser = PassageHTML()
        parser.feed("<p><em>Über</em>all</p><p>caf&eacute;</p><p>später</p>")
        self.assertEqual(parser.toc_label("2"), "2 Überall café…")
        self.assertEqual(PassageHTML().toc_label("3"), "3")

    def test_preserves_gaps_in_the_reading_edition(self):
        root = Path(__file__).resolve().parents[1]
        docs = root / "docs"
        with TemporaryDirectory() as temporary:
            target = Path(temporary) / "editions"
            (target / "pears-mcguinness").mkdir(parents=True)
            (target / "gutenberg-1922").mkdir()
            copyfile(docs / "editions/reader.yamlld", target / "reader.yamlld")
            copyfile(docs / "editions/context.yamlld", target / "context.yamlld")
            copyfile(
                docs / "editions/gutenberg-1922/en.yamlld",
                target / "gutenberg-1922/en.yamlld",
            )
            preferred = yaml.safe_load((docs / "editions/pears-mcguinness/en.yamlld").read_text())
            preferred["passages"] = [p for p in preferred["passages"] if p["number"] not in {"1", "2.01", "4.31"}]
            next(p for p in preferred["passages"] if p["number"] == "2.011")["text"] = " \n "
            (target / "pears-mcguinness/en.yamlld").write_text(
                yaml.safe_dump(preferred, allow_unicode=True), encoding="utf-8"
            )
            store = Sparqld(Path(temporary), patterns=("**/*.yamlld",), watch=False)
            query = (docs / "queries/english-translation.rq").read_text()
            rows = {row["number"].value: row for row in store.query(query)}
            self.assertEqual(len(rows), 526)
            for number in ("1", "2.01", "2.011", "4.31", "6.021"):
                self.assertEqual(rows[number]["edition"].value, "pears-mcguinness")
                self.assertIsNone(rows[number]["text"])
            self.assertIn("state of affairs", rows["2.012"]["text"].value)
            class Environment:
                project_dir = root
                sparqld = store
                page = SimpleNamespace()
                conf = SimpleNamespace(extra={})

                def macro(self, function):
                    self.render = function
                    return function

            env = Environment()
            define_env(env)
            rendered = env.render()
            self.assertEqual(
                set(env.conf.extra["editions"]["English"]),
                {"pears-mcguinness", "ogden-ramsey"},
            )
            self.assertNotIn('aria-label="Reading edition"', rendered)
            self.assertNotIn('aria-label="Compare with"', rendered)
            for number in rows:
                self.assertIn(
                    f'<div class="remark" id="{number}" data-remark="{number}" data-level="'
                    , rendered,
                )
                self.assertIn(
                    f'<a class="remark-number" href="#{number}" aria-label="Remark {number}">'
                    f'<b>{number}</b></a> ',
                    rendered,
                )
            for number, level in (("1", 0), ("2.01", 1), ("2.0201", 2), ("2.15121", 5)):
                self.assertIn(f'data-remark="{number}" data-level="{level}"', rendered)
            self.assertIn('href="#fn:ogden-ramsey-1-1"', rendered)
            self.assertIn('id="fn:ogden-ramsey-1-1"', rendered)
            self.assertIn('id="remark-2.014"', rendered)
            passage = rendered.split('id="4.31"', 1)[1].split('id="4.4"', 1)[0]
            self.assertIn("Unavailable in this edition", passage)
            self.assertEqual(on_page_content(rendered, page=env.page), rendered)
            self.assertEqual([item.id for item in env.page.toc], list("123456"))
            self.assertEqual(env.page.toc.items[0].title, "1")
            branch = env.page.toc.items
            for number in ("2", "2.1", "2.15", "2.151", "2.1512"):
                anchor = next(item for item in branch if item.id == number)
                self.assertEqual(anchor.url, f"#{number}")
                branch = anchor.children
            self.assertEqual(branch, [])


if __name__ == "__main__":
    unittest.main()
