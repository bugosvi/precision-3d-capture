"""Ring-light board: 12 LEDs around the lens, shaped for the OpenScan imaging unit (Mini and Midi).

Design frame used in this file: the board seen from the LED side, lens centre at (0, 0), x to the right,
y up towards the edge that faces the rotor arm. `B()` converts to board coordinates (y down).

Mechanical facts taken from the OpenScan-Design STEP files (imaging unit V2):
  * 4 x M3 screws on a 48 mm square; the camera mount behind the board is 54 x 54 mm, 1 mm thick
  * the frame in front of the board is open inside a 58 mm circle
  * the cover behind the board has two windows for a vertical cable connector,
    11 x 7 mm, centred 14 mm left and right of the lens and 25 mm above it
  * the arms of the camera mount leave that area free only above a line that rises towards the screws
"""

from __future__ import annotations

import math
from pathlib import Path

from pcbgen.board import Pcb, arc_pts
from pcbgen.project import netclass

NAME = "ring-light"
ROOT = Path(__file__).resolve().parent.parent

PROJECT = {
    "classes": [netclass("Default", 0.3, 0.5, 0.8, 0.4)],
    "patterns": [],
    "severities": {
        # the cable connectors hang 0.5 mm over the board edge on purpose (see CONNECTOR_Y)
        "silk_edge_clearance": "ignore",
    },
}

SIZE = 54.0            # board edge length
HOLE_PITCH = 48.0      # M3 screws of the imaging unit
LENS_HOLE = 14.0       # diameter, same as the opening of the camera mount
LED_RADIUS = 19.0
LED_COUNT = 12
LANES = [16.2, 14.9, 13.6, 12.3]   # back-side arcs that link the LEDs of one string, by string slot
TRACK = 0.8
STUB = 0.5
VIA = (0.8, 0.4)
OUTER_VIA_R = 22.3
CONNECTOR_X = 13.8
CONNECTOR_Y = 25.0

# position index k (counter-clockwise, 30 degrees apart) -> LED reference.
# Every string is a triangle (k, k + 4, k + 8); slots 0 and 2 are group A, slots 1 and 3 group B.
STRINGS = {0: ("D1", "D2", "D3"), 1: ("D7", "D8", "D9"), 2: ("D4", "D5", "D6"), 3: ("D10", "D11", "D12")}
LAST_NET = {0: "/LED_K1", 1: "/LED_K3", 2: "/LED_K2", 3: "/LED_K4"}


def B(p):
    return (p[0], -p[1])


def polar(r, deg):
    return (r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)))


def angle_of(k):
    """Positions 8..11 (the cathode ends of the four strings) sit next to the two connectors."""
    return 165.0 + 30.0 * k


def led_ref(k):
    return STRINGS[k % 4][k // 4]


def build() -> Pcb:
    pcb = Pcb(ROOT / "build" / f"{NAME}.net", layers=2, thickness=1.6,
              libraries={"scanner": ROOT / "hardware/lib/scanner.pretty"},
              models={"JST_PH_B3B-PH-SM4-TB_1x03-1MP_P2.00mm_Vertical":
                      "${KIPRJMOD}/../lib/scanner.3dshapes/JST_PH_B3B-PH-SM4-TB_envelope.step"})
    half = SIZE / 2
    hole = HOLE_PITCH / 2

    # ---- outline ----------------------------------------------------------
    pcb.rounded_rect(-half, -half, half, half, half - hole)
    pcb.circle((0, 0), LENS_HOLE / 2)
    for i, (sx, sy) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))):
        pcb.place(f"H{i + 1}", *B((sx * hole, sy * hole)))
        pcb.reference(f"H{i + 1}", "F.Fab", visible=False)

    # ---- LEDs -------------------------------------------------------------
    # anode towards the previous position, cathode towards the next one
    for k in range(LED_COUNT):
        th = angle_of(k)
        ref = led_ref(k)
        pcb.place(ref, *B(polar(LED_RADIUS, th)), rot=th - 90)
        pcb.reference(ref, "F.SilkS", at=B(polar(LED_RADIUS - 3.9, th)), size=0.8, rot=0)
        ax, ay = B(polar(LED_RADIUS, th))
        want = (ax + 1.11 * math.sin(math.radians(th)), ay + 1.11 * math.cos(math.radians(th)))
        got = pcb.pad(ref, 2)
        assert math.dist(want, got) < 0.01, (ref, want, got)

    def beside(k, tangential, radius):
        """Point on the circle `radius` whose offset from the LED axis is `tangential` mm (+ = next position)."""
        return polar(radius, angle_of(k) + math.degrees(math.asin(tangential / radius)))

    def in_pad(k, tangential, radial):
        th = math.radians(angle_of(k))
        cx, cy = polar(LED_RADIUS, angle_of(k))
        return (cx - tangential * math.sin(th) + radial * math.cos(th),
                cy + tangential * math.cos(th) + radial * math.sin(th))

    A_OFF, K_OFF = -1.45, 1.05   # tangential centres of the anode and cathode pads

    for k in range(LED_COUNT):
        slot, n = k % 4, k // 4
        ref = led_ref(k)
        anode_net = pcb.pad_net(ref, 2)
        cathode_net = pcb.pad_net(ref, 1)
        lane = LANES[slot]

        # anode: first LED of a string goes to the +12 V pour on the back, the others to their lane
        if n == 0:
            via = beside(k, A_OFF, OUTER_VIA_R)
            pcb.track(anode_net, "F.Cu", [B(in_pad(k, A_OFF, 1.0)), B(via)], STUB)
        else:
            via = beside(k, A_OFF, lane)
            pcb.track(anode_net, "F.Cu", [B(in_pad(k, A_OFF, -1.0)), B(via)], STUB)
        pcb.via(anode_net, B(via), *VIA)

        # cathode: on to the next LED of the string through the lane, or out to the connector
        if n < 2:
            via = beside(k, K_OFF, lane)
            pcb.track(cathode_net, "F.Cu", [B(in_pad(k, K_OFF, -1.0)), B(via)], STUB)
            pcb.via(cathode_net, B(via), *VIA)
            a0 = angle_of(k) + math.degrees(math.asin(K_OFF / lane))
            a1 = angle_of(k + 4) + math.degrees(math.asin(A_OFF / lane))
            pcb.arc_track(cathode_net, "B.Cu", (0, 0), lane, -a0, -a1, TRACK)
        else:
            via = beside(k, K_OFF, OUTER_VIA_R)
            pcb.track(cathode_net, "F.Cu", [B(in_pad(k, K_OFF, 1.0)), B(via)], STUB)
            pcb.via(cathode_net, B(via), *VIA)

        # copper island around every LED, tied to its cathode (the pad that carries the heat)
        a0, a1 = angle_of(k) - 15, angle_of(k) + 15
        gap = 0.25  # half the distance between neighbouring islands
        inner, outer = LENS_HOLE / 2 + 1.0, 45.0
        d_in, d_out = math.degrees(gap / inner), math.degrees(gap / outer)
        pts = arc_pts((0, 0), inner, a0 + d_in, a1 - d_in) + arc_pts((0, 0), outer, a1 - d_out, a0 + d_out)
        pcb.zone(cathode_net, "F.Cu", [B(p) for p in pts], connect="solid", min_width=0.3, name=f"island {ref}")

    # ---- connectors on the back ------------------------------------------
    for ref, cx in (("J1", CONNECTOR_X), ("J2", -CONNECTOR_X)):
        # body centred on (cx, CONNECTOR_Y), solder tails towards the lens, pin 1 on the right
        pcb.place(ref, *B((cx, CONNECTOR_Y - 1.75)), rot=180, side="B")
        pcb.reference(ref, "F.Fab", visible=False)
        assert math.dist(pcb.pad(ref, 1), B((cx + 2.0, CONNECTOR_Y - 2.25))) < 0.01, pcb.pad(ref, 1)
    tail_tip = CONNECTOR_Y - 5.0   # y of the inner end of the solder tails

    def to_connector(k, ref, pin, under=None):
        """Back-side track from the outer cathode via of LED k to a connector tail."""
        vx, vy = beside(k, K_OFF, OUTER_VIA_R)
        px = B(pcb.pad(ref, pin))[0]
        end = (px, tail_tip + 0.6)
        side = math.copysign(1.0, px - vx)
        if under is not None:      # duck under the tail of the neighbouring pin
            pts = [(vx, vy), (vx + side * (vy - under), under), (px, under), end]
        elif abs(px - vx) < 3:     # nearly below the pin: one 45 degree jog, then straight up
            pts = [(vx, vy), (px, vy + abs(px - vx)), end]
        else:                      # enter the tail from the side
            pts = [(vx, vy), (px, vy)]
        pcb.track(LAST_NET[k % 4], "B.Cu", [B(p) for p in pts], TRACK)

    to_connector(8, "J1", 2)
    to_connector(9, "J1", 3)
    to_connector(10, "J2", 2, under=tail_tip - 1.0)
    to_connector(11, "J2", 3)

    # ---- +12 V pour on the back ---------------------------------------------
    edge = half + 1
    pcb.zone("/+12V_LED", "B.Cu", [(-edge, -edge), (edge, -edge), (edge, edge), (-edge, edge)],
             connect="solid", min_width=0.3, name="+12V_LED")

    # ---- markings -----------------------------------------------------------
    pcb.text("RING LIGHT rev A", B((0, -22.2)), "B.SilkS", size=1.3, bold=True)
    pcb.text("12 x NF2W757G-F1, 4 strings of 3, 78 mA max per string", B((0, -24.6)), "B.SilkS", size=0.9)
    pcb.text("LED SIDE FACES THE OBJECT", B((0, -19.6)), "B.SilkS", size=0.9)
    for ref, cx, names in (("J1", CONNECTOR_X, ("+12V", "K1", "K3")), ("J2", -CONNECTOR_X, ("+12V", "K2", "K4"))):
        pcb.text(ref, B((cx - math.copysign(7.4, cx), CONNECTOR_Y)), "B.SilkS", size=1.0)
        for i, label in enumerate(names):
            pcb.text(label, B((cx + 2.0 - 2.0 * i, tail_tip - 1.6)), "B.SilkS", size=0.7, rot=90)

    pcb.check_all_placed()
    return pcb
