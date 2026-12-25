"""Restore mathematical notation split by the Gutenberg Markdown transcription."""

import re


def convert_passage(text):
    """Preserve existing TeX and include adjacent symbols in the same expression."""
    text = re.sub(r"\(([WTF–]{2,})\)\(\$p(?:\$, \$|, )q\$\)", r"$(\1)(p, q)$", text)
    text = text.replace("“=”", "“$=$”")
    text = text.replace("P, Q, R,", "$P, Q, R$,")
    text = re.sub(r"\(=\s\[([^\]]+)\]\)", lambda match: "($= [" + match[1].replace("$", "") + "]$)", text)
    text = text.replace(r"($\overline{\xi}$) = (P, Q, R)", r"$(\overline{\xi}) = (P, Q, R)$")
    return re.sub(r"\$\$[^$]+\$\$|\$[^$]+\$|\\ldots|2 \+ 2| = ", lambda m: {
        r"\ldots": r"$\ldots$", "2 + 2": "$2 + 2$", " = ": " $=$ ",
    }.get(m[0], m[0]), text)
