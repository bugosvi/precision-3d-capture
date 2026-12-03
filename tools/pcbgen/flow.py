"""Save, fill, check and export boards (pcbnew for the board itself, kicad-cli for DRC and outputs)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pcbnew


def run(*cmd) -> subprocess.CompletedProcess:
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True)


_stage = 0


def load_fresh(pcb, path: Path, pro_text: str) -> pcbnew.BOARD:
    """Write an in-memory board to `path` and load it again together with its project file.

    A board built with the API has no project, and without one neither zone filling nor net classes work.
    pcbnew also remembers a project by file name once it has touched it, so the board is first saved under
    a scratch name: saving straight to `path` would make the later load use default project settings."""
    global _stage
    _stage += 1
    scratch = Path(tempfile.gettempdir()) / f"pcbgen-{os.getpid()}-{_stage}.kicad_pcb"
    pcbnew.SaveBoard(str(scratch), pcb.b)
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(scratch, path)
    for leftover in scratch.parent.glob(scratch.stem + ".*"):
        leftover.unlink()
    path.with_suffix(".kicad_pro").write_text(pro_text)
    pcbnew.KIID.SeedGenerator(2)
    board = pcbnew.LoadBoard(str(path))
    board.SynchronizeNetsAndNetClasses(True)
    return board


def fill_and_save(pcb, path: Path, pro_text: str) -> pcbnew.BOARD:
    board = load_fresh(pcb, path, pro_text)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(path), board)
    path.with_suffix(".kicad_pro").write_text(pro_text)  # SaveBoard rewrites it with every default spelled out
    return board


def drc(path: Path, report: Path) -> dict:
    report.parent.mkdir(parents=True, exist_ok=True)
    r = run("kicad-cli", "pcb", "drc", "--severity-all", "--schematic-parity", "--format", "json", "-o", report, path)
    if not report.exists():
        raise RuntimeError(r.stdout + r.stderr)
    return json.loads(report.read_text())


def print_drc(name: str, data: dict, limit: int = 25) -> bool:
    groups = [("violation", data.get("violations", [])),
              ("unconnected", data.get("unconnected_items", [])),
              ("parity", data.get("schematic_parity", []))]
    total = sum(len(items) for _, items in groups)
    print(f"{name}: DRC {len(groups[0][1])} violation(s), {len(groups[1][1])} unconnected, "
          f"{len(groups[2][1])} schematic parity issue(s)")
    shown = 0
    for kind, items in groups:
        for v in items:
            if shown >= limit:
                print(f"   ... {total - shown} more")
                return total == 0
            where = "; ".join(
                f"{i.get('description', '')} @({i.get('pos', {}).get('x', 0):.2f},{i.get('pos', {}).get('y', 0):.2f})"
                for i in v.get("items", []))
            print(f"   [{kind}/{v.get('severity', '')}] {v.get('type', '')}: {v.get('description', '')}  ({where})")
            shown += 1
    return total == 0
