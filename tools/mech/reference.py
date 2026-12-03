"""Reference models of the parts the printed pieces are built around.

They are used for the fit checks and the pictures only; none of them is printed.

Raspberry Pi 4: envelope boxes from the official mechanical drawing
(https://datasheets.raspberrypi.com/rpi4/raspberry-pi-4-mechanical-drawing.pdf and the DXF next to
it). The drawing has its origin at the corner below header pin 1 with y towards the header, so
y_b = 56 - y_drawing.
"""

from __future__ import annotations

from pathlib import Path

from . import cad
from . import layout as L

ROOT = Path(__file__).resolve().parents[2]
HAT_STEP = ROOT / "fab/scanner-hat/scanner-hat.step"
RING_STEP = ROOT / "fab/ring-light/ring-light.step"

GREEN = (0.05, 0.35, 0.15)
METAL = (0.78, 0.78, 0.80)
BLACK = (0.12, 0.12, 0.13)
BRASS = (0.80, 0.65, 0.30)

# name: (x0, x1, y0, y1 in drawing coordinates, height above the PCB, colour)
PI_TOP_PARTS = {
    "usb-a": (70.50, 88.00, 20.43, 34.25, 16.0, METAL),
    "usb-b": (70.30, 88.00, 1.65, 15.57, 16.0, METAL),
    "ethernet": (66.65, 88.00, 37.99, 53.51, 13.5, METAL),
    "usb-c": (6.88, 15.53, -1.25, 6.15, 3.2, METAL),
    "hdmi0": (22.40, 29.60, -1.43, 6.52, 3.0, METAL),
    "hdmi1": (35.90, 43.10, -1.43, 6.52, 3.0, METAL),
    "audio": (50.50, 57.50, -2.50, 12.50, 6.0, BLACK),
    "csi": (45.05, 49.00, 0.30, 22.70, 5.5, (0.85, 0.83, 0.78)),
    "dsi": (1.50, 5.45, 16.80, 39.20, 5.5, (0.85, 0.83, 0.78)),
    "header": (7.10, 57.90, 50.00, 55.00, 8.5, BLACK),
    "soc": (21.75, 36.75, 25.00, 40.00, 2.4, METAL),
}
# SD-card socket and the card sticking out of it, on the underside
PI_BOTTOM_PARTS = {
    "sd-socket": (1.69, 13.13, 22.11, 34.10, 1.5, METAL),
    "sd-card": (-2.27, 13.0, 22.51, 33.51, 1.0, BLACK),
}


def _board_box(x0, x1, yd0, yd1, z0, z1):
    """Box given in drawing coordinates, placed in the enclosure frame."""
    xa, ya = L.board_to_box(x0, 56.0 - yd0)
    xb, yb = L.board_to_box(x1, 56.0 - yd1)
    return cad.box(xa, ya, z0, xb, yb, z1)


def pi4():
    """[(name, shape, colour)] in the enclosure frame."""
    x0, y0 = L.board_to_box(85.0, 0.0)
    x1, y1 = L.board_to_box(0.0, 56.0)
    pcb = cad.rbox(x0, y0, L.Z_PI_BOT, x1, y1, L.Z_PI_TOP, 3.0)
    for xb, yb in L.PI_HOLES_B:
        x, y = L.board_to_box(xb, yb)
        pcb = cad.cut(pcb, cad.cyl(x, y, L.Z_PI_BOT - 1, L.Z_PI_TOP + 1, 1.35))
    parts = [("pi-pcb", pcb, GREEN)]
    for name, (xa, xb, ya, yb, h, colour) in PI_TOP_PARTS.items():
        parts.append((f"pi-{name}", _board_box(xa, xb, ya, yb, L.Z_PI_TOP, L.Z_PI_TOP + h), colour))
    for name, (xa, xb, ya, yb, h, colour) in PI_BOTTOM_PARTS.items():
        top = L.Z_PI_BOT if name == "sd-socket" else L.Z_PI_BOT - 0.4
        parts.append((f"pi-{name}", _board_box(xa, xb, ya, yb, top - h, top), colour))
    return parts


def riser():
    """The 2x20 riser between the Pi header and the socket under the HAT (8.5 mm tall)."""
    z0 = L.Z_PI_TOP + 2.5
    z1 = L.Z_HAT_BOT - 8.5
    return [("riser", _board_box(7.1, 57.9, 50.0, 55.0, z0, z1), BLACK)]


def standoffs():
    parts = []
    for i, (xb, yb) in enumerate(L.PI_HOLES_B):
        x, y = L.board_to_box(xb, yb)
        parts.append((f"standoff{i + 1}", cad.cyl(x, y, L.Z_PI_TOP, L.Z_HAT_BOT, 2.5), BRASS))
    return parts


def _place_hat(shape):
    # STEP export of the board: x = x_b, y = -y_b, PCB from z = 0 to 1.6
    shape = cad.rotate(shape, (0, 0, 1), 180.0)
    return cad.move(shape, L.BOARD_XC, L.BOARD_Y0, L.Z_HAT_BOT)


def hat():
    """The assembled HAT from the KiCad export, as one shape in the enclosure frame."""
    return _place_hat(cad.load_step(HAT_STEP))


def hat_envelope():
    """Board and DC jack only: enough for the assembly file, which would otherwise be 26 MB."""
    x0, y0 = L.board_to_box(85.0, 0.0)
    x1, y1 = L.board_to_box(0.0, 56.0)
    pcb = cad.rbox(x0, y0, L.Z_HAT_BOT, x1, y1, L.Z_HAT_TOP, 3.0)
    jx0, jy0 = L.board_to_box(85.1, 5.2)
    jx1, jy1 = L.board_to_box(70.9, 14.5)
    jack = cad.box(jx0, jy0, L.Z_HAT_TOP, jx1, jy1, L.Z_HAT_TOP + 10.7)
    return [("scanner-hat-pcb", pcb, GREEN), ("scanner-hat-dc-jack", jack, BLACK)]


def fan():
    x, y = L.board_to_box(*L.FAN_B)
    h = L.FAN_SIZE / 2
    body = cad.rbox(x - h, y - h, L.Z_ROOF_IN - L.FAN_T, x + h, y + h, L.Z_ROOF_IN, 2.0)
    body = cad.cut(body, cad.cyl(x, y, L.Z_ROOF_IN - L.FAN_T - 1, L.Z_ROOF_IN + 1, 14.0))
    hub = cad.cyl(x, y, L.Z_ROOF_IN - L.FAN_T + 1, L.Z_ROOF_IN - 1, 8.0)
    return [("fan", cad.union(body, hub), BLACK)]


def ring_in_imaging_unit():
    """Ring light in the frame of the OpenScan imaging-unit STEP files.

    There the optical axis is z, the scene is at -z and the LED side of the board is the plane
    z = -1.6. The KiCad export has the LEDs at +z, so the board is turned over about its y axis.
    """
    return cad.rotate(cad.load_step(RING_STEP), (0, 1, 0), 180.0)
