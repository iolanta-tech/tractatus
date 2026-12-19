"""Index word forms and matching remarks in each edition."""

from collections import defaultdict
from pathlib import Path

EDITIONS = {
    "sparqld:editions/gutenberg-1922/de.yamlld": "german",
    "sparqld:editions/pears-mcguinness/en.yamlld": "pears-mcguinness",
    "sparqld:editions/gutenberg-1922/en.yamlld": "ogden-ramsey",
}


def hierarchy(numbers):
    children = defaultdict(list)
    parents = {}
    for number in numbers:
        parent = number[:-1].rstrip(".")
        while parent and parent not in numbers:
            parent = parent[:-1].rstrip(".")
        parents[number] = parent
        children[parent].append(number)
    return parents, children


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
        if edition == "german":
            return term
        return min(self.words[term][edition], key=lambda word: (len(word), word))

    def filters(self):
        return {
            edition: {
                term.lower(): {
                    "label": self.label(term, edition),
                    "numbers": sorted(self.occurrences[term][edition]),
                    "forms": sorted(self.words[term][edition]),
                }
                for term in self.words
                if self.words[term][edition]
            }
            for edition in EDITIONS.values()
        }
