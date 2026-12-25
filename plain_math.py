"""Recognize logical notation in the plain-text transcriptions."""

import re


# Match whole symbolic words. In particular, a Spanish "y" or Portuguese
# "a" in running text is not enough to identify an expression.
_ATOM = (
    r"(?<!\w)(?:[pξη] con barra|Def\.|[abfgxy]R[bxy]|"
    r"[abcdfgpqruvxyzACFNOPQRTVWXξνηΩμϕφψπχ]|[0-9]+|"
    r"[TVF]+|[TVF][pqr][TF]|P+[apqxξ]|P?f[abxy]+|"
    r"[FOϕ]u|[gϕ]a|[dϕNO]x|Nξ|Ω[νμ0-9]+x?)(?!\w)"
)
_OPERATOR = r"[∃⊃∨≡⊢∼~=+×|′]"
_PUNCTUATION = r"[()\[\].,:…‒-]|(?<=[OΩνμ0-9)])[’′'](?=[Ωax(])"
_EXPRESSION = re.compile(
    rf"(?:{_ATOM}|{_OPERATOR}|{_PUNCTUATION})(?:[ ]*(?:{_ATOM}|{_OPERATOR}|{_PUNCTUATION}))*"
)
_SYMBOLS = {
    "∃": r"\exists ",
    "⊃": r"\supset ",
    "∨": r"\vee ",
    "≡": r"\equiv ",
    "⊢": r"\vdash ",
    "∼": r"\sim ",
    "~": r"\sim ",
    "×": r"\times ",
    "′": r"{}^{\prime}",
    "’": r"{}^{\prime}",
    "'": r"{}^{\prime}",
    "ξ": r"\xi ",
    "η": r"\eta ",
    "Ω": r"\Omega ",
    "ν": r"\nu ",
    "μ": r"\mu ",
    "ϕ": r"\phi ",
    "φ": r"\varphi ",
    "ψ": r"\psi ",
    "π": r"\pi ",
    "χ": r"\chi ",
    "…": r"\ldots ",
    "‒": "-",
}


def _formula(match):
    original = match[0]
    expression = original.strip(" .,:…‒-")
    if expression.endswith("Def"):
        expression = expression.removesuffix("Def").rstrip()
    if not expression:
        return original
    for opening, closing in (("(", ")"), ("[", "]")):
        while expression.startswith(opening) and expression.count(
            opening
        ) > expression.count(closing):
            expression = expression[1:].lstrip()
        while expression.endswith(closing) and expression.count(
            closing
        ) > expression.count(opening):
            expression = expression[:-1].rstrip()
        if expression.endswith(opening) or expression.startswith(closing):
            expression = expression.removesuffix(opening).removeprefix(closing).strip()
    # Keep Spanish conjunctions and Romance articles in the prose. A
    # quantified y or the right-hand side of x = a belongs to the formula.
    if " y " in expression and "∃" not in expression:
        return " y ".join(
            _EXPRESSION.sub(_formula, piece) for piece in original.split(" y ")
        )
    if expression.endswith(" y") and "∃" not in expression and "=" not in expression:
        expression = expression[:-2].rstrip(" ,")
    if expression.endswith(" a") and not expression.endswith(("= a", "O’ a", "′ a")):
        expression = expression[:-2].rstrip(" ,")
    if expression.startswith("a ") and not expression.startswith(("a =", "a R", "a ,")):
        expression = expression[2:].lstrip()
    if not expression or not (
        re.search(_OPERATOR, expression)
        or re.search(
            r"[ξηΩνμϕφψπχ]|[TVF]{2}|\b(?:[pqrx]|[afg]R[bxy]|[fg][abxy]|[VPFT]p[FT])\b",
            expression,
        )
        or re.search(r"[FO][ (’′']|[pq]\s*[.Cz]\s*[pq]|\bP+[pq]\b", expression)
    ):
        return original
    start = original.index(expression)
    formula = expression.replace("Def.", r"\text{Def.}")
    formula = re.sub(r"(\w) con barra", r"\\bar{\1}", formula)
    tex = "".join(_SYMBOLS.get(symbol, symbol) for symbol in formula)
    return (
        original[:start]
        + "[math]"
        + re.sub(" +", " ", tex.strip())
        + "[/math]"
        + original[start + len(expression) :]
    )


def convert_passage(text):
    """Leave existing TeX intact, including display equations in Hindi."""
    text = text.replace("bDef.", "b Def.")
    parts = re.split(r"(\[math\].*?\[/math\])", text, flags=re.DOTALL)
    return "".join(
        part if part.startswith("[math]") else _EXPRESSION.sub(_formula, part)
        for part in parts
    )
