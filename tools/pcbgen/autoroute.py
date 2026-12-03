"""Route the nets that are not drawn by hand with Freerouting and keep the result in a JSON file.

The board files are generated, so the autorouter result has to live outside them: `route()` exports the
board (parts, hand-drawn locked tracks, plane zones) as Specctra DSN, runs Freerouting, reads the session
back and stores every new track and via together with a signature of the board they were made for.
`apply()` puts them on a freshly generated board and refuses to do so when the board has changed since.

Needs Java 25 or newer and the Freerouting jar (https://github.com/freerouting/freerouting):
    FREEROUTING_JAR   path of freerouting-<version>.jar   (default ~/.cache/freerouting/freerouting-2.6.0.jar)
    FREEROUTING_JAVA  java executable                     (default: Java 25 of Debian/Ubuntu if present, else java)
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pcbnew

from . import flow
from .board import LAYERS, Pcb

LAYER_NAMES = {v: k for k, v in LAYERS.items()}
DEFAULT_JAR = Path.home() / ".cache/freerouting/freerouting-2.6.0.jar"
DEFAULT_JAVA = Path("/usr/lib/jvm/java-25-openjdk-amd64/bin/java")


class StaleRoute(Exception):
    pass


def _tools():
    jar = Path(os.environ.get("FREEROUTING_JAR", DEFAULT_JAR))
    java = os.environ.get("FREEROUTING_JAVA", str(DEFAULT_JAVA) if DEFAULT_JAVA.exists() else "java")
    if not jar.exists():
        raise FileNotFoundError(f"Freerouting jar not found: {jar} (set FREEROUTING_JAR)")
    return java, jar


def route(pcb: Pcb, pro_text: str, workdir: Path, signature: str, via_drills: dict[float, float],
          passes: int = 40, plane_layers=("In1.Cu", "In2.Cu"), extra_args=()) -> dict:
    """Autoroute `pcb` (not modified) and return {"signature", "tracks", "vias"}; coordinates in board mm.

    `signature` identifies the board the result may be applied to, `via_drills` maps via diameter to drill
    (the session file only names the via type)."""
    java, jar = _tools()
    workdir.mkdir(parents=True, exist_ok=True)
    stem = workdir / "route"
    for suffix in (".kicad_pcb", ".kicad_pro", ".kicad_prl", ".dsn", ".ses", ".log"):
        stem.with_suffix(suffix).unlink(missing_ok=True)
    board = flow.load_fresh(pcb, stem.with_suffix(".kicad_pcb"), pro_text)
    for name in plane_layers:       # Freerouting does not put tracks on layers of type "power"
        board.SetLayerType(LAYERS[name], pcbnew.LT_POWER)
    if not pcbnew.ExportSpecctraDSN(board, str(stem.with_suffix(".dsn"))):
        raise RuntimeError("Specctra DSN export failed")
    r = subprocess.run([java, "-jar", str(jar), "-de", stem.with_suffix(".dsn"), "-do", stem.with_suffix(".ses"),
                        "--gui.enabled=false", "--usage_and_diagnostic_data.disable_analytics=true",
                        "-mp", str(passes), *extra_args], capture_output=True, text=True)
    stem.with_suffix(".log").write_text(r.stdout + r.stderr)
    if r.returncode or not stem.with_suffix(".ses").exists():
        raise RuntimeError(f"Freerouting failed, see {stem.with_suffix('.log')}")
    if not pcbnew.ImportSpecctraSES(board, str(stem.with_suffix(".ses"))):
        raise RuntimeError("Specctra session import failed")

    ox, oy = pcb.origin

    def xy(v):
        return [round(pcbnew.ToMM(v.x) - ox, 4), round(pcbnew.ToMM(v.y) - oy, 4)]

    tracks, vias = [], []
    for t in board.GetTracks():
        if t.IsLocked():            # the hand-drawn ones, exported as fixed wires
            continue
        if isinstance(t, pcbnew.PCB_VIA):
            size = round(pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)), 4)
            vias.append([t.GetNetname(), *xy(t.GetPosition()), size, via_drills[size]])
        else:
            tracks.append([t.GetNetname(), LAYER_NAMES[t.GetLayer()], *xy(t.GetStart()), *xy(t.GetEnd()),
                           round(pcbnew.ToMM(t.GetWidth()), 4)])
    return {"signature": signature, "tracks": sorted(tracks), "vias": sorted(vias)}


def save(result: dict, path: Path):
    lines = ["{", f' "signature": {json.dumps(result["signature"])},', ' "tracks": [']
    lines += [f"  {json.dumps(t)}{',' if i + 1 < len(result['tracks']) else ''}" for i, t in enumerate(result["tracks"])]
    lines += [" ],", ' "vias": [']
    lines += [f"  {json.dumps(v)}{',' if i + 1 < len(result['vias']) else ''}" for i, v in enumerate(result["vias"])]
    lines += [" ]", "}"]
    path.write_text("\n".join(lines) + "\n")


def apply(pcb: Pcb, path: Path):
    """Add the stored tracks and vias to `pcb`; call it before anything is added that the router did not see."""
    data = json.loads(path.read_text())
    if data["signature"] != pcb.signature():
        raise StaleRoute(f"{path.name} was made for a different placement; route the board again")
    for net, layer, x0, y0, x1, y1, width in data["tracks"]:
        pcb.track(net, layer, [(x0, y0), (x1, y1)], width)
    for net, x, y, size, drill in data["vias"]:
        pcb.via(net, (x, y), size, drill)
