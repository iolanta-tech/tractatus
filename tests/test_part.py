"""Check that the parts of the tests in CI hold every test."""

import re
import unittest
from collections import Counter
from pathlib import Path

import yaml

from tests.part import SLOW, divide, flatten

ROOT = Path(__file__).resolve().parents[1]


class PartTest(unittest.TestCase):
    def test_every_test_is_in_one_part(self):
        tests = list(flatten(unittest.defaultTestLoader.discover(str(ROOT / "tests"))))
        names = Counter(test.id() for test in tests)
        self.assertEqual(max(names.values()), 1)
        for count in (1, 4):
            parts = divide(tests, count)
            self.assertEqual(Counter(test.id() for part in parts for test in part), names)
            self.assertTrue(all(parts))
        self.assertLessEqual(set(SLOW), {name.rpartition(".")[2] for name in names})

    def test_ci_runs_every_part(self):
        workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
        job = workflow["jobs"]["test"]
        command = next(step["run"] for step in job["steps"] if "tests.part" in step.get("run", ""))
        count = int(re.search(r"tests\.part \$\{\{ matrix\.part \}\} (\d+)$", command)[1])
        self.assertEqual(job["strategy"]["matrix"]["part"], list(range(1, count + 1)))
