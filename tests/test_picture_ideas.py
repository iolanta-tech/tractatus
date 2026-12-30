"""Check that the record of picture ideas covers the illustrated book."""

from pathlib import Path
import unittest

from sparqld import Sparqld
import yaml

ROOT = Path(__file__).resolve().parents[1]
PLATE = "urn:tractatus:plate:"
REMARK = "urn:tractatus:remark:"
QUERY = """
PREFIX t: <urn:tractatus:>
SELECT ?plate ?image ?idea ?fit ?remark ?expressed WHERE {
  GRAPH ?graph {
    ?plate a t:Plate ; t:image ?image ; t:idea ?idea ; t:fit ?fit ; t:illustrates ?remark .
    BIND(EXISTS { ?plate t:expresses ?remark } AS ?expressed)
  }
}
"""


class PictureIdeasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        page = (ROOT / "docs/illustrated/index.md").read_text(encoding="utf-8")
        cls.book = yaml.safe_load(page.split("---\n")[1])["plates"]
        cls.ideas = {}
        store = Sparqld(ROOT / "illustrations", patterns=("**/*.yamlld",), watch=False)
        for row in store.query(QUERY):
            entry = cls.ideas.setdefault(row["plate"].value.removeprefix(PLATE), {
                "image": row["image"].value, "fit": row["fit"].value, "remarks": set(), "expressed": set(), "ideas": set(),
            })
            entry["ideas"].add(row["idea"].value)
            remark = row["remark"].value.removeprefix(REMARK)
            entry["remarks"].add(remark)
            if row["expressed"].value == "true":
                entry["expressed"].add(remark)

    def test_each_picture_has_one_idea_and_its_own_remarks(self):
        self.assertEqual(set(self.ideas), set(self.book))
        for key, plate in self.book.items():
            with self.subTest(plate=key):
                entry = self.ideas[key]
                self.assertEqual(entry["image"], f"docs/illustrated/{plate['file']}")
                self.assertEqual(entry["remarks"], set(plate.get("remarks", [key])))
                self.assertEqual(len(entry["ideas"]), 1)

    def test_a_picture_expresses_a_remark_unless_it_has_no_fit(self):
        for key, entry in self.ideas.items():
            with self.subTest(plate=key):
                self.assertIn(entry["fit"], {f"urn:tractatus:{fit}" for fit in ("clear", "loose", "none")})
                self.assertEqual(entry["fit"] == "urn:tractatus:none", not entry["expressed"])
