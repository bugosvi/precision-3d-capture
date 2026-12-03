"""Electronics enclosure for the Pi 4 + riser + Scanner HAT stack on an OpenScan Mini / Midi base.

Two printed parts replace OpenScan's "base cover" and "electronics cover":

    base_cover(variant)   plate that closes the open side of the base and carries the Pi
    electronics_cover()   five-sided cover over the stack, the same part for Mini and Midi

Both are modelled in the enclosure frame described in layout.py and are exported in their
printing position (see build.py).
"""

from __future__ import annotations

import math

from . import cad
from . import layout as L
from .reference import PI_TOP_PARTS

M3_CLEAR = 3.4
INSERT_HOLE = 4.6           # M3x4x5 heat-set insert, the same hole OpenScan uses
PI_PILOT = 2.2              # M2.5 thread cut straight into the plastic, as OpenScan does
PORT_PLAY = 0.5
SCREW_HEAD_CHANNEL = 6.6    # M3 cap head is 5.5 mm
DC_JACK_B = (5.2, 14.5)     # the jack's face along y_b, from the HAT model
DC_JACK_H = 10.7            # its height above the HAT


def _left_wall_ports():
    """Y ranges of the Ethernet socket and of the two USB sockets together."""
    def span(name):
        _, _, yd0, yd1, h, _ = PI_TOP_PARTS[name]
        return L.BOARD_Y0 + 56.0 - yd1, L.BOARD_Y0 + 56.0 - yd0, h

    e0, e1, eh = span("ethernet")
    a0, a1, uh = span("usb-a")
    b0, b1, _ = span("usb-b")
    return [(e0 - PORT_PLAY, e1 + PORT_PLAY, L.Z_PI_TOP + eh + PORT_PLAY),
            (min(a0, b0) - PORT_PLAY, max(a1, b1) + PORT_PLAY, L.Z_PI_TOP + uh + PORT_PLAY)]


def _plate(variant):
    spec = L.OPENSCAN[variant]
    plate = cad.profile(spec["outline"][0], *spec["outline"][1:], z0=0.0, z1=L.PLATE_T)
    return plate, spec


def base_cover(variant: str):
    plate, spec = _plate(variant)
    body = plate

    # low wall that the cover sits on
    wall = cad.cut(
        cad.rbox(L.BOX_X0, L.BOX_Y0, L.PLATE_T, L.BOX_X1, L.BOX_Y1, L.TRAY_WALL_Z, 3.0),
        cad.rbox(L.BOX_X0 + L.WALL, L.BOX_Y0 + L.WALL, L.PLATE_T - 1, L.BOX_X1 - L.WALL, L.BOX_Y1 - L.WALL,
                 L.TRAY_WALL_Z + 1, 1.0))
    body = cad.union(body, wall)

    # the wall continues up to the underside of the Ethernet and USB sockets
    ports = _left_wall_ports()
    body = cad.union(body, cad.box(L.BOX_X0, ports[0][0] + 0.3, L.TRAY_WALL_Z, L.BOX_X0 + L.WALL, ports[-1][1] - 0.3,
                                   L.Z_PI_TOP - 0.3))

    # Pi bosses, tied together by low ribs that also stiffen the plate
    centres = [L.board_to_box(xb, yb) for xb, yb in L.PI_HOLES_B]
    xs = sorted({c[0] for c in centres})
    ys = sorted({c[1] for c in centres})
    rib_top = L.PLATE_T + 1.5       # stays 1.5 mm below the solder tails of the 40-pin header
    for x in xs:
        body = cad.union(body, cad.box(x - 1.0, ys[0], L.PLATE_T, x + 1.0, ys[1], rib_top))
    for y in ys:
        body = cad.union(body, cad.box(xs[0], y - 1.0, L.PLATE_T, xs[1], y + 1.0, rib_top))
    for x, y in centres:
        body = cad.union(body, cad.cyl(x, y, L.PLATE_T, L.Z_PI_BOT, 3.1))

    # bosses for the cover screws
    for x, y in L.EARS:
        boss = cad.cyl(x, y, 0.0, L.TRAY_WALL_Z, L.EAR_R)
        inside = cad.volume(cad.common(cad.cyl(x, y, 0.0, L.PLATE_T, L.EAR_R), plate))
        if inside < 0.999 * math.pi * L.EAR_R ** 2 * L.PLATE_T:
            raise SystemExit(f"{variant}: cover-screw boss at ({x}, {y}) hangs over the edge of the plate")
        body = cad.union(body, boss, _ear_web(x, y, L.PLATE_T, L.TRAY_WALL_Z))

    body = cad.clean(body)

    # --- holes ---
    for x, y in spec["screws"]:
        body = cad.cut(body, cad.cyl(x, y, -1, L.PLATE_T + 1, M3_CLEAR / 2))
    for x, y in centres:
        body = cad.cut(body, cad.cyl(x, y, 1.0, L.Z_PI_BOT + 1, PI_PILOT / 2))
    for x, y in L.EARS:
        body = cad.cut(body, cad.cyl(x, y, 0.5, L.TRAY_WALL_Z + 1, INSERT_HOLE / 2))
    x0, y0, x1, y1 = L.SLOT
    body = cad.cut(body, cad.slot(x0, y0, x1, y1, -1, L.PLATE_T + 1))
    return body


def _ear_web(x, y, z0, z1):
    """Fills the gap between a round ear and the wall it grows out of."""
    if x > L.BOX_X1:
        return cad.box(L.BOX_X1 - 0.5, y - L.EAR_R, z0, x, y + L.EAR_R, z1)
    if y > L.BOX_Y1:
        return cad.box(x - L.EAR_R, L.BOX_Y1 - 0.5, z0, x + L.EAR_R, y, z1)
    raise ValueError("ear is not on the right or the top wall")


def _ear_gusset(x, y, z0):
    """45 degree wedge above an ear, so that it prints without support with the roof on the bed.

    A channel through the wedge leaves room for the screw head and the driver.
    """
    if x > L.BOX_X1:
        reach = x + L.EAR_R - L.BOX_X1
        wedge = cad.polygon([(L.BOX_X1 - 0.5, z0), (x + L.EAR_R, z0), (L.BOX_X1 - 0.5, z0 + reach + 0.5)],
                            -(y + L.EAR_R), -(y - L.EAR_R))
        wedge = cad.rotate(wedge, (1, 0, 0), 90.0)              # (a, b, c) -> (a, -c, b)
    else:
        reach = y + L.EAR_R - L.BOX_Y1
        wedge = cad.polygon([(L.BOX_Y1 - 0.5, z0), (y + L.EAR_R, z0), (L.BOX_Y1 - 0.5, z0 + reach + 0.5)],
                            x - L.EAR_R, x + L.EAR_R)
        wedge = cad.rotate(wedge, (1, 1, 1), 120.0)             # (a, b, c) -> (c, a, b)
    return cad.cut(wedge, cad.cyl(x, y, z0, z0 + 20.0, SCREW_HEAD_CHANNEL / 2))


def electronics_cover():
    z0 = L.TRAY_WALL_Z
    shell = cad.cut(
        cad.rbox(L.BOX_X0, L.BOX_Y0, z0, L.BOX_X1, L.BOX_Y1, L.Z_ROOF_OUT, 3.0),
        cad.rbox(L.BOX_X0 + L.WALL, L.BOX_Y0 + L.WALL, z0 - 1, L.BOX_X1 - L.WALL, L.BOX_Y1 - L.WALL,
                 L.Z_ROOF_IN, 1.0))
    body = shell
    for x, y in L.EARS:
        body = cad.union(body, cad.cyl(x, y, z0, z0 + L.EAR_T, L.EAR_R), _ear_web(x, y, z0, z0 + L.EAR_T),
                         _ear_gusset(x, y, z0 + L.EAR_T))
    body = cad.clean(body)
    for x, y in L.EARS:
        body = cad.cut(body, cad.cyl(x, y, z0 - 1, z0 + L.EAR_T + 1, M3_CLEAR / 2))

    left = (L.BOX_X0 - 1, L.BOX_X0 + L.WALL + 1)

    # Ethernet and USB: one notch open towards the plate, so the cover drops over the sockets
    ports = _left_wall_ports()
    for y0, y1, top in ports:
        body = cad.cut(body, cad.box(left[0], y0, z0 - 1, left[1], y1, top))
    body = cad.cut(body, cad.box(left[0], ports[0][1] - 0.1, z0 - 1, left[1], ports[1][0] + 0.1,
                                 min(p[2] for p in ports)))

    # DC jack: wide enough for the plug body, tall enough for a millimetre of error in the stack height
    j0, j1 = (L.BOARD_Y0 + v for v in DC_JACK_B)
    body = cad.cut(body, cad.box(left[0], j0 - 1.5, L.Z_HAT_TOP - 1.0, left[1], j1 + 1.5,
                                 L.Z_HAT_TOP + DC_JACK_H + 2.3))

    # USB-C, both micro-HDMI and the audio barrel: one slot along the upper wall
    usb_c = L.BOARD_XC - 11.2
    audio = L.BOARD_XC - 54.0
    body = cad.cut(body, cad.box(audio - 4.0, L.BOX_Y1 - L.WALL - 1, z0 - 1, usb_c + 6.5, L.BOX_Y1 + 1,
                                 L.Z_PI_TOP + 6.5))

    # air out: slots in the wall of the cable chamber and in the roof over the 5 V converter
    for i in range(7):
        y = 10.0 + 7.0 * i
        body = cad.cut(body, cad.box(L.BOX_X1 - L.WALL - 1, y - 1.5, 20.0, L.BOX_X1 + 1, y + 1.5, L.Z_ROOF_IN - 4.0))
    for i in range(6):
        x = -71.0 + 5.0 * i
        body = cad.cut(body, cad.slot(x - 1.25, 22.0, x + 1.25, 56.0, L.Z_ROOF_IN - 1, L.Z_ROOF_OUT + 1))

    # air in: fan grille and the four fan screws
    fx, fy = L.board_to_box(*L.FAN_B)
    ring = cad.cut(cad.cyl(fx, fy, L.Z_ROOF_IN - 1, L.Z_ROOF_OUT + 1, 13.5),
                   cad.cyl(fx, fy, L.Z_ROOF_IN - 2, L.Z_ROOF_OUT + 2, 5.0))
    for angle in (45.0, 135.0):
        spoke = cad.box(fx - 15, fy - 1.25, L.Z_ROOF_IN - 2, fx + 15, fy + 1.25, L.Z_ROOF_OUT + 2)
        ring = cad.cut(ring, cad.rotate(spoke, (0, 0, 1), angle, (fx, fy, 0)))
    body = cad.cut(body, ring)
    h = L.FAN_HOLE_PITCH / 2
    for dx, dy in ((-h, -h), (-h, h), (h, -h), (h, h)):
        body = cad.cut(body, cad.cyl(fx + dx, fy + dy, L.Z_ROOF_IN - 1, L.Z_ROOF_OUT + 1, M3_CLEAR / 2))
    return body
