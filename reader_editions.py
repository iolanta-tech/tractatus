"""Render edition choices and alternative passages from the edition graphs."""

from html import escape
from pathlib import Path

import markdown


LANGUAGES = {"es": "Español", "hi": "हिन्दी", "it": "Italiano", "pt": "Português"}

LABELS = {
    "pears-mcguinness": "English · Pears–McGuinness",
    "ogden-ramsey": "English · Ogden–Ramsey",
    "german": "Deutsch · Wittgenstein",
}


def parallel_editions(env, parser_class, selected_editions):
    query = Path(env.project_dir, "docs/queries/parallel-editions.rq").read_text(
        encoding="utf-8"
    )
    editions = {"pears-mcguinness": LABELS["pears-mcguinness"]}
    grouped = {}
    for row in env.sparqld.query(query):
        number = row["number"].value
        edition = row["edition"].value
        language = row["language"].value
        editions[edition] = LABELS.get(
            edition, f"{LANGUAGES.get(language, language.upper())} · {row['name'].value}"
        )
        if number in selected_editions and edition != selected_editions[number]:
            grouped.setdefault(number, {}).setdefault(edition, []).append(row)

    output = {}
    for number, selected in selected_editions.items():
        passages = grouped.get(number, {})
        blocks = []
        for missing in editions.keys() - passages.keys() - {selected, "pears-mcguinness"}:
            blocks.append(
                f'<div class="passage missing-passage" data-edition="{escape(missing)}" hidden>'
                'Unavailable in this edition</div>'
            )
        for edition, entries in passages.items():
            language = entries[0]["language"].value
            text = entries[0]["text"].value
            if entries[0]["format"] and entries[0]["format"].value == "text/plain":
                content = escape(text).replace("\n", "<br>")
                page = entries[0]["page"]
                if page:
                    filename = Path(entries[0]["file"].value).name
                    content += (
                        f' <a class="source-page" href="sources/{escape(filename)}#page={int(page.value)}"'
                        f' target="_blank" rel="noopener" aria-label="PDF page {int(page.value)}">PDF</a>'
                    )
                blocks.append(
                    f'<div class="passage" data-edition="{escape(edition)}" lang="{escape(language)}" hidden>'
                    f'{content}</div>'
                )
                continue
            for entry in entries:
                if entry["noteNumber"] is None:
                    continue
                note_number = entry["noteNumber"].value
                note_label = f"{list(editions).index(edition)}-{number}-{note_number}"
                text = text.replace(f"[^{note_number}]", f"[^{note_label}]")
                text += f"\n\n[^{note_label}]: {entry['noteText'].value}"
            parser = parser_class()
            parser.feed(
                markdown.markdown(
                    text, extensions=["footnotes", "tables", "fenced_code"]
                )
            )
            blocks.append(
                f'<div class="passage" data-edition="{escape(edition)}" lang="{escape(language)}" hidden>'
                f"{''.join(parser.parts)}</div>"
            )
        output[number] = "\n".join(blocks)
    return editions, output
