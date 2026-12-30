"""Render the key to the logical signs, for its page on the site and for the printed book."""

from html import escape
import re

from tractatus.reader_editions import typeset


# The sign in the book, its modern form, how to read it, and a remark that has it.
_SIGNS = [
    (r"\sim p", r"\neg p", "not $p$", "5.51"),
    (r"p \mathbin{.} q", r"p \wedge q", "$p$ and $q$", "5.1241"),
    (r"p \vee q", r"p \vee q", "$p$ or $q$, or both", "5.513"),
    (r"p \supset q", r"p \rightarrow q", "if $p$, then $q$", "6.1201"),
    (r"p \equiv q", r"p \leftrightarrow q", "if $p$, then $q$; and if $q$, then $p$", "5.101"),
    (r"p \mathbin{\vert} q", r"p \downarrow q", "neither $p$ nor $q$; in many later books, the stroke means “not both”", "5.1311"),
    (r"(x) \mathbin{.} fx", r"\forall x \, fx", "$fx$ is true for every $x$", "5.441"),
    (r"(\exists x) \mathbin{.} fx", r"\exists x \, fx", "$fx$ is true for at least one $x$", "5.441"),
    (r"aRb", r"R(a, b)", "$a$ stands in the relation $R$ to $b$", "3.1432"),
    (r"O' a", r"O(a)", "the operation $O$ applied to $a$", "5.2521"),
    (r"\xi", r"x", "a variable: it stands for any of its values", "5.2521"),
    (r"a = b \; \text{Def.}", r"b \coloneqq a", "$b$ is a new sign for $a$", "4.241"),
]
# Formulas of the book whose dots group, and their form with brackets.
_DOTS = [
    (r"q : p \vee \sim p", r"q \wedge (p \vee \neg p)", "5.513"),
    (r"(\exists x) : aRx \mathbin{.} xRb", r"\exists x \, (aRx \wedge xRb)", "4.1252"),
    (r"(x) : fx \mathbin{.} \supset \mathbin{.} x = a", r"\forall x \, (fx \rightarrow x = a)", "5.5301"),
    (r"(p \supset q) \mathbin{.} (p) : \supset : (q)", r"((p \rightarrow q) \wedge p) \rightarrow q", "6.1201"),
]


def _formulas(text):
    return re.sub(r"\$([^$]+)\$", lambda match: typeset(match[1]), text)


def _table(header, rows):
    head = "".join(f'<th scope="col">{name}</th>' for name in header)
    body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def render_signs(text_address=""):
    """Give the key as HTML. `text_address` leads to the page with the remarks."""
    def remark(number):
        return f'<a href="{escape(text_address, quote=True)}#{number}">{number}</a>'

    signs = _table(("In the book", "Today", "Read", "Remark"), (
        (typeset(sign), typeset(modern), _formulas(words), remark(number)) for sign, modern, words, number in _SIGNS
    ))
    dots = _table(("In the book", "Today", "Remark"), (
        (typeset(formula), typeset(modern), remark(number)) for formula, modern, number in _DOTS
    ))
    return "".join((
        signs,
        "<p><strong>Dots.</strong> A dot or a colon between two propositions means “and”. ",
        _formulas(
            r"Beside $\text{⊃}$, $\text{∨}$, $\text{≡}$ or $\text{|}$, or after $(x)$ or $(\exists x)$, it is a bracket. "
            "A colon reaches further than a dot.</p>"
        ),
        dots,
        "<p><strong>Letters.</strong> Wittgenstein’s own notation has different letters for different objects (",
        remark("5.53"),
        _formulas(
            r"). There, $(\exists x, y) \mathbin{.} f(x, y)$ means "
            r"$\exists x \, \exists y \, (x \neq y \wedge f(x, y))$. "
        ),
        "Where he quotes Russell’s notation, two letters can stand for one object (", remark("5.532"), ").</p>",
        '<p class="signs-wikisource"><strong>Spanish Wikisource.</strong> This edition has other characters in place of five logical signs: ',
        _formulas(r"P for $\text{~}$, C for $\text{∨}$, z for $\text{⊃}$, + for $\text{≡}$, and d for $\text{∃}$.</p>"),
    ))
