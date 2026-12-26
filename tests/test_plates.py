import unittest

from tractatus.macros import _sheets


class PlatesTest(unittest.TestCase):
    def test_a_shared_plate_opens_and_closes_at_its_first_and_last_remark(self):
        plate = {"remarks": ["1.1", "1.11"], "words_from": "55%"}
        self.assertEqual(_sheets({"1.1": plate}, ["1", "1.1", "1.11", "1.12"]), ({"1.1": plate}, {"1.11": plate}))

    def test_a_wrong_height_of_the_words_names_the_plate(self):
        for height in (None, 0.55, "abc", "-5%", "150%"):
            with self.subTest(height=height), self.assertRaisesRegex(ValueError, "Plate 1.1 .*words_from"):
                _sheets({"1.1": {"remarks": ["1.1"], "words_from": height}}, ["1", "1.1"])


if __name__ == "__main__":
    unittest.main()
