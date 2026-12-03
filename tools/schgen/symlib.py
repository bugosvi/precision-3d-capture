"""Load symbols from the KiCad standard libraries and flatten `extends`."""

from __future__ import annotations

import copy
import os
from dataclasses import dataclass
from functools import lru_cache

from .sexpr import Sym, find, find_all, parse

KICAD_SYMBOL_DIR = os.environ.get("KICAD9_SYMBOL_DIR", "/usr/share/kicad/symbols")


@dataclass(frozen=True)
class Pin:
    number: str
    name: str
    etype: str
    x: float
    y: float
    angle: int
    unit: int
    hidden: bool


@lru_cache(maxsize=None)
def _load_lib(lib: str):
    path = os.path.join(KICAD_SYMBOL_DIR, f"{lib}.kicad_sym")
    with open(path, encoding="utf-8") as fh:
        root = parse(fh.read())
    return {s[1]: s for s in find_all(root, "symbol")}


def _rename(sym: list, new: str) -> None:
    old = sym[1]
    sym[1] = new
    for sub in find_all(sym, "symbol"):
        sub[1] = new + sub[1][len(old):]


def _set_prop(sym: list, key: str, value: str) -> None:
    for p in find_all(sym, "property"):
        if p[1] == key:
            p[2] = value
            return


def load_symbol(lib: str, name: str, rename: str | None = None, props: dict | None = None) -> list:
    """Return a standalone (flattened) copy of a library symbol."""
    lib_syms = _load_lib(lib)
    sym = copy.deepcopy(lib_syms[name])
    ext = find(sym, "extends")
    if ext is not None:
        parent = load_symbol(lib, ext[1])
        child_props = {p[1]: p for p in find_all(sym, "property")}
        merged = parent
        _rename(merged, name)
        for i, item in enumerate(merged):
            if isinstance(item, list) and item and item[0] == "property" and item[1] in child_props:
                merged[i] = child_props.pop(item[1])
        insert_at = max(
            (i for i, it in enumerate(merged) if isinstance(it, list) and it and it[0] == "property"),
            default=1,
        )
        for extra in child_props.values():
            insert_at += 1
            merged.insert(insert_at, extra)
        sym = merged
    if rename:
        _rename(sym, rename)
    for key, value in (props or {}).items():
        _set_prop(sym, key, value)
    return sym


def symbol_pins(sym: list) -> list[Pin]:
    pins = []
    base = sym[1]
    for sub in find_all(sym, "symbol"):
        unit = int(sub[1][len(base) + 1:].split("_")[0])
        for p in find_all(sub, "pin"):
            at = find(p, "at")
            hide = find(p, "hide")
            pins.append(
                Pin(
                    number=find(p, "number")[1],
                    name=find(p, "name")[1],
                    etype=str(p[1]),
                    x=float(at[1]),
                    y=float(at[2]),
                    angle=int(float(at[3])) if len(at) > 3 else 0,
                    unit=unit,
                    hidden=hide is not None and hide[1] == Sym("yes"),
                )
            )
    return pins


def symbol_property(sym: list, key: str) -> str | None:
    for p in find_all(sym, "property"):
        if p[1] == key:
            return p[2]
    return None


def unit_count(sym: list) -> int:
    base = sym[1]
    units = {int(sub[1][len(base) + 1:].split("_")[0]) for sub in find_all(sym, "symbol")}
    units.discard(0)
    return max(units) if units else 1
