"""Check edition-specific word matches and filters."""

from pathlib import Path
from types import SimpleNamespace
import unittest

from sparqld import Sparqld

from tractatus.concordance import Concordance


class ConcordanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        store = Sparqld(root / "docs", patterns=("**/*.yamlld",), watch=False)
        cls.concordance = Concordance(SimpleNamespace(project_dir=root, sparqld=store))

    def test_atomic_fact_has_distinct_german_term(self):
        facts = self.concordance.occurrences["Tatsache"]
        self.assertIn("2.01", facts["ogden-ramsey"])
        self.assertNotIn("2.01", facts["pears-mcguinness"])
        self.assertNotIn("2.01", facts["german"])

    def test_german_term_selects_the_remarks(self):
        filters = self.concordance.filters()
        self.assertIn("2", filters["tatsache"]["numbers"])
        self.assertNotIn("2.01", filters["tatsache"]["numbers"])
        self.assertIn("2.01", filters["sachverhalt"]["numbers"])
        self.assertEqual(len(filters["tatsache"]["numbers"]), 36)

    def test_words_are_specific_to_the_edition(self):
        term = self.concordance.filters()["sachverhalt"]
        self.assertEqual(term["german"], "Sachverhalt")
        for edition, label in {
            "german": "Sachverhalt",
            "pears-mcguinness": "state of affairs",
            "ogden-ramsey": "atomic fact",
        }.items():
            self.assertEqual(term["words"][edition]["label"], label)
            self.assertIn(label, term["words"][edition]["forms"])

    def test_longer_terms_are_excluded_from_shorter_ones(self):
        filters = self.concordance.filters()
        fact = filters["tatsache"]["words"]
        self.assertEqual(fact["ogden-ramsey"]["exclude"], ["atomic fact", "atomic facts"])
        self.assertEqual(fact["pears-mcguinness"]["exclude"], [])
        proposition = filters["satz"]["words"]["pears-mcguinness"]
        self.assertIn("elementary propositions", proposition["exclude"])

    def test_index_includes_the_picture_theory_terms(self):
        self.assertLessEqual(
            {"bild", "sachlage", "satz", "sinn"}, set(self.concordance.filters())
        )
