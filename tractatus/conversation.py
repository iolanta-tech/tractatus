"""Render a recorded agent conversation from its saved prompts and responses."""

import re
from pathlib import Path
from textwrap import indent

_MESSAGES = (
    ("user.prompt", "You", "agent-user"),
    ("claude.response", "Claude", "agent-claude"),
)
_LIST_OR_TABLE = re.compile(r"\s*([-*+] |\d+\. |\|)")


def _separate_blocks(text: str) -> str:
    """Put an empty line before each list or table, which Python-Markdown needs."""
    lines = []
    fenced = False
    for line in text.splitlines():
        previous = lines[-1] if lines else ""
        starts_block = _LIST_OR_TABLE.match(line) and not _LIST_OR_TABLE.match(previous)
        if starts_block and previous and not previous.startswith(" ") and not fenced:
            lines.append("")
        if line.lstrip().startswith("```"):
            fenced = not fenced
        lines.append(line)
    return "\n".join(lines)


def _message(source: Path) -> str:
    return indent(_separate_blocks(source.read_text(encoding="utf-8")).strip(), "    ")


def render_turn(directory: Path) -> str:
    """Show one prompt and its response as admonitions."""
    return "\n".join(
        f'!!! {style} "{speaker}"\n\n{_message(directory / filename)}\n'
        for filename, speaker, style in _MESSAGES
    )
