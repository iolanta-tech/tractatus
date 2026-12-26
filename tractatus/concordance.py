"""Index word forms and matching remarks in each edition."""

from collections import defaultdict
from pathlib import Path

EDITIONS = {
    "sparqld:editions/gutenberg-1922/de.yamlld": "german",
    "sparqld:editions/pears-mcguinness/en.yamlld": "pears-mcguinness",
    "sparqld:editions/gutenberg-1922/en.yamlld": "ogden-ramsey",
}


class Concordance:
    def __init__(self, env):
        def query(name):
            source = Path(env.project_dir, "docs/queries", name + ".rq")
            return env.sparqld.query(source.read_text(encoding="utf-8"))

        self.occurrences = defaultdict(lambda: defaultdict(set))
        self.words = defaultdict(lambda: defaultdict(set))
        for row in query("occurrences"):
            term = row["term"].value.split(":")[-1]
            number = row["number"].value
            edition = EDITIONS[row["edition"].value]
            word = row["word"].value
            self.occurrences[term][edition].add(number)
            self.words[term][edition].add(word)

    def label(self, term, edition):
        return min(self.words[term][edition], key=lambda word: (len(word), word))

    def excluded(self, term, edition):
        """List phrases of other terms that contain a word of this term.

        Keep a phrase whose German contains this term: "Form der Abbildung" is
        an occurrence of "Form", but "atomic fact" is not one of "Tatsache".
        """
        return sorted(
            phrase
            for other in self.words
            if other != term and not self.phrases(term, other, "german")
            for phrase in self.phrases(term, other, edition)
        )

    def phrases(self, term, other, edition):
        """List phrases of the other term that contain a word of this term."""
        words = {word.lower() for word in self.words[term][edition]}
        return [
            phrase
            for phrase in self.words[other][edition]
            if words & set(phrase.lower().split())
        ]

    def filters(self):
        """Select remarks by the German term. Give each edition's own words."""
        return {
            term.lower(): {
                "german": self.label(term, "german"),
                "numbers": sorted(self.occurrences[term]["german"]),
                "words": {
                    edition: {
                        "label": self.label(term, edition),
                        "forms": sorted(self.words[term][edition]),
                        "exclude": self.excluded(term, edition),
                    }
                    for edition in EDITIONS.values()
                    if self.words[term][edition]
                },
            }
            for term in list(self.words)
        }
