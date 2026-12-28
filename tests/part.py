"""Run one of several parts of the tests, so that CI can run the parts at the same time.

For the first of four parts: python -m tests.part 1 4
"""

import sys
import unittest
from pathlib import Path

# Seconds that the longest tests take. A test that is not listed counts as ORDINARY.
SLOW = {
    "test_the_remarks_of_a_sheet_stand_on_its_calm_part_in_each_edition": 100,
    "test_an_edition_becomes_a_book": 65,
    "test_the_illustrated_page_prints_as_a_book": 45,
    "test_an_unknown_edition_is_refused": 15,
}
ORDINARY = 3


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def seconds(test):
    return SLOW.get(test.id().rpartition(".")[2], ORDINARY)


def divide(tests, count):
    """Give each test, from the longest to the shortest, to the part with the least work."""
    parts = [[] for _ in range(count)]
    for test in sorted(tests, key=lambda test: (-seconds(test), test.id())):
        min(parts, key=lambda part: sum(map(seconds, part))).append(test)
    # The tests of one class stay together, so that its site is built once.
    return [sorted(part, key=lambda test: test.id()) for part in parts]


def main(number, count):
    if not 1 <= number <= count:
        sys.exit(f"There is no part {number} of {count}.")
    tests = flatten(unittest.defaultTestLoader.discover(str(Path(__file__).parent)))
    part = unittest.TestSuite(divide(tests, count)[number - 1])
    print(f"Part {number} of {count}: {part.countTestCases()} tests", flush=True)
    result = unittest.TextTestRunner(verbosity=2, durations=5).run(part)
    sys.exit(not result.wasSuccessful())


if __name__ == "__main__":
    main(*map(int, sys.argv[1:]))
