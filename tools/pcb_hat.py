"""Scanner HAT board: Raspberry Pi 4 HAT outline, 4 layers, parts on the top side only.

Board frame: origin at the corner next to header pin 1 (the SD-card end of the Pi), x to the right along
the 40-pin header, y down. The USB and Ethernet sockets of the Pi are below the right-hand end (x > 65).

Stack: F.Cu parts and signals / In1.Cu ground plane / In2.Cu supply planes / B.Cu signals and ground.
"""

from __future__ import annotations

import math
from pathlib import Path

from pcbgen import autoroute
from pcbgen.board import Pcb
from pcbgen.project import kicad_pro, netclass

NAME = "scanner-hat"
ROOT = Path(__file__).resolve().parent.parent
ROUTE_FILE = ROOT / "hardware" / NAME / "autoroute.json"

W, H = 85.0, 56.0
CORNER = 3.0
HOLES = ((3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5))
HEADER_PIN1 = (8.37, 4.77)             # odd pins on y = 4.77, even pins on y = 2.23
CAMERA_SLOT = (44.0, 36.0, 46.0, 53.0)  # ribbon of the Pi camera connector, as in the HAT mechanical spec

PROJECT = {
    "classes": [
        netclass("Default", 0.2, 0.2, 0.6, 0.3),
        netclass("Supply", 0.2, 0.3, 0.6, 0.3, priority=1),
        netclass("Light", 0.2, 0.3, 0.6, 0.3, priority=2),
        netclass("Motor", 0.2, 0.45, 0.8, 0.4, priority=3),
        netclass("Power", 0.2, 0.6, 0.8, 0.4, priority=4),
    ],
    "patterns": [
        ("+3V3", "Supply"),
        ("/Stepper drivers/5VOUT_*", "Supply"),
        ("/Ring light/*", "Light"),
        ("Net-(Q?-E)", "Light"),
        ("/Stepper drivers/?_??", "Motor"),
        ("Net-(U?-BR?)", "Motor"),
        ("+12V", "Power"),
        ("+5V", "Power"),
        ("5V_BUCK", "Power"),
        ("/Power/*", "Power"),
    ],
    # 0.2 mm holes: thermal vias in the pads of the two driver ICs (library footprint).
    # 0.1 mm necks: where the ground pour just touches a via that is on the ground plane anyway.
    "rules": {"min_through_hole_diameter": 0.2, "min_connection": 0.1},
    # the supply jack is flush with the board edge, and so is its outline on the silkscreen
    "severities": {"silk_edge_clearance": "ignore"},
}


KICAD = "${KICAD9_3DMODEL_DIR}"
OWN = "${KIPRJMOD}/../lib/scanner.3dshapes"
# 3D models for footprints whose own model is not in the KiCad library: the same package under another
# name where there is one, otherwise a plain envelope from tools/make_models.py
MODELS = {
    "VQFN-28-1EP_5x5mm_P0.5mm_EP3.7x3.7mm_ThermalVias":
        f"{KICAD}/Package_DFN_QFN.3dshapes/QFN-28-1EP_5x5mm_P0.5mm_EP3.35x3.35mm.step",
    "TI_SO-PowerPAD-8_ThermalVias": f"{KICAD}/Package_SO.3dshapes/TI_SO-PowerPAD-8.step",
    "SOIC-4_4.55x2.6mm_P1.27mm": f"{KICAD}/Package_SO.3dshapes/SOP-4_4.4x2.6mm_P1.27mm.step",
    "Fuse_1812_4532Metric": f"{KICAD}/Resistor_SMD.3dshapes/R_1812_4532Metric.step",
    "Fuse_Littelfuse-NANO2-451_453": f"{OWN}/Fuse_Littelfuse-NANO2-451_453_envelope.step",
    "L_Bourns_SRP1038C_10.0x10.0mm": f"{OWN}/L_Bourns_SRP1038C_envelope.step",
    "Potentiometer_Bourns_TC33X_Vertical": f"{OWN}/Potentiometer_Bourns_TC33X_envelope.step",
}


def header_pin(n):
    """Position of pin n of the 40-pin header."""
    col = (n - 1) // 2
    return (HEADER_PIN1[0] + 2.54 * col, HEADER_PIN1[1] - (2.54 if n % 2 == 0 else 0.0))


def place_parts(pcb: Pcb):
    def P(ref, x, y, rot=0.0):
        pcb.place(ref, x, y, rot)

    def expect(ref, pad, at, tol=0.02):
        got = pcb.pad(ref, pad)
        assert math.dist(got, at) < tol, (ref, pad, got, at)

    # ---- mechanics --------------------------------------------------------
    for i, (x, y) in enumerate(HOLES):
        P(f"H{i + 1}", x, y)
    pcb.place("J3", *HEADER_PIN1, rot=-90, side="B")
    for n in (1, 2, 39, 40):
        expect("J3", n, header_pin(n))

    # ---- cable connectors on the left and bottom edges ---------------------
    P("J6", 4.3, 10.5, 270)     # camera trigger
    P("J4", 4.3, 19.3, 270)     # end stop, rotor
    P("J5", 4.3, 30.6, 270)     # end stop, turntable
    P("J9", 37.0, 52.2)         # ring light, cable 1
    P("J10", 49.2, 52.2)        # ring light, cable 2

    # ---- stepper drivers ----------------------------------------------------
    driver(pcb, 14.25, "U3", "J7", caps=("C12", "C13", "C14", "C15", "C16", "C17", "C18", "C19"),
           rtop="R19", pot="RV1", sense=("R20", "R21"), jumpers=("JP1", "JP2"))
    driver(pcb, 27.75, "U4", "J8", caps=("C20", "C21", "C22", "C23", "C24", "C25", "C26", "C27"),
           rtop="R22", pot="RV2", sense=("R23", "R24"), jumpers=("JP3", "JP4"))

    # ---- Pi side passives, opto coupler ------------------------------------
    P("U2", 12.0, 9.2, 180)
    P("R18", 18.4, 9.8, 180)
    P("R15", 17.3, 12.4)
    P("R7", 8.6, 14.2, 90)
    P("R8", 10.3, 14.2, 90)
    P("C10", 12.0, 14.2, 90)
    P("R9", 8.9, 17.9)
    P("R16", 27.4, 8.6)
    P("R10", 32.4, 8.6, 90)
    P("C11", 34.1, 8.6, 90)
    # one row of small parts below the right half of the header:
    # PWM filters of the two light groups, trigger pull-down, DIAG series resistors
    for i, ref in enumerate(("C29", "R27", "R26", "C28", "R25", "R17", "R28", "C30", "R29", "R30", "C31",
                             "R11", "R12")):
        P(ref, 36.2 + 1.7 * i, 8.6, 90)

    # ---- ring-light current sinks -------------------------------------------
    lights(pcb)

    # ---- 12 V input, 5 V buck converter -------------------------------------
    power(pcb)


CONN_DY = 20.9                # motor connector pin row below the centre of the driver IC
DRIVER_Y = 51.7 - CONN_DY
POWER_VIA = (0.8, 0.4)


def driver(pcb: Pcb, ox, u, conn, caps, rtop, pot, sense, jumpers):
    """One TMC2209 with its motor connector below it; local frame = centre of the IC."""
    oy = DRIVER_Y
    c_vs1, c_vs2, c_bulk, c_vcp, c_cp, c_5v, c_vio, c_vref = caps

    def P(ref, x, y, rot=0.0):
        pcb.place(ref, ox + x, oy + y, rot)

    def at(x, y):
        return (ox + x, oy + y)

    # outputs towards the connector, logic towards the header
    P(u, 0, 0, 180)
    for pad, pos in ((21, (-2.45, 1.5)), (24, (-0.5, 2.45)), (26, (0.5, 2.45)), (1, (2.45, 1.5)), (22, (-1.5, 2.45))):
        assert math.dist(pcb.pad(u, pad), at(*pos)) < 0.02, (u, pad, pcb.pad(u, pad))
    P(conn, -3.75, CONN_DY)
    P(c_bulk, 0, 14.4)
    P(c_vs1, -2.3, 4.65, 270)
    P(c_vs2, 2.3, 4.65, 270)
    P(sense[0], -2.1, 8.5, 270)
    P(sense[1], 2.1, 8.5, 270)
    P(c_cp, 4.6, -0.7, 90)
    P(c_vcp, 4.6, -3.8, 270)
    P(c_5v, 2.6, -5.0, 90)
    P(c_vio, -4.3, -2.7, 90)
    P(c_vref, -5.9, -3.3, 90)
    P(pot, -4.2, -7.0, 180)
    P(rtop, 6.0, -6.9, 90)
    P(jumpers[1], 1.3, -9.2, 270)
    P(jumpers[0], 3.9, -9.2, 270)
    r_pd = {"U3": "R13", "U4": "R14"}[u]
    P(r_pd, -1.1, -4.3, 180)

    # ---- motor current paths, drawn by hand --------------------------------
    # The outputs leave the IC in the order of the connector pins (A2 A1 | B1 B2): the two inner ones run
    # straight down between the pads of the bulk capacitor, the outer ones pass around the sense resistors.
    def T(net, pts, width):
        pcb.track(net, "F.Cu", [at(*q) for q in pts], width, locked=True)

    def V(net, x, y):
        pcb.via(net, at(x, y), *POWER_VIA, locked=True)

    for s, c_vs, r_s, vs_pin, br_pin, inner_pin, outer_pin, conn_inner, conn_outer in (
            (-1, c_vs1, sense[0], 22, 23, 24, 21, 2, 1), (1, c_vs2, sense[1], 28, 27, 26, 1, 3, 4)):
        vs, br = pcb.pad_net(u, vs_pin), pcb.pad_net(u, br_pin)
        inner, outer = pcb.pad_net(u, inner_pin), pcb.pad_net(u, outer_pin)
        assert pcb.pad_net(c_vs, 1) == vs and pcb.pad_net(r_s, 1) == br, (c_vs, r_s)
        assert pcb.pad_net(conn, conn_inner) == inner and pcb.pad_net(conn, conn_outer) == outer, conn
        assert math.dist(pcb.pad(conn, conn_outer), at(s * 3.75, CONN_DY)) < 0.02
        # supply pin -> its 100 nF capacitor -> 12 V plane; capacitor ground -> ground plane
        T(vs, [(s * 1.5, 2.45), (s * 1.5, 2.8), (s * 2.1, 3.4), (s * 2.3, 3.875)], 0.25)
        T(vs, [(s * 2.3, 3.875), (s * 3.45, 3.875)], 0.5)
        V(vs, s * 3.45, 3.875)
        T("GND", [(s * 2.3, 5.425), (s * 3.45, 5.425)], 0.5)
        V("GND", s * 3.45, 5.425)
        # bridge foot -> sense resistor -> ground plane
        T(br, [(s * 1.0, 2.45), (s * 1.0, 3.3), (s * 1.3, 3.6), (s * 1.3, 6.7), (s * 1.7, 7.04)], 0.25)
        T("GND", [(s * 2.1, 9.96), (s * 2.1, 11.25), (s * 3.25, 11.25)], 0.6)
        V("GND", s * 2.1, 11.25)
        V("GND", s * 3.25, 11.25)
        # inner output
        T(inner, [(s * 0.5, 2.45), (s * 0.5, 3.7)], 0.25)
        T(inner, [(s * 0.5, 3.7), (s * 0.5, 18.6), (s * 1.25, 19.35), (s * 1.25, CONN_DY)], 0.45)
        # outer output
        T(outer, [(s * 2.45, 1.5), (s * 3.2, 1.5), (s * 3.7, 2.0)], 0.25)
        T(outer, [(s * 3.7, 2.0), (s * 4.4, 2.7), (s * 4.4, 10.4), (s * 5.1, 11.1), (s * 5.1, 18.2),
                  (s * 3.75, 19.55), (s * 3.75, CONN_DY)], 0.6)
        # bulk capacitor to the planes
        cap_net = pcb.pad_net(c_bulk, 1 if s < 0 else 2)
        for x in (2.4, 3.6):
            T(cap_net, [(s * x, 14.8), (s * x, 16.05)], 0.6)
            V(cap_net, s * x, 16.05)
    assert pcb.pad_net(c_bulk, 1) == "+12V" and pcb.pad_net(c_bulk, 2) == "GND"
    # the thermal vias of the exposed pad end in a solid patch of copper on the back
    pcb.track("GND", "B.Cu", [at(-0.5, 0), at(0.5, 0)], 4.0, locked=True)
    # DIAG leaves between two configuration pins; fixed here so the router does not have to neck it down
    assert pcb.pad_net(r_pd, 1) == pcb.pad_net(u, 11), r_pd
    T(pcb.pad_net(u, 11), [(0, -2.45), (0, -3.3), (-0.325, -3.625), (-0.325, -4.3)], 0.2)
    # ground pins of the IC straight into its exposed pad
    for pin in (3, 7, 13, 18, 20):
        assert pcb.pad_net(u, pin) == "GND", (u, pin)
        x, y = pcb.pad(u, pin)
        x, y = x - ox, y - oy
        k = 1.5 / max(abs(x), abs(y))
        T("GND", [(x, y), (x * k if abs(x) > abs(y) else x, y * k if abs(y) > abs(x) else y)], 0.25)


def lights(pcb: Pcb):
    def P(ref, x, y, rot=0.0):
        pcb.place(ref, x, y, rot)

    # sink transistors, collector tab towards the connectors
    for q, (x, y), r_e, r_b, r_fb in (("Q4", (39.2, 44.6), "R43", "R31", "R35"),
                                      ("Q6", (39.2, 32.0), "R45", "R33", "R37"),
                                      ("Q5", (50.6, 44.6), "R44", "R32", "R36"),
                                      ("Q7", (50.6, 32.0), "R46", "R34", "R38")):
        P(q, x, y, 270)
        P(r_e, x - 2.3, y - 6.2, 90)
        P(r_fb, x - 0.3, y - 6.0, 90)
        P(r_b, x + 2.3, y - 6.0, 90)

    # op-amps: half A on the lower pin row, half B on the upper one
    for u, x, (c_a, r_a, c_b, r_b), c_dec in (("U5", 40.0, ("C32", "R39", "C33", "R40"), "C36"),
                                              ("U6", 51.6, ("C34", "R41", "C35", "R42"), "C37")):
        P(u, x, 14.3, 90)
        P(r_a, x - 3.6, 12.6, 90)
        P(c_a, x - 3.6, 15.9, 90)
        P(c_b, x + 3.6, 12.6, 90)
        P(r_b, x + 3.6, 15.9, 90)
        P(c_dec, x + 0.6, 19.0)

    P("F2", 46.0, 22.0)
    P("C38", 41.0, 22.0)


def power(pcb: Pcb):
    def P(ref, x, y, rot=0.0):
        pcb.place(ref, x, y, rot)

    P("J1", 71.3, 10.0, 180)
    P("F1", 73.4, 16.8)
    P("Q1", 81.5, 19.2, 90)
    P("D2", 74.2, 21.1, 180)
    P("D1", 81.6, 24.3)
    P("R1", 82.6, 26.3, 180)
    P("C2", 78.4, 25.0, 270)
    P("C1", 78.1, 32.75)
    P("C4", 78.4, 40.35)
    P("C3", 78.4, 43.55)
    P("C5", 78.0, 45.95)
    P("U1", 78.0, 50.5, 90)
    P("C6", 74.5, 50.5, 90)
    P("D3", 70.4, 50.3, 270)
    P("L1", 64.75, 38.9, 180)
    P("R2", 82.3, 47.0, 90)
    P("R3", 82.3, 51.0, 90)
    P("C7", 63.2, 31.0)
    P("C8", 61.0, 27.4)
    P("C9", 64.4, 27.4, 180)
    P("Q2", 62.0, 13.0, 270)
    P("R5", 59.3, 8.3)
    P("Q3", 67.0, 13.2, 180)
    P("R4", 67.3, 16.0)
    P("D4", 66.6, 7.6)
    P("R6", 66.6, 9.4)
    P("J2", 66.5, 19.5)

    # ---- high-current paths, drawn by hand ---------------------------------
    def T(net, pts, width):
        pcb.track(net, "F.Cu", pts, width, locked=True)

    def V(net, x, y):
        pcb.via(net, (x, y), *POWER_VIA, locked=True)

    def pad(ref, n):
        return pcb.pad(ref, n)

    def net(ref, n, name):
        assert pcb.pad_net(ref, n) == name, (ref, n, pcb.pad_net(ref, n))

    raw, fused, sw, boot = "/Power/VIN_RAW", "/Power/VIN_FUSED", "/Power/SW", "Net-(U1-BOOT)"
    for ref, n, name in (("J1", 1, raw), ("F1", 1, raw), ("F1", 2, fused), ("Q1", 5, fused), ("Q1", 1, "+12V"),
                         ("D2", 1, "+12V"), ("D1", 1, "+12V"), ("C2", 1, "+12V"), ("C1", 1, "+12V"),
                         ("C4", 1, "+12V"), ("C3", 1, "+12V"), ("C5", 1, "+12V"), ("U1", 7, "+12V"),
                         ("U1", 6, "GND"), ("U1", 8, sw), ("D3", 1, sw), ("L1", 1, sw), ("C6", 2, sw),
                         ("C6", 1, boot), ("U1", 1, boot), ("L1", 2, "5V_BUCK"), ("C7", 1, "5V_BUCK"),
                         ("C8", 1, "5V_BUCK"), ("Q2", 5, "5V_BUCK"), ("Q2", 1, "+5V")):
        net(ref, n, name)

    # jack -> fuse -> reverse-polarity FET
    T(raw, [pad("J1", 1), (71.3, 16.0)], 2.0)
    T(fused, [pad("F1", 2), (pad("Q1", 5)[0], 16.75)], 1.5)
    # 12 V rail: FET sources -> TVS, gate clamp, bulk capacitor -> buck input
    sx = [pad("Q1", n)[0] for n in (1, 2, 3)]
    T("+12V", [(min(sx), 21.9), (max(sx), 21.9)], 1.2)
    T("+12V", [(min(sx), 21.9), (76.35, 21.9)], 1.2)
    T("+12V", [(76.35, 21.5), (76.35, 23.2), (75.2, 24.35), (75.2, 31.8)], 2.0)
    T("+12V", [(pad("D1", 1)[0], 21.9), pad("D1", 1)], 0.8)
    T("+12V", [(pad("C2", 1)[0], 21.9), pad("C2", 1)], 0.5)
    for y in (26.0, 27.6, 29.2):
        V("+12V", 75.2, y)
    cx = pad("C3", 1)[0]
    T("+12V", [(75.6, 33.4), (cx, 35.6), pad("C4", 1), pad("C3", 1)], 1.2)
    T("+12V", [pad("C3", 1), pad("C5", 1), pad("U1", 7)], 0.6)
    # ground side of the input capacitors and of the catch diode
    T("GND", [pad("C5", 2), pad("U1", 6)], 0.6)
    T("GND", [pad("C3", 2), (79.6, 44.6), pad("C5", 2)], 0.6)
    gx = pad("C3", 2)[0]
    T("GND", [pad("C4", 2), pad("C3", 2)], 1.0)
    for y in (40.35, 41.95, 43.55):
        T("GND", [(gx, y), (gx + 1.5, y)], 0.8)
        V("GND", gx + 1.5, y)
    for x in (81.0, 82.3, 83.6):
        T("GND", [(x, 33.5), (x, 35.0)], 0.8)
        V("GND", x, 35.0)
    ax, ay = pad("D3", 2)
    for y in (ay - 1.1, ay, ay + 1.1):
        T("GND", [(ax, y), (ax + 2.2, y)], 0.8)
        V("GND", ax + 2.2, y)
    dx, dy = pad("D2", 2)
    T("GND", [(dx, dy), (dx - 1.95, dy)], 0.8)
    T("GND", [(dx - 1.95, dy - 0.7), (dx - 1.95, dy + 0.7)], 0.8)
    V("GND", dx - 1.95, dy - 0.7)
    V("GND", dx - 1.95, dy + 0.7)
    # switch node: IC -> catch diode -> inductor, bootstrap capacitor beside the IC
    kx, ky = pad("D3", 1)
    px, py = pad("U1", 8)
    T(sw, [(kx, py - 0.2), (px - 0.9, py - 0.2)], 1.6)
    T(sw, [(px - 0.9, py - 0.2), (px, py)], 0.9)
    T(sw, [(pad("C6", 2)[0], py - 0.2), pad("C6", 2)], 0.5)
    T(sw, [(kx - 0.2, ky - 0.4), (pad("L1", 1)[0] + 0.5, pad("L1", 1)[1] + 1.0)], 2.0)
    bx, by = pad("C6", 1)
    ux, uy = pad("U1", 1)
    T(boot, [(bx, by), (bx, uy - 0.8), (bx + 0.8, uy), (ux, uy)], 0.3)
    # buck output: inductor -> output capacitors -> ideal-diode FET -> 5 V plane to the header
    lx = 60.2
    T("5V_BUCK", [(lx, pad("L1", 2)[1] - 0.9), (lx, 16.2)], 1.6)
    d = [pad("Q2", n)[0] for n in (5, 6, 7, 8)]
    T("5V_BUCK", [(min(d), 15.6), (max(d), 15.6)], 1.2)
    for y in (18.5, 21.0, 23.5):
        V("5V_BUCK", lx, y)
    s5 = [pad("Q2", n) for n in (1, 2, 3)]
    T("+5V", [(min(q[0] for q in s5), 10.4), (max(q[0] for q in s5), 10.4)], 1.2)
    for x, y in s5:
        T("+5V", [(x, y), (x, 8.5)], 0.8)
        V("+5V", x, 8.5)


def planes(pcb: Pcb):
    """In1 is one ground plane; In2 carries 12 V, with islands for the two 5 V rails.

    Through-hole pins get thermal relief so they can be soldered by hand; vias connect solidly."""
    board = [(-1, -1), (W + 1, -1), (W + 1, H + 1), (-1, H + 1)]
    # 0.25 mm around foreign pins and in the thermal reliefs: with more, the copper between the pins of
    # the 40-pin header breaks up and its ground pins end on islands
    plane = dict(clearance=0.25, connect="tht_thermal", thermal_gap=0.25, thermal_width=0.5)
    pcb.zone("GND", "In1.Cu", board, name="GND plane", **plane)
    pcb.zone("+12V", "In2.Cu", board, name="+12V plane", **plane)
    # buck output: from the inductor up to the ideal diode, and under the two op-amps of the light sinks
    pcb.zone("5V_BUCK", "In2.Cu", [(35.5, 12.3), (69.3, 12.3), (69.3, 44.5), (58.4, 44.5), (58.4, 20.0), (35.5, 20.0)],
             priority=1, name="5V_BUCK plane", **plane)
    # 5 V to the Pi: along the header to pins 2 and 4, entering between the mounting hole and pin 1
    pcb.zone("+5V", "In2.Cu", [(5.2, 0.6), (12.3, 0.6), (12.3, 3.5), (7.3, 3.5), (7.3, 6.5), (65.5, 6.5),
                              (65.5, 12.0), (5.2, 12.0)], priority=2, name="+5V plane", **plane)
    # the pins that carry the whole supply current, and the thermal pads of the three power ICs
    pcb.solid_pads("J1")
    pcb.solid_pads("J3", (2, 4))
    pcb.solid_pads("U1", (9,))
    pcb.solid_pads("U3", (29,))
    pcb.solid_pads("U4", (29,))


def pours(pcb: Pcb):
    """Ground on what is left of the two outer layers, tied to the ground plane by a grid of vias."""
    board = [(-1, -1), (W + 1, -1), (W + 1, H + 1), (-1, H + 1)]
    # heat spreaders for the four current-sink transistors: copper on the collector tab, towards the connectors
    for q in ("Q4", "Q5", "Q6", "Q7"):
        x, y = pcb.pad(q, 4)
        pcb.zone(pcb.pad_net(q, 4), "F.Cu", [(x - 3.4, y - 1.4), (x + 3.4, y - 1.4), (x + 3.4, y + 2.0), (x - 3.4, y + 2.0)],
                 priority=1, clearance=0.3, name=f"{q} heat spreader")
    # the ground side of the big capacitors and diodes joins the pour without thermal relief, and the
    # output capacitors of the buck converter get vias to the ground plane right beside their pads
    for ref in ("C1", "C3", "C4", "C5", "C7", "C8", "C9", "C14", "C22", "D2", "D3"):
        assert pcb.pad_net(ref, 2) == "GND", ref
        pcb.solid_pads(ref, (2,))
    (x7, y7), (x8, y8), (x9, y9) = pcb.pad("C7", 2), pcb.pad("C8", 2), pcb.pad("C9", 2)
    near = [(x7 - 0.9, y7 - 2.1), (x7 + 0.9, y7 - 2.1), (x7 - 0.9, y7 + 2.1), (x7 + 0.9, y7 + 2.1), (x7 + 2.4, y7),
            ((x8 + x9) / 2, y8 - 1.7), ((x8 + x9) / 2, y8 + 1.7)]
    added = pcb.stitch("GND", near, *POWER_VIA, clearance=0.25)
    assert added >= 5, f"only {added} ground vias fit at the buck output capacitors"
    grid = [(2.0 + 3.0 * i, 2.0 + 3.0 * j) for j in range(18) for i in range(28)]
    r = CORNER
    inside = [(x, y) for x, y in grid
              if all(math.dist((x, y), h) > 4.2 for h in HOLES)
              and all(math.dist((x, y), c) > r - 1.0 or (abs(x - c[0]) < 0.01 or abs(y - c[1]) < 0.01)
                      for c in ((r, r), (W - r, r), (r, H - r), (W - r, H - r)))]
    pcb.stitch("GND", inside, clearance=0.4)
    # around the GPIO pins the supply layer carries ground instead of 12 V
    x0, x1 = header_pin(1)[0] - 1.07, header_pin(39)[0] + 1.97
    pcb.zone("GND", "In2.Cu", [(12.3, 0.6), (x1, 0.6), (x1, 6.5), (x0, 6.5), (x0, 3.5), (12.3, 3.5)], priority=3,
             clearance=0.25, connect="tht_thermal", thermal_gap=0.25, thermal_width=0.5, name="GND under the header")
    # no pour between the header pins: their ground pins are on the plane, and slivers there help nobody
    x0, x1 = header_pin(1)[0] - 1.6, header_pin(39)[0] + 1.6
    pcb.keepout(["F.Cu", "B.Cu"], [(x0, 0.7), (x1, 0.7), (x1, 6.3), (x0, 6.3)], name="header, no pour",
                tracks=False, vias=False, pour=True)
    for layer in ("F.Cu", "B.Cu"):
        pcb.zone("GND", layer, board, clearance=0.3, connect="thermal", thermal_gap=0.3, thermal_width=0.4,
                 name=f"GND pour {layer}")


LEGEND = (
    "SCANNER HAT rev A  -  Raspberry Pi 4 + OpenScan3",
    "J1  12 V DC in, centre positive, fuse 5 A",
    "J2  fan 5 V:  1 = +5V  2 = GND",
    "J4  end stop ROTOR,  J5  end stop TABLE:  1 = 3V3  2 = signal  3 = GND",
    "J6  camera trigger, isolated:  1 = collector (+)  2 = emitter (-)",
    "J7  motor ROTOR,  J8  motor TABLE:  1 = A2  2 = A1  3 = B1  4 = B2",
    "J9, J10  ring light:  1 = +12V  2, 3 = LED strings",
    "JP1 JP2 (ROTOR), JP3 JP4 (TABLE):  microsteps and UART address",
    "RV1 (ROTOR), RV2 (TABLE):  motor current,  Irms = VREF x 0.66 A/V",
)


def silkscreen(pcb: Pcb):
    """The board is too dense for designators, so those go to the fabrication layer (assembly drawing).

    The top side names what is set or plugged in by hand as far as there is room; the complete
    connector legend is on the back."""
    for ref in pcb.fp:
        pcb.reference(ref, "F.Fab", size=0.5)

    pcb.text("SCANNER HAT rev A", (56.3, 33.0), size=1.2, rot=90, bold=True)
    # each motor connector is named to the left of the capacitor above it
    for ref, x in (("J7", 8.4), ("J8", 21.0)):
        name = pcb.fp[ref].GetValue().split()[-1]
        pcb.text(name, (x, 44.6), size=1.0, rot=90)
    for ref in ("JP1", "JP2", "JP3", "JP4"):
        x, y = pcb.pad(ref, 1)
        pcb.text(pcb.fp[ref].GetValue(), (x, y - 1.75), size=0.7)
    for ref in ("RV1", "RV2"):
        x, y = pcb.pad(ref, 3)
        pcb.text("VREF", (x - 1.8, y - 1.8), size=0.7)
    # the lower of the two end-stop connectors; there is no room beside the connectors themselves
    x, y = pcb.pad("J5", 2)
    assert pcb.fp["J5"].GetValue() == "ENDSTOP TABLE"
    pcb.polygon([(x - 0.5, 39.6), (x + 0.5, 39.6), (x, 38.9)], "F.SilkS")
    pcb.text("END TABLE", (x - 0.2, 40.6), size=0.7)
    x, y = pcb.pad("J2", 1)
    pcb.text("FAN", (x - 3.6, y + 1.27), size=0.8, rot=90)
    pcb.text("+", (x - 2.4, y), size=0.8)
    # supply jack: voltage and the usual polarity symbol (centre positive)
    assert pcb.pad_net("J1", 1).endswith("VIN_RAW")
    cx, cy = 66.9, 4.7
    pcb.text("12V", (cx, 2.0), size=1.1, bold=True)
    pcb.circle((cx, cy), 0.25, "F.SilkS", width=0.15, fill=True)
    pcb.arc((cx + 0.4, cy - 0.7), (cx - 0.8, cy), (cx + 0.4, cy + 0.7), "F.SilkS", width=0.15)
    pcb.line((cx, cy), (cx + 1.2, cy), "F.SilkS", width=0.15)
    pcb.line((cx - 0.8, cy), (cx - 1.3, cy), "F.SilkS", width=0.15)
    pcb.text("+", (cx + 1.75, cy), size=0.8)
    pcb.text("-", (cx - 1.8, cy), size=0.8)

    for i, line in enumerate(LEGEND):
        pcb.text(line, (33.0, 10.2 + 1.8 * i), "B.SilkS", size=0.8 if i else 1.0, bold=not i)


def unrouted(keepout_margin: float = 0.0) -> Pcb:
    """Outline, parts, hand-drawn tracks and the inner planes: what the autorouter starts from.

    The autorouter lets tracks touch a keep-out area, which KiCad reports; it is therefore given
    keep-outs that are `keepout_margin` larger on every side."""
    pcb = Pcb(ROOT / "build" / f"{NAME}.net", layers=4, thickness=1.6, models=MODELS)

    pcb.rounded_rect(0, 0, W, H, CORNER)
    x0, y0, x1, y1 = CAMERA_SLOT
    r = (x1 - x0) / 2
    pcb.line((x0, y0 + r), (x0, y1 - r))
    pcb.line((x1, y0 + r), (x1, y1 - r))
    pcb.arc((x0, y0 + r), (x0 + r, y0), (x1, y0 + r))
    pcb.arc((x1, y1 - r), (x0 + r, y1), (x0, y1 - r))
    # keep copper away from the slot (the fab mills it, and the ribbon cable rubs there)
    m = 0.6 + keepout_margin
    pcb.keepout(["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"],
                [(x0 - m, y0 - m), (x1 + m, y0 - m), (x1 + m, y1 + m), (x0 - m, y1 + m)], name="camera slot")

    place_parts(pcb)
    pcb.check_all_placed()
    planes(pcb)
    return pcb


def route(passes: int = 40):
    """Run the autorouter on the current placement and store its tracks next to the board."""
    drills = {c["via_diameter"]: c["via_drill"] for c in PROJECT["classes"]}
    result = autoroute.route(unrouted(keepout_margin=0.15), kicad_pro(NAME, PROJECT), ROOT / "build" / "route" / NAME,
                             signature=unrouted().signature(), via_drills=drills, passes=passes)
    autoroute.save(result, ROUTE_FILE)
    return result


def build() -> Pcb:
    pcb = unrouted()
    autoroute.apply(pcb, ROUTE_FILE)
    pours(pcb)
    silkscreen(pcb)
    return pcb
