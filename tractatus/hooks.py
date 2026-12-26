"""Replace the page outline with the outline of the remarks."""


def on_page_content(html, *, page, **kwargs):
    if hasattr(page, "reading_toc"):
        page.toc = page.reading_toc
    return html
