# Tractatus Logico-Philosophicus

The source of [tractatus.iolanta.tech](https://tractatus.iolanta.tech/), a site for reading Ludwig Wittgenstein's *Tractatus* in German, English, Spanish, Italian, Portuguese and Hindi.

- **[Read and compare](https://tractatus.iolanta.tech/):** two editions side by side, remark by remark. Click a term to see every remark that has it in the German.
- **[Illustrated book](https://tractatus.iolanta.tech/illustrated/):** the full text with pictures, on the web or as a [PDF](https://github.com/iolanta-tech/tractatus/releases/tag/book) for each edition, about 115 MB each.
- **[Data](https://tractatus.iolanta.tech/project/reuse/):** the editions and an index of German terms as a knowledge graph, which you can query with a coding agent.

## Work on the site

You need [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/iolanta-tech/tractatus
cd tractatus
uv sync
uv run j serve
```

The site is then at <http://127.0.0.1:11023/>.

| Command | Result |
| --- | --- |
| `uv run j print-book german` | Prints one edition as a PDF in `books/`. Without a name, it prints all of them. |
| `uv run j parse` | Writes the edition graphs again from the saved sources. |
| `uv run j fetch-sources` | Downloads the saved sources again. |
| `uv run python -m unittest discover -s tests` | Runs the tests. Run `uv run playwright install chromium` once before. |

Each push to `main` runs the tests, prints the PDFs and publishes the site.

## Layout

| Path | Contents |
| --- | --- |
| `docs/editions/` | The text of each edition, as YAML-LD |
| `docs/terms/` | The index of German terms |
| `docs/queries/` | SPARQL queries over the graph |
| `docs/sources/` | Saved copies of the published sources |
| `docs/illustrated/` | The illustrated book and its pictures |
| `docs/project/decisions/` | Decisions about the site and its sources |
| `illustrations/` | The idea behind each picture, as YAML-LD. It is not part of the site. |
| `tractatus/` | Code that turns the graph into pages |
| `jeeves/` | The `j` commands |

[AGENTS.md](AGENTS.md) holds the rules for coding agents.

## Reuse terms

Each edition has its own terms. [Sources](https://tractatus.iolanta.tech/project/decisions/use-published-editions/) lists them, with the origin of each saved file.
