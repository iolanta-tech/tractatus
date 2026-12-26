"""Check how a recorded agent conversation is rendered."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tractatus.conversation import render_turn


class ConversationTest(unittest.TestCase):
    def render(self, response):
        with TemporaryDirectory() as directory:
            Path(directory, "user.prompt").write_text("Hello\n", encoding="utf-8")
            Path(directory, "claude.response").write_text(response, encoding="utf-8")
            return render_turn(Path(directory))

    def test_a_list_directly_after_text_gets_an_empty_line(self):
        self.assertIn("    Done\n\n    - one\n    - two", self.render("Done\n- one\n- two\n"))

    def test_a_table_directly_after_text_gets_an_empty_line(self):
        self.assertIn("    Done\n\n    | a |\n    |---|", self.render("Done\n| a |\n|---|\n"))

    def test_code_keeps_its_lines(self):
        code = "```\ntext\n- one\n```"
        self.assertIn("    text\n    - one\n", self.render(code))
