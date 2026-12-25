"""Translate the Iowa transcription's formula markup to TeX."""

import re
from html import unescape


SYMBOLS = str.maketrans({
    "~": r"\sim ", "∃": r"\exists ", "⊃": r"\supset ", "∨": r"\vee ",
    "⊢": r"\vdash ", "≡": r"\equiv ", "ℵ": r"\aleph ", "…": r"\ldots ",
    "Ω": r"\Omega ", "ξ": r"\xi ", "η": r"\eta ", "φ": r"\varphi ",
    "ψ": r"\psi ", "ν": r"\nu ", "μ": r"\mu ", "κ": r"\kappa ",
    "×": r"\times ", "½": r"\frac{1}{2}", "♯": r"\sharp ", "♭": r"\flat ",
    "−": "-", "\xa0": r"\,", "\u2009": r"\,",
})


def _summation(match):
    # The Iowa tables position the limits and binomial entries in separate cells.
    cells = re.findall(r"<td[^>]*>(.*?)</td>", match[0], re.S)
    left, upper, _, pair, right, _, lower = (
        cells if len(cells) == 7 else ["", *cells]
    )
    top, bottom = pair.split("<br />")
    formula = rf"{left}\displaystyle\sum_{{{lower}}}^{{{upper}}}\binom{{{top}}}{{{bottom}}}{right}"
    formula = formula.replace('<span class="largeparen">)</span>', "")
    formula = formula.replace("<sub>", "_{").replace("</sub>", "}")
    return "$" + re.sub("<[^>]+>", "", formula).translate(SYMBOLS) + "$"


def convert_passage(text):
    """Preserve surrounding HTML and convert the edition's nested math spans."""
    text = re.sub(r'<table class="possibilities">.*?</table>', _summation, text, flags=re.S)
    output = []
    stack = []
    formula = []
    for token in re.split(r"(<[^>]+>)", text):
        if not stack:
            if token == '<span class="mathmode">':
                stack.append("mathmode")
            elif not token.startswith("<"):
                # The transcription also quotes individual connectives in prose.
                output.append(re.sub(
                    r"\$[^$]+\$|[∨⊃~=]",
                    lambda match: match[0] if match[0].startswith("$") else "$" + match[0].translate(SYMBOLS) + "$",
                    token,
                ))
            else:
                output.append(token)
        elif token.startswith("</"):
            style = stack.pop()
            if not stack:
                if "".join(formula).strip():
                    output.append("$" + "".join(formula).strip() + "$")
                formula.clear()
            elif style in {"overlined", "mathrm", "nop", "sub", "sup"}:
                formula.append("}")
        elif token.startswith("<"):
            style = token.split('"')[1] if token.startswith("<span ") else token[1:-1]
            stack.append(style)
            if style in {"mathrm", "nop"}:
                formula.append(r"\mathrm{")
            elif style == "overlined":
                formula.append(r"\overline{")
            elif style in {"sub", "sup"}:
                if not formula:
                    formula.append("{}")
                formula.append("_{" if style == "sub" else "^{")
        elif stack[-1] == "mathrel" and token in {".", ".|."}:
            formula.append(r"\," + token + r"\,")
        elif stack[-1] == "mathop":
            formula.append(unescape(token).replace("’", r"{}^{\prime}").translate(SYMBOLS))
        elif token == "I write":
            formula.append(r"\text{I write}")
        else:
            formula.append(unescape(token).translate(SYMBOLS))
    if stack:
        raise ValueError("Unclosed formula in the Iowa transcription")
    return "".join(output)
