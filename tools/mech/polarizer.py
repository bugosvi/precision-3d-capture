"""Light polarizer mask for the ring light: replaces part 5 of the OpenScan imaging unit.

OpenScan's part is a clear plate with one polarizer sheet over all LEDs. Our ring light has two LED
groups, and only group A may be polarized. The mask is an opaque plate with one cell per LED; walls
between the cells stop light from one group leaving through the openings of the other. A single
polarizer sheet is glued to the front and cut away over the six group B cells, which are square so
that their edges guide the knife.

Frame: that of the OpenScan imaging-unit STEP files. The optical axis is z, the scene is at -z, +y
points to the eye that holds the unit on the rotor. The LED side of the ring-light board is the plane
z = -1.6; the front of the imaging-unit frame, which this part plugs into, is at z = -6.85.
"""

from __future__ import annotations

import math

from . import cad

PLATE_FRONT = -7.85
PLATE_BACK = -6.85
BOSS_BACK = -5.85
PCB_FACE = -1.6
BAFFLE_GAP = 0.5            # between the cell walls and the board

HALF_X = 28.0
HALF_Y = 30.0
SIDE_ARC_R = 143.56
CORNER = (23.5, 4.5)        # centre offset and radius of the corner rounding
BOSS = (24.0, 5.8)          # offset of the four plugs and their diameter
OCTAGON_FLAT = 11.7         # half width of the octagonal hole; OpenScan's camera polarizer is 11.6
CAMERA_POLARIZER = 11.6     # behind its octagonal nose that part is a 23.2 mm square block
CAMERA_CLEARANCE = 0.3

LED_RADIUS = 19.0           # must agree with tools/pcb_ring.py
ROUND_CELL = 8.5
SQUARE_CELL = 8.0
BAFFLE_R = 24.3

# Angles in this frame. The board is seen here from behind the LEDs, so its own angles are mirrored.
GROUP_A = [15.0 + 60.0 * i for i in range(6)]
GROUP_B = [45.0 + 60.0 * i for i in range(6)]


def _outline(z0, z1):
    body = cad.common(cad.box(-HALF_X, -HALF_Y - 1, z0, HALF_X, HALF_Y + 1, z1),
                      cad.cyl(0, -(SIDE_ARC_R - HALF_Y), z0, z1, SIDE_ARC_R))
    body = cad.common(body, cad.cyl(0, SIDE_ARC_R - HALF_Y, z0, z1, SIDE_ARC_R))
    c, r = CORNER
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, x1 = sorted((sx * c, sx * (HALF_X + 1)))
            y0, y1 = sorted((sy * c, sy * (HALF_Y + 1)))
            corner = cad.box(x0, y0, z0 - 1, x1, y1, z1 + 1)
            body = cad.union(cad.cut(body, corner), cad.cyl(sx * c, sy * c, z0, z1, r))
    return cad.clean(body)


def _octagon(z0, z1):
    f = OCTAGON_FLAT
    h = f * math.tan(math.radians(22.5))
    pts = [(h, f), (-h, f), (-f, h), (-f, -h), (-h, -f), (h, -f), (f, -h), (f, h)]
    return cad.polygon(pts, z0, z1)


def _cells(z0, z1):
    cells = []
    for a in GROUP_A:
        x, y = LED_RADIUS * math.cos(math.radians(a)), LED_RADIUS * math.sin(math.radians(a))
        cells.append(cad.cyl(x, y, z0, z1, ROUND_CELL / 2))
    h = SQUARE_CELL / 2
    for a in GROUP_B:
        square = cad.rbox(LED_RADIUS - h, -h, z0, LED_RADIUS + h, h, z1, 0.6)
        cells.append(cad.rotate(square, (0, 0, 1), a))
    return cells


def mask():
    baffle_end = PCB_FACE - BAFFLE_GAP
    body = _outline(PLATE_FRONT, PLATE_BACK)
    b, d = BOSS
    for sx in (-1, 1):
        for sy in (-1, 1):
            body = cad.union(body, cad.cyl(sx * b, sy * b, PLATE_BACK, BOSS_BACK, d / 2))
    # Cell walls. The middle stays free for the camera polarizer, whose square block reaches into the
    # four cells on the diagonals; there the block itself closes the cell, up to the clearance.
    c = CAMERA_POLARIZER + CAMERA_CLEARANCE
    ring = cad.cut(cad.cyl(0, 0, PLATE_BACK, baffle_end, BAFFLE_R),
                   cad.box(-c, -c, PLATE_BACK - 1, c, c, baffle_end + 1))
    body = cad.clean(cad.union(body, ring))
    body = cad.cut(body, _octagon(PLATE_FRONT - 1, PLATE_BACK + 1), *_cells(PLATE_FRONT - 1, baffle_end + 1))
    return body


def foil_template():
    """Outline of the polarizer sheet: the plate with the octagon and the six square cells removed."""
    sheet = _outline(0.0, 0.2)
    h = SQUARE_CELL / 2
    squares = [cad.rotate(cad.box(LED_RADIUS - h, -h, -1, LED_RADIUS + h, h, 1), (0, 0, 1), a) for a in GROUP_B]
    return cad.cut(sheet, _octagon(-1, 1), *squares)
