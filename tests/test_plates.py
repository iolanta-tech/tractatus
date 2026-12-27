import unittest

from tractatus.macros import _place, _sheets


class PlatesTest(unittest.TestCase):
    def test_a_shared_plate_opens_and_closes_at_its_first_and_last_remark(self):
        plate = {"remarks": ["1.1", "1.11"], "words_from": "55%"}
        self.assertEqual(_sheets({"1.1": plate}, ["1", "1.1", "1.11", "1.12"]), ({"1.1": plate}, {"1.11": plate}))

    def test_a_wrong_height_of_the_words_names_the_plate(self):
        for height in (None, 0.55, "abc", "-5%", "150%"):
            with self.subTest(height=height), self.assertRaisesRegex(ValueError, "Plate 1.1 .*words_from"):
                _sheets({"1.1": {"remarks": ["1.1"], "words_from": height}}, ["1", "1.1"])

    def test_words_above_a_drawing_end_below_their_start(self):
        for end in (None, 0.27, "150%", "8%", "5%"):
            with self.subTest(end=end), self.assertRaisesRegex(ValueError, "Plate 1.1 .*words_to"):
                _sheets({"1.1": {"remarks": ["1.1"], "words_from": "8%", "words_to": end}}, ["1", "1.1"])

    def test_a_drawing_below_its_words_cannot_have_a_page_of_its_own(self):
        plate = {"remarks": ["1.1"], "words_from": "8%", "words_to": "27%", "own_page": True}
        with self.assertRaisesRegex(ValueError, "Plate 1.1 .*page of its own"):
            _sheets({"1.1": plate}, ["1", "1.1"])

    def test_words_above_a_wide_drawing_need_a_start(self):
        plate = {"remarks": ["1.1"], "words_to": "27%", "width": 1500, "height": 600}
        with self.assertRaisesRegex(ValueError, "Plate 1.1 needs `words_to`"):
            _sheets({"1.1": plate}, ["1", "1.1"])

    def test_the_words_follow_a_wide_drawing(self):
        plate = {"remarks": ["1.1"], "width": 1500, "height": 600}
        self.assertEqual(_sheets({"1.1": plate}, ["1", "1.1"])[0], {"1.1": plate})
        start, drawing = _place(plate)
        self.assertAlmostEqual(drawing, 0.3)
        self.assertAlmostEqual(start, 0.33)
        self.assertAlmostEqual(_place(plate | {"words_from": "40%"})[0], 0.4)

    def test_the_words_follow_a_drawing_that_fills_its_own_page(self):
        plate = {"remarks": ["1.1"], "width": 1122, "height": 1402, "own_page": True}
        self.assertEqual(_sheets({"1.1": plate}, ["1", "1.1"])[0], {"1.1": plate})
        self.assertEqual(_place(plate), (1.03, None))


if __name__ == "__main__":
    unittest.main()
