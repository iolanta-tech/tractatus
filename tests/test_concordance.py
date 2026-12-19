"""Check edition-specific word matches and filters."""

from pathlib import Path
from types import SimpleNamespace
import unittest

from sparqld import Sparqld

from concordance import Concordance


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

    def test_filters_use_edition_specific_words_and_counts(self):
        filters = self.concordance.filters()
        for edition, label in {
            "german": "Sachverhalt",
            "pears-mcguinness": "state of affairs",
            "ogden-ramsey": "atomic fact",
        }.items():
            term = filters[edition]["sachverhalt"]
            self.assertEqual(term["label"], label)
            self.assertIn(label, term["forms"])
            self.assertEqual(
                term["numbers"], sorted(self.concordance.occurrences["Sachverhalt"][edition])
            )

    def test_filter_preserves_proposition_numbers(self):
        filters = self.concordance.filters()
        german = filters["german"]
        self.assertIn("2", german["tatsache"]["numbers"])
        self.assertNotIn("2.01", german["tatsache"]["numbers"])
        self.assertIn("2.01", german["sachverhalt"]["numbers"])
        self.assertIn("2.03", filters["pears-mcguinness"]["gegenstand"]["numbers"])
