"""Development tasks for the Tractatus site."""

import sh


def serve() -> None:
    """Serve the site at http://127.0.0.1:11023/."""
    sh.mkdocs("serve", "--dev-addr", "127.0.0.1:11023", _fg=True)
