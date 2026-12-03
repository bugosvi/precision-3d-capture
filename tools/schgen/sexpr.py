"""Minimal S-expression reader/writer for KiCad files.

Lists are Python lists, quoted strings are `str`, bare tokens are `Sym`.
"""

from __future__ import annotations


class Sym(str):
    """A bare (unquoted) token."""

    __slots__ = ()

    def __repr__(self) -> str:
        return f"Sym({str.__repr__(self)})"


def parse(text: str):
    pos = 0
    n = len(text)
    stack: list[list] = [[]]
    while pos < n:
        c = text[pos]
        if c in " \t\r\n":
            pos += 1
        elif c == "(":
            new: list = []
            stack[-1].append(new)
            stack.append(new)
            pos += 1
        elif c == ")":
            stack.pop()
            pos += 1
        elif c == '"':
            pos += 1
            out = []
            while text[pos] != '"':
                if text[pos] == "\\":
                    pos += 1
                    esc = text[pos]
                    out.append({"n": "\n", "t": "\t", "r": "\r"}.get(esc, esc))
                else:
                    out.append(text[pos])
                pos += 1
            pos += 1
            stack[-1].append("".join(out))
        else:
            start = pos
            while pos < n and text[pos] not in ' \t\r\n()"':
                pos += 1
            stack[-1].append(Sym(text[start:pos]))
    if len(stack) != 1 or len(stack[0]) != 1:
        raise ValueError("unbalanced s-expression")
    return stack[0][0]


def _quote(s: str) -> str:
    return (
        '"'
        + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
        + '"'
    )


def _atom(x) -> str:
    if isinstance(x, Sym):
        return str(x)
    if isinstance(x, str):
        return _quote(x)
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, float):
        s = f"{x:.4f}".rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    return str(x)


def dumps(node, indent: int = 0) -> str:
    if not isinstance(node, list):
        return _atom(node)
    if all(not isinstance(c, list) for c in node):
        return "(" + " ".join(_atom(c) for c in node) + ")"
    pad = "\t" * (indent + 1)
    parts = []
    head = []
    i = 0
    while i < len(node) and not isinstance(node[i], list):
        head.append(_atom(node[i]))
        i += 1
    out = "(" + " ".join(head)
    for child in node[i:]:
        parts.append("\n" + pad + dumps(child, indent + 1))
    return out + "".join(parts) + "\n" + "\t" * indent + ")"


def find(node, name):
    """First child list whose head is `name`."""
    for c in node:
        if isinstance(c, list) and c and c[0] == name:
            return c
    return None


def find_all(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]
