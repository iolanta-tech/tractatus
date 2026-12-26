"""Render the links from a remark to its passages in the typescripts."""

from collections import defaultdict
from html import escape
from pathlib import Path
import re

from urllib.parse import unquote


def page_order(address):
    """Sort by leaf, inserted leaf such as 42a, side, and position on the page."""
    leaf, inserted, side, position = re.search(r",(\d+)(a?)([rv])\[(\d+)\]", unquote(address)).groups()
    return int(leaf), inserted, side, int(position)


class Typescripts:
    def __init__(self, env):
        query = Path(env.project_dir, "docs/queries/typescripts.rq").read_text(encoding="utf-8")
        self.transcriptions = defaultdict(lambda: defaultdict(list))
        for row in env.sparqld.query(query):
            number = row["remark"].value.removeprefix("urn:tractatus:remark:")
            self.transcriptions[number][row["typescript"].value].append(row["transcription"].value)

    def render(self, number):
        links = []
        for typescript, addresses in self.transcriptions.get(number, {}).items():
            for index, address in enumerate(sorted(addresses, key=page_order), 1):
                label = typescript if len(addresses) == 1 else f"{typescript}, passage {index}"
                links.append(
                    f'<a href="{escape(address, quote=True)}" target="_blank" rel="noopener">{escape(label)}</a>'
                )
        return f'<p class="typescripts">{" · ".join(links)}</p>' if links else ""
