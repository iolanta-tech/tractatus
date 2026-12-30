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

    def test_phrase_is_a_term_and_an_occurrence_of_its_noun(self):
        filters = self.concordance.filters()
        phrase = filters["form-der-abbildung"]
        self.assertEqual(phrase["german"], "Form der Abbildung")
        self.assertEqual(
            phrase["numbers"], ["2.15", "2.151", "2.17", "2.172", "2.181", "2.2", "2.22"]
        )
        self.assertEqual(phrase["words"]["pears-mcguinness"]["label"], "pictorial form")
        self.assertEqual(phrase["words"]["ogden-ramsey"]["label"], "form of representation")
        form = filters["form"]
        self.assertLessEqual(set(phrase["numbers"]), set(form["numbers"]))
        for words in form["words"].values():
            self.assertEqual(words["exclude"], [])

    def test_index_includes_the_picture_theory_terms(self):
        self.assertLessEqual(
            {"bild", "sachlage", "satz", "sinn"}, set(self.concordance.filters())
        )

    def test_propositional_sign_matches_the_same_remarks_in_each_edition(self):
        numbers = self.concordance.occurrences["Satzzeichen"]
        self.assertIn("3.12", numbers["german"])
        self.assertEqual(numbers["pears-mcguinness"], numbers["german"])
        self.assertEqual(numbers["ogden-ramsey"], numbers["german"])

    def test_elucidation_includes_the_german_verb_and_is_labelled_with_the_noun(self):
        term = self.concordance.filters()["erläuterung"]
        self.assertEqual(term["german"], "Erläuterung")
        self.assertEqual(term["numbers"], ["3.263", "4.112", "6.54"])
        for edition, numbers in self.concordance.occurrences["Erläuterung"].items():
            self.assertEqual(numbers, set(term["numbers"]), edition)
