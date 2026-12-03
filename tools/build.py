#!/usr/bin/env python3
"""Regenerate the KiCad projects and, with --check, run ERC and export PDF, PNG, BOM and net lists.

    python3 tools/build.py            # write hardware/
    python3 tools/build.py --check    # also ERC + exports (needs kicad-cli 9, pdftoppm)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import gen_hat  # noqa: E402
import gen_ring  # noqa: E402
import netdump  # noqa: E402
from schgen.sch import render_symbol_lib  # noqa: E402
from schgen.sexpr import find_all, parse  # noqa: E402

HW = ROOT / "hardware"
DOCS = ROOT / "docs"
BUILD = ROOT / "build"

SYM_LIB_TABLE = """(sym_lib_table
  (version 7)
  (lib (name "scanner")(type "KiCad")(uri "${KIPRJMOD}/../lib/scanner.kicad_sym")(options "")(descr "Parts that are not in the KiCad standard library"))
)
"""

FOOTPRINT_DIR = Path(os.environ.get("KICAD9_FOOTPRINT_DIR", "/usr/share/kicad/footprints"))
# parts whose footprint is deliberately left for the layout phase
NO_FOOTPRINT_YET = {"NF2W757G-F1"}

BOM_FIELDS = "Reference,Value,Footprint,${QUANTITY},Manufacturer,MPN,Spec,${DNP}"
BOM_LABELS = "Refs,Value,Footprint,Qty,Manufacturer,MPN,Spec,DNP"


def kicad_pro(name: str) -> str:
    return json.dumps(
        {
            "board": {},
            "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
            "meta": {"filename": f"{name}.kicad_pro", "version": 3},
            "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
            "sheets": [],
            "text_variables": {},
        },
        indent=2,
    ) + "\n"


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def generate():
    symbols = {}
    names = []
    for gen in (gen_hat, gen_ring):
        proj, files = gen.build()
        out = HW / proj.name
        for fname, text in files.items():
            write(out / fname, text)
        write(out / f"{proj.name}.kicad_pro", kicad_pro(proj.name))
        write(out / "sym-lib-table", SYM_LIB_TABLE)
        symbols.update(proj.custom_symbols)
        names.append(proj.name)
    write(HW / "lib" / "scanner.kicad_sym", render_symbol_lib(symbols))
    return names


def run(*cmd) -> subprocess.CompletedProcess:
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True)


def check_footprints(name: str, netlist: Path) -> bool:
    """Every footprint must exist and have exactly the pads the symbol has pins."""
    root = parse(netlist.read_text())
    parts = {}
    for comp in find_all(find_all(root, "components")[0], "comp"):
        f = {c[0]: c[1] for c in comp[1:] if isinstance(c, list) and len(c) > 1}
        parts[f["ref"]] = (f.get("value", ""), f.get("footprint", ""))
    pins: dict[str, set] = {}
    for net in find_all(find_all(root, "nets")[0], "net"):
        for node in find_all(net, "node"):
            f = {c[0]: c[1] for c in node[1:] if isinstance(c, list)}
            pins.setdefault(f["ref"], set()).add(f["pin"])
    ok, pads_of, pending = True, {}, []
    for ref, (value, fp) in sorted(parts.items()):
        if not fp:
            if value in NO_FOOTPRINT_YET:
                pending.append(ref)
            else:
                print(f"   {ref}: no footprint")
                ok = False
            continue
        lib, fname = fp.split(":")
        path = FOOTPRINT_DIR / f"{lib}.pretty" / f"{fname}.kicad_mod"
        if not path.exists():
            print(f"   {ref}: footprint {fp} not found")
            ok = False
            continue
        if fp not in pads_of:
            pads_of[fp] = set(re.findall(r'\(pad "([^"]+)"', path.read_text()))
        if pads_of[fp] != pins.get(ref, set()):
            print(f"   {ref}: {fp} pads {sorted(pads_of[fp])} != symbol pins {sorted(pins.get(ref, set()))}")
            ok = False
    note = f" ({len(pending)} part(s) still without a footprint: {pending[0]} ...)" if pending else ""
    print(f"{name}: footprints {'ok' if ok else 'FAILED'}{note}")
    return ok


def check(name: str) -> bool:
    sch = HW / name / f"{name}.kicad_sch"
    BUILD.mkdir(exist_ok=True)
    ok = True

    rpt = BUILD / f"{name}-erc.json"
    run("kicad-cli", "sch", "erc", "--severity-all", "--format", "json", "-o", rpt, sch)
    data = json.loads(rpt.read_text())
    viol = [v for sh in data.get("sheets", []) for v in sh.get("violations", [])]
    print(f"{name}: ERC {len(viol)} violation(s)")
    for v in viol:
        where = "; ".join(i.get("description", "") for i in v.get("items", []))
        print(f"   [{v['severity']}] {v['type']}: {v['description']}  ({where})")
    ok &= not viol

    net = BUILD / f"{name}.net"
    r = run("kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", net, sch)
    ok &= r.returncode == 0 and check_footprints(name, net)
    nets = DOCS / "netlist" / f"{name}-nets.txt"
    nets.parent.mkdir(parents=True, exist_ok=True)
    nets.write_text(netdump.dump(net))

    bom = DOCS / "bom" / f"{name}-bom.csv"
    bom.parent.mkdir(parents=True, exist_ok=True)
    r = run("kicad-cli", "sch", "export", "bom", "-o", bom, "--fields", BOM_FIELDS, "--labels", BOM_LABELS,
            "--group-by", "Value,Footprint,MPN,Spec", "--sort-field", "Reference", "--ref-range-delimiter", "", sch)
    if r.returncode:
        print(r.stdout, r.stderr)
        ok = False

    pdf = DOCS / "schematic" / f"{name}.pdf"
    pdf.parent.mkdir(parents=True, exist_ok=True)
    r = run("kicad-cli", "sch", "export", "pdf", "-o", pdf, sch)
    if r.returncode:
        print(r.stdout, r.stderr)
        ok = False
    elif shutil.which("pdftoppm"):
        for old in pdf.parent.glob(f"{name}-*.png"):
            old.unlink()
        run("pdftoppm", "-png", "-r", "110", pdf, pdf.parent / name)
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="run ERC and export PDF, PNG, BOM and netlist")
    args = ap.parse_args()
    names = generate()
    print("generated:", ", ".join(names))
    if args.check:
        results = [check(n) for n in names]
        sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
