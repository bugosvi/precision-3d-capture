"""Parts of the OpenScan design, loaded for the fit checks and pictures and placed in our frames.

Nothing here is needed to generate our own parts. The STEP files are read from a checkout of
https://github.com/OpenScan-org/OpenScan-Design (tools/fetch_openscan.py puts one at the pinned
commit into build/openscan-design; OPENSCAN_DESIGN may point to another one).
"""

from __future__ import annotations

import os
from pathlib import Path

from . import cad
from . import layout as L

ROOT = Path(__file__).resolve().parents[2]
REPO = "https://github.com/OpenScan-org/OpenScan-Design.git"
COMMIT = "97ad6fa477382877efcc01d277b37c3bbeb0dcef"


def checkout() -> Path:
    return Path(os.environ.get("OPENSCAN_DESIGN", ROOT / "build/openscan-design"))


def available() -> bool:
    return (checkout() / "files/Mini/V2.4/STEP/1-base.step").exists()


def _to_enclosure(shape, variant):
    """OpenScan assembly frame (x along, y depth, z up, rotor axis at the origin) -> enclosure frame."""
    shape = cad.rotate(shape, (1, 0, 0), -90.0)          # (x, y, z) -> (x, z, -y)
    return cad.move(shape, 0.0, -L.OPENSCAN[variant]["base_bottom_z"], L.SEAT_Y_OPENSCAN)


def base(variant: str):
    shape = cad.load_step(checkout() / f"files/{variant.capitalize()}/V2.4/STEP/1-base.step")
    # the file has the base lying on its closed side, as printed
    return _to_enclosure(cad.rotate(shape, (1, 0, 0), -90.0), variant)


def original_base_cover(variant: str):
    shape = cad.load_step(checkout() / f"files/{variant.capitalize()}/V2.4/STEP/5-base-cover--black-shield.step")
    # the file has the cover 5 mm inside the base; screwed on, it rests on the tabs
    return _to_enclosure(cad.move(shape, 0.0, -5.0, 0.0), variant)


def imaging_unit(name: str):
    return cad.load_step(checkout() / f"files/Imaging-Unit/STEP/{name}.step")
