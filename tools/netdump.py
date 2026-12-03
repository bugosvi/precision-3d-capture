#!/usr/bin/env python3
"""Turn a KiCad netlist into reviewable text, one net per line: NAME: REF.pin(function) ..."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schgen.sexpr import find_all, parse  # noqa: E402


def _key(node):
    m = re.match(r"([A-Za-z#]+)(\d+)", node[0])
    pin = int(node[1]) if node[1].isdigit() else 10**6
    return (m.group(1), int(m.group(2)), pin, node[1]) if m else (node[0], 0, pin, node[1])


def dump(path: Path) -> str:
    root = parse(Path(path).read_text())
    rows = []
    for net in find_all(find_all(root, "nets")[0], "net"):
        name = [c for c in net if isinstance(c, list) and c[0] == "name"][0][1]
        nodes = []
        for node in find_all(net, "node"):
            f = {c[0]: c[1] for c in node[1:] if isinstance(c, list)}
            nodes.append((f["ref"], f["pin"], f.get("pinfunction", "")))
        rows.append((name.replace("{slash}", "/"), sorted(nodes, key=_key)))
    lines = []
    for name, nodes in sorted(rows, key=lambda r: (r[0].startswith("unconnected-"), r[0].lower())):
        lines.append(f"{name}: " + " ".join(f"{r}.{p}" + (f"({fn})" if fn else "") for r, p, fn in nodes))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    sys.stdout.write(dump(Path(sys.argv[1])))
