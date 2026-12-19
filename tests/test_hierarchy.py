"""Check hierarchy and edition queries against the source passages."""

from pathlib import Path
import unittest

from sparqld import Sparqld
import yaml


class HierarchyQueryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = Path(__file__).resolve().parents[1] / "docs"
        cls.store = Sparqld(cls.docs, patterns=("**/*.yamlld",), watch=False)

    def test_hierarchy_matches_nearest_numbering_prefix(self):
        source = yaml.safe_load(
            (self.docs / "editions/gutenberg-1922/de.yamlld").read_text()
        )
        remarks = {
            passage["number"]: passage["remark"] for passage in source["passages"]
        }
        parents = {}
        for number, remark in remarks.items():
            parent = number[:-1].rstrip(".")
            while parent and parent not in remarks:
                parent = parent[:-1].rstrip(".")
            if parent:
                parents[remark] = remarks[parent]

        triples = list(
            self.store.query((self.docs / "queries/hierarchy.rq").read_text())
        )
        actual_numbers = {
            (triple.object.value, triple.subject.value)
            for triple in triples
            if triple.predicate.value == "urn:tractatus:number"
        }
        actual_parents = {
            (triple.subject.value, triple.object.value)
            for triple in triples
            if triple.predicate.value == "urn:tractatus:parent"
        }
        self.assertEqual(len(actual_numbers), 526)
        self.assertEqual(len(actual_parents), 519)
        self.assertEqual(actual_numbers, set(remarks.items()))
        self.assertEqual(actual_parents, set(parents.items()))

    def test_remark_returns_all_editions(self):
        rows = list(self.store.query((self.docs / "queries/remark.rq").read_text()))
        self.assertEqual(
            {row["remark"].value for row in rows}, {"urn:tractatus:remark:2"}
        )
        self.assertEqual({row["number"].value for row in rows}, {"2"})
        self.assertEqual(
            {(row["edition"].value, row["text"].language) for row in rows},
            {
                ("urn:tractatus:edition:gutenberg-1922", "de"),
                ("urn:tractatus:edition:gutenberg-1922", "en"),
                ("urn:tractatus:edition:pears-mcguinness", "en"),
                ("urn:tractatus:edition:spanish", "es"),
                ("urn:tractatus:edition:wikisource-spanish", "es"),
                ("urn:tractatus:edition:italian", "it"),
                ("urn:tractatus:edition:portuguese", "pt"),
                ("urn:tractatus:edition:hindi", "hi"),
            },
        )
        self.assertEqual(len(rows), 8)


if __name__ == "__main__":
    unittest.main()
