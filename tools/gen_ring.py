"""Generate the ring-light schematic (KiCad 9 project, one sheet)."""

from __future__ import annotations

from schgen.draw import Draw
from schgen.sch import Project, Schematic, uid

NAME = "ring-light"
LIB = "scanner"
LED_FP = "scanner:LED_Nichia_NF2W757G-F1"


def build():
    proj = Project(NAME, uid(NAME, "root"), "Ring light", "A", "2026-12-03",
                   company="DIY photogrammetry scanner")
    s = Schematic(proj, f"{NAME}.kicad_sch", "12 x Nichia Optisolis, 4 strings", 1, paper="A4")
    d = Draw(s)

    d.text("RING LIGHT", (8, 10), size=3.5, bold=True)
    d.text("Passive LED board.\nThe current sinks are on the Scanner HAT.", (8, 14), size=1.5)

    # ---- connectors ------------------------------------------------------
    d.box(8, 20, 34, 46, "CABLES FROM HAT (J9, J10)")
    for i, (ref, name, ka, kb) in enumerate((("J1", "RING 1", 1, 3), ("J2", "RING 2", 2, 4))):
        y = 27 + 11 * i
        j = d.part("Connector_Generic_MountingPin:Conn_01x03_MountingPin", ref, name, 26, y,
                   footprint="Connector_JST:JST_PH_B3B-PH-SM4-TB_1x03-1MP_P2.00mm_Vertical",
                   fields={"MPN": "B3B-PH-SM4-TB", "Manufacturer": "JST"},
                   ref_at=(1.5, -1), val_at=(1.5, 0.5))
        d.lab("+12V_LED", j, 1, 2)
        d.lab(f"LED_K{ka}", j, 2, 2)
        d.lab(f"LED_K{kb}", j, 3, 2)
        mp = j.p("MP")
        d.wire(mp, (mp[0], mp[1] + 1), (mp[0] - 6, mp[1] + 1))
        d.label("+12V_LED", (mp[0] - 6, mp[1] + 1), "l")

    # ---- LED strings ------------------------------------------------------
    d.box(38, 20, 104, 62, "LED STRINGS (3 in series, 0 ... 78 mA)")
    bus = 44
    rows = [28, 35, 42, 49]
    d.label("+12V_LED", (bus - 2, rows[0]), "l")
    d.wire((bus - 2, rows[0]), (bus, rows[0]))
    d.wire((bus, rows[0]), (bus, rows[-1]))
    for y in rows[:-1]:
        d.dot((bus, y))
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
                footprint=LED_FP,
                fields={"MPN": "NF2W757G-F1", "Manufacturer": "Nichia",
                        "Spec": "5000 K colour rank, Ra >= 95"},
                hide_value=True)
            nxt = x + 7 if k < 2 else x + 6
            d.wire(led.p(1), (nxt, y))
            x += 7
        d.label(f"LED_K{i + 1}", (x - 1, y))
        d.text(f"string {i + 1}  -  group {'A' if i < 2 else 'B'}", (x + 8, y - 0.4))

    d.text("All LEDs: Nichia NF2W757G-F1 Optisolis, 5000 K, Ra >= 95 (R9 >= 85).  Vf 2.9 V typ at 65 mA, 100 mA absolute maximum.\n"
           "Group A (strings 1, 2) is dimmed by GPIO12, group B (strings 3, 4) by GPIO13.\n"
           "On the board every string is an equilateral triangle and the groups alternate around the lens,\n"
           "so each group on its own is a complete, evenly spaced ring of six.\n"
           "The board has no ground: the current sinks are on the HAT.", (44, 7.5))

    # ---- mounting ----------------------------------------------------------
    d.box(8, 50, 34, 62, "MOUNTING (M3)")
    for i in range(4):
        d.part("Mechanical:MountingHole", f"H{i + 1}", "M3", 11 + i * 6, 57,
               footprint="MountingHole:MountingHole_3.2mm_M3", in_bom=False,
               ref_at=(0, -1.5, "center"), val_at=(0, 1.5, "center"))
    return proj, {f"{NAME}.kicad_sch": s.render()}
