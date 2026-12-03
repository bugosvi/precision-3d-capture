"""Generate the ring-light schematic (KiCad 9 project, one sheet)."""

from __future__ import annotations

from schgen.draw import C0805, Draw
from schgen.sch import Project, Schematic, uid

NAME = "ring-light"
LIB = "scanner"


def build():
    proj = Project(NAME, uid(NAME, "root"), "Ring light", "A", "2026-12-03",
                   company="DIY photogrammetry scanner")
    s = Schematic(proj, f"{NAME}.kicad_sch", "12 x Nichia Optisolis, 4 strings", 1, paper="A4")
    d = Draw(s)

    d.text("RING LIGHT", (8, 10), size=3.5, bold=True)
    d.text("Passive LED board.\nThe current sinks are on the Scanner HAT.", (8, 14), size=1.5)

    # ---- connector ------------------------------------------------------
    d.box(8, 20, 34, 44, "CABLE FROM HAT (J9)")
    j1 = d.part("Connector_Generic_MountingPin:Conn_01x06_MountingPin", "J1", "TO HAT", 26, 30,
                footprint="Connector_JST:JST_PH_S6B-PH-SM4-TB_1x06-1MP_P2.00mm_Horizontal",
                fields={"MPN": "S6B-PH-SM4-TB", "Manufacturer": "JST"},
                ref_at=(1.5, -1), val_at=(1.5, 0.5))
    d.lab("+12V_LED", j1, 1, 2)
    for n in range(1, 5):
        d.lab(f"LED_K{n}", j1, n + 1, 2)
    g = j1.p(6)
    d.wire(g, (22, g[1]), (22, 37), (26, 37), (26, 39))
    d.wire(j1.p("MP"), (26, 37))
    d.dot((26, 37))
    d.gnd((26, 39))
    d.wire((22, 37), (19, 37))
    d.dot((22, 37))
    d.flag((19, 37))

    # ---- LED strings ------------------------------------------------------
    d.box(38, 20, 104, 62, "LED STRINGS (3 in series, 0 ... 78 mA)")
    bus = 44
    rows = [28, 35, 42, 49]
    d.label("+12V_LED", (bus - 2, rows[0]), "l")
    d.wire((bus - 2, rows[0]), (bus, rows[0]))
    d.wire((bus, rows[0]), (bus, rows[-1]))
    for y in rows[:-1]:
        d.dot((bus, y))
    d.wire((bus, rows[-1]), (bus, 54))
    d.dot((bus, rows[-1]))
    c1 = d.C("C1", "1u 25V", (bus, 54), "d", fp=C0805, fields={"Spec": "25V X7R 0805"})
    d.gnd(c1.p(2))

    n = 0
    for i, y in enumerate(rows):
        x = bus + 4
        d.wire((bus, y), (x, y))
        for k in range(3):
            n += 1
            led = d.D(
                f"{LIB}:NF2W757G-F1", f"D{n}", "NF2W757G-F1", (x + 3, y), "l",
                base=("Device", "LED"),
                base_props={
                    "Value": "NF2W757G-F1",
                    "Description": "Nichia 757 Optisolis white LED, 5000 K, Ra >= 95, 3.0 x 3.0 mm, 100 mA max",
                },
                footprint="",
                fields={"MPN": "NF2W757G-F1", "Manufacturer": "Nichia",
                        "Spec": "5000 K colour rank; footprint still to be drawn from the datasheet"},
                hide_value=True)
            nxt = x + 7 if k < 2 else x + 6
            d.wire(led.p(1), (nxt, y))
            x += 7
        d.label(f"LED_K{i + 1}", (x - 1, y))
        d.text(f"string {i + 1}  -  group {'A' if i < 2 else 'B'}", (x + 8, y - 0.4))

    d.text("All LEDs: Nichia NF2W757G-F1 Optisolis, 5000 K, Ra >= 95 (R9 >= 85).  Vf 2.9 V typ at 65 mA, 100 mA absolute maximum.\n"
           "Group A (strings 1, 2) is dimmed by GPIO12, group B (strings 3, 4) by GPIO13.\n"
           "Place the LEDs so that each group forms a complete, evenly spaced ring (A and B strings alternate around the lens).\n"
           "With a cross-polarising film over group A only, software can switch between polarised and plain light.", (44, 7.5))

    # ---- mounting ----------------------------------------------------------
    d.box(8, 48, 34, 62, "MOUNTING (M2)")
    for i in range(3):
        d.part("Mechanical:MountingHole", f"H{i + 1}", "M2", 12 + i * 8, 56,
               footprint="MountingHole:MountingHole_2.2mm_M2", in_bom=False,
               ref_at=(1.5, -0.5), val_at=(1.5, 0.5))
    return proj, {f"{NAME}.kicad_sch": s.render()}
