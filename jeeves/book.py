"""Print the illustrated page as PDF books, one for each edition."""

from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from typing import Annotated
import zlib

import sh
import typer

_ROOT = Path(__file__).resolve().parents[1]
# The fonts that the page brings along. Any other font comes from the computer.
_OWN_FONTS = ("EBGaramond", "TiroDevaHindi", "Garamond-Math", "NotoSansMath", "DejaVuSans")
_JPEG_QUALITY = 92
_PREPARE = """async () => {
    await loadPrintFonts();
    await Promise.all([["Book Math", "∃"], ["Book Signs", "✕"]].map(
        ([font, sign]) => document.fonts.load(`1em "${font}"`, sign)));
    const missing = ["EB Garamond", "Tiro Devanagari Hindi", "Book Math", "Book Signs"]
        .filter(font => ![...document.fonts].some(
            face => face.family.replaceAll('"', "") === font && face.status === "loaded"));
    if (missing.length) throw new Error(`These fonts did not load: ${missing.join(", ")}`);
    await Promise.all([...document.querySelectorAll("img.plate")].map(plate => {
        plate.loading = "eager";
        return plate.decode();
    }));
}"""


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *arguments):
        pass


@contextmanager
def _built_site():
    """Build the site in a temporary directory and serve it."""
    from mkdocs.commands.build import build
    from mkdocs.config import load_config

    with TemporaryDirectory() as site:
        build(load_config(str(_ROOT / "mkdocs.yml"), site_dir=site))
        with ThreadingHTTPServer(("127.0.0.1", 0), partial(_QuietHandler, directory=site)) as server:
            Thread(target=server.serve_forever, daemon=True).start()
            try:
                yield f"http://127.0.0.1:{server.server_port}/"
            finally:
                server.shutdown()


def _computer_fonts(pdf: bytes) -> list[str]:
    """Name the fonts in a PDF that do not belong to the book."""
    names = {name.decode() for name in re.findall(rb"/FontName\s*/(?:[A-Z]{6}\+)?([^\s/<>\[\]()]+)", pdf)}
    return sorted(name for name in names if not name.startswith(_OWN_FONTS))


def _is_shrunk(pdf: bytes) -> bool:
    """Tell whether the browser made the pages smaller, which it does when something is wider than its page."""
    for stream in re.finditer(rb"(?<!end)stream\r?\n", pdf):
        try:
            start = zlib.decompressobj().decompress(pdf[stream.end():stream.end() + 4096], 400)
        except zlib.error:
            continue
        # A page starts with its own scale. Then come its background and its contents, at 300 units for 96 pixels.
        scales = re.findall(rb"\s(\d[\d.]*) 0 0 \1 \S+ \S+ cm", start)
        if re.match(rb"\S+ 0 0 -\S+ \S+ \S+ cm\s", start) and any(float(scale) < 300 / 96 - 0.01 for scale in scales):
            return True
    return False


def _pdf(page) -> bytes:
    """Print the open page. `Page.pdf` of Playwright runs out of memory for a book of this size, so read it in parts."""
    browser = page.context.new_cdp_session(page)
    stream = browser.send("Page.printToPDF", {
        "transferMode": "ReturnAsStream",
        "preferCSSPageSize": True,
        "printBackground": True,
        "marginTop": 0,
        "marginBottom": 0,
        "marginLeft": 0,
        "marginRight": 0,
        "generateTaggedPDF": False,
    })["stream"]
    parts = []
    while True:
        part = browser.send("IO.read", {"handle": stream, "size": 2**23})
        parts.append(b64decode(part["data"]) if part.get("base64Encoded") else part["data"].encode())
        if part["eof"]:
            browser.send("IO.close", {"handle": stream})
            browser.detach()
            return b"".join(parts)


def _with_jpeg(pdf: bytes) -> bytes:
    """Store the pictures of a PDF as JPEG with the same pixels. Chromium stores them without loss, in far more space."""
    from pikepdf import Name, ObjectStreamMode, Pdf, Stream
    from PIL import Image

    with Pdf.open(BytesIO(pdf)) as book:
        for picture in book.objects:
            if not isinstance(picture, Stream) or picture.get("/Subtype") != Name.Image:
                continue
            size = picture.Width, picture.Height
            pixels = picture.read_bytes()
            # Transparency masks have one byte for each pixel and stay as they are.
            if picture.get("/Filter") != Name.FlateDecode or len(pixels) != size[0] * size[1] * 3:
                continue
            jpeg = BytesIO()
            Image.frombytes("RGB", size, pixels).save(jpeg, "JPEG", quality=_JPEG_QUALITY, subsampling=0, optimize=True)
            if jpeg.tell() < len(picture.read_raw_bytes()):
                picture.write(jpeg.getvalue(), filter=Name.DCTDecode)
        output = BytesIO()
        # Without object streams, the fonts and page sizes stay readable for the checks.
        book.save(output, object_stream_mode=ObjectStreamMode.disable)
        return output.getvalue()


def _print(address: str, edition: str) -> bytes:
    """Print one edition in a browser of its own, so that several can print at the same time."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright, playwright.chromium.launch() as browser:
        page = browser.new_page()
        page.goto(f"{address}illustrated/?edition={edition}")
        page.evaluate(_PREPARE)
        pdf = _pdf(page)
    if _is_shrunk(pdf):
        raise RuntimeError(f"The pages of {edition} are shrunk: something is wider than its page.")
    return _with_jpeg(pdf)


def _editions(address: str) -> list[str]:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright, playwright.chromium.launch() as browser:
        page = browser.new_page()
        page.goto(f"{address}illustrated/")
        return page.locator("#reading-edition option").evaluate_all("options => options.map(option => option.value)")


def print_book(
    editions: Annotated[list[str] | None, typer.Argument(help="Editions to print, such as `german`. Default: all.")] = None,
    directory: Annotated[Path, typer.Option(help="Where to write the PDF files.")] = _ROOT / "books",
) -> None:
    """Print the illustrated Tractatus as PDF books, with the Chromium of this project."""
    sh.Command(sys.executable)("-m", "playwright", "install", "--only-shell", "chromium", _fg=True)
    directory.mkdir(parents=True, exist_ok=True)
    with _built_site() as address, ThreadPoolExecutor(4) as pool:
        known = _editions(address)
        if unknown := set(editions or ()) - set(known):
            raise typer.BadParameter(f"{', '.join(sorted(unknown))}. Choose from: {', '.join(known)}")
        chosen = editions or known
        for edition, pdf in zip(chosen, pool.map(partial(_print, address), chosen)):
            target = directory / f"tractatus-{edition}.pdf"
            target.write_bytes(pdf)
            fonts = ", ".join(_computer_fonts(pdf))
            print(f"{target}: {len(pdf) / 1e6:.0f} MB" + (f". Fonts of this computer: {fonts}" if fonts else ""), flush=True)
