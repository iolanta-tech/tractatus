"""Development tasks for the Tractatus site."""

from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from urllib.parse import quote as _quote
from urllib.request import Request, urlopen as _urlopen

import sh

from jeeves.typescripts import ONTOLOGY, write_links

_SOURCES = {
    "klagge-wittgenstein-lectures-revisited.pdf": "https://www.nordicwittgensteinreview.com/article/download/3550/4197/9027",
    "gutenberg-1922-bilingual.tex": "https://www.gutenberg.org/files/5740/5740-t/5740-t.tex",
    "gutenberg-1922-bilingual.pdf": "https://www.gutenberg.org/files/5740/5740-pdf.pdf",
    "max-planck-1921-german.pdf": "https://pure.mpg.de/rest/items/item_2407573_3/component/file_2563973/content",
    "wittgenstein-project-english.html.txt": "https://www.wittgensteinproject.org/w/index.php/Tractatus_Logico-Philosophicus_(English)",
    "wittgenstein-project-german.html.txt": "https://www.wittgensteinproject.org/w/index.php/Logisch-philosophische_Abhandlung",
    "iowa-map.html.txt": "https://tractatus.lib.uiowa.edu/map/",
    "iowa-map-bundle.js.txt": "https://tractatus.lib.uiowa.edu/map/js/bundle.js",
    "wikisource-spanish.html.txt": "https://es.wikisource.org/wiki/Tractatus_Logico-Philosophicus",
    "wittgenstein-project-spanish.pdf": "https://books.wittgensteinproject.org/pdf/spanish/Tratado%20l%C3%B3gico-filos%C3%B3fico.pdf",
    "wittgenstein-project-italian.pdf": "https://books.wittgensteinproject.org/pdf/italian/Tractatus%20logico-philosophicus%20%28italiano%29.pdf",
    "wittgenstein-project-portuguese.pdf": "https://books.wittgensteinproject.org/pdf/portuguese/Tractatus%20Logico-Philosophicus%20%28portugu%C3%AAs%29.pdf",
    "wittgenstein-project-hindi.html.txt": "https://www.wittgensteinproject.org/w/index.php/" + _quote("ट्रैक्टेटस_लॉजिको-फ़िलोसॉफ़िकस"),
}


def serve() -> None:
    """Serve the site at http://127.0.0.1:11023/."""
    sh.mkdocs.serve("--dev-addr", "127.0.0.1:11023", _fg=True)


def fetch_sources() -> None:
    """Download the Tractatus editions and comparison sources."""
    directory = Path(__file__).resolve().parent.parent / "docs" / "sources"
    directory.mkdir(parents=True, exist_ok=True)
    failures = []
    for name, url in _SOURCES.items():
        try:
            request = Request(url, headers={"User-Agent": "TractatusReadingProject/0.1"})
            with _urlopen(request, timeout=60) as response:
                content = response.read()
            if len(content) < 1000 or (name.endswith(".pdf") and not content.startswith(b"%PDF-")):
                raise ValueError("The response is not the expected source file")
            (directory / name).write_bytes(content)
            print(f"Downloaded {name} ({len(content)} bytes)", flush=True)
        except (OSError, ValueError) as error:
            failures.append(f"{name}: {error}")
            print(f"Failed {name}: {error}", flush=True)
    if failures:
        raise RuntimeError(f"{len(failures)} source downloads failed")


def fetch_typescript_links() -> None:
    """Extract the typescript links from the current Wittgenstein ontology (83 MB)."""
    request = Request(ONTOLOGY, headers={"User-Agent": "TractatusReadingProject/0.1"})
    with TemporaryDirectory() as directory:
        ontology = Path(directory, "wittgenstein.owl")
        with _urlopen(request, timeout=60) as response, ontology.open("wb") as target:
            copyfileobj(response, target)
        print(f"Wrote {write_links(ontology, Path(__file__).resolve().parent.parent / 'docs')}")
