#!/usr/bin/env python3
"""Build JLCPCB BOM + CPL files from docs/bom and fab/*/pos.csv.

The LCSC map is the curated list checked against JLCPCB stock. Re-run after BOM
changes. Through-hole parts and the Nichia LEDs are marked so Economic SMT can
skip them; see fab/jlcpcb/README.md.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "fab/jlcpcb"

# ref -> (lcsc, assemble, note)
# assemble: True = SMT at JLCPCB, False = hand solder / customer supplied
HAT_MAP: dict[str, tuple[str, bool, str]] = {
    "C1": ("C976030", True, "470u 35V 10x10.2 aluminium electrolytic"),
    "C2": ("C14663", True, "100n 50V X7R 0603 Basic"),
    "C3": ("C138687", True, "10u 50V X7R 1210"),
    "C4": ("C138687", True, "10u 50V X7R 1210"),
    "C5": ("C14663", True, "100n 50V X7R 0603 Basic"),
    "C6": ("C57112", True, "10n 50V X7R 0603 Basic"),
    # Substitute: design asked for KEMET T520 10V/25mOhm; stocked part is 6.3V/18mOhm.
    "C7": ("C134173", True, "SUBSTITUTE 6TPE330MIL 330u 6.3V 18mOhm polymer (for 5V rail)"),
    "C8": ("C15850", True, "10u 25V X5R 0805 Basic (BOM said 16V)"),
    "C9": ("C14663", True, ""),
    "C10": ("C14663", True, ""),
    "C11": ("C14663", True, ""),
    "C12": ("C14663", True, ""),
    "C13": ("C14663", True, ""),
    "C14": ("C3339", True, "100u 35V 6.3x7.7 aluminium electrolytic"),
    "C15": ("C14663", True, ""),
    "C16": ("C21122", True, "22n 50V X7R 0603 Basic"),
    "C17": ("C1779", True, "4.7u 25V X5R 0805 Basic"),
    "C18": ("C14663", True, ""),
    "C19": ("C14663", True, ""),
    "C20": ("C14663", True, ""),
    "C21": ("C14663", True, ""),
    "C22": ("C3339", True, "100u 35V 6.3x7.7 aluminium electrolytic"),
    "C23": ("C14663", True, ""),
    "C24": ("C21122", True, "22n 50V X7R 0603 Basic"),
    "C25": ("C1779", True, "4.7u 25V X5R 0805 Basic"),
    "C26": ("C14663", True, ""),
    "C27": ("C14663", True, ""),
    "C28": ("C15849", True, "1u 50V X5R 0603 Basic"),
    "C29": ("C15849", True, ""),
    "C30": ("C15849", True, ""),
    "C31": ("C15849", True, ""),
    "C32": ("C1636", True, "1n 50V C0G 0603"),
    "C33": ("C1636", True, ""),
    "C34": ("C1636", True, ""),
    "C35": ("C1636", True, ""),
    "C36": ("C14663", True, ""),
    "C37": ("C14663", True, ""),
    "C38": ("C14663", True, ""),
    "D1": ("C2103", True, "BZT52C10"),
    "D2": ("C113988", True, "SMBJ15A"),
    "D3": ("C72264", True, "B540C-13-F"),
    "D4": ("C12624", True, "0603 green"),
    "F1": ("C66503", True, "0452005.MRL 5A NANO2"),
    "F2": ("C12559", True, "SMD1812P050TF/30 PTC 0.5A 30V"),
    # Full factory assembly (incl. TH). J3 is bottom → needs double-sided PCBA.
    "J1": ("C381116", True, "TH top. LCSC DC-005-5A-2.0 (2.0 mm pin); design is 5.5/2.1 — verify"),
    "J2": ("C32713268", True, "TH top 1x2 pin header"),
    "J3": ("C5124634", True, "TH bottom 2x20 female — requires double-sided assembly"),
    "J4": ("C2908601", True, "TH top XH-3"),
    "J5": ("C2908601", True, "TH top XH-3"),
    "J6": ("C2908600", True, "TH top XH-2 camera trigger; optional but included in full assembly"),
    "J7": ("C144395", True, "TH top XH-4"),
    "J8": ("C144395", True, "TH top XH-4"),
    "J9": ("C131339", True, "TH top PH-3"),
    "J10": ("C131339", True, "TH top PH-3"),
    "L1": ("C151872", True, "MWSA1004S-150MT 15uH 10x10 Isat 6.5A (substitute for SRP1038C-150M)"),
    "Q1": ("C2841482", True, "AO4407A"),
    "Q2": ("C2841482", True, "AO4407A"),
    "Q3": ("C154733", True, "DMMT5401-7-F"),
    "Q4": ("C16602", True, "BCP56-16T1G"),
    "Q5": ("C16602", True, "BCP56-16T1G"),
    "Q6": ("C16602", True, "BCP56-16T1G"),
    "Q7": ("C16602", True, "BCP56-16T1G"),
    "R1": ("C25819", True, "47k Basic"),
    "R2": ("C25804", True, "10k Basic"),
    "R3": ("C22993", True, "3.16k"),
    "R4": ("C25804", True, "10k Basic"),
    "R5": ("C25819", True, "47k Basic"),
    "R6": ("C21190", True, "1k Basic"),
    "R7": ("C25804", True, "10k Basic"),
    "R8": ("C21190", True, "1k Basic"),
    "R9": ("C25804", True, "10k Basic"),
    "R10": ("C21190", True, "1k Basic"),
    "R11": ("C21190", True, "1k Basic"),
    "R12": ("C21190", True, "1k Basic"),
    "R13": ("C25804", True, "10k Basic"),
    "R14": ("C25804", True, "10k Basic"),
    "R15": ("C21190", True, "1k Basic"),
    "R16": ("C23162", True, "4.7k Basic"),
    "R17": ("C25804", True, "10k Basic"),
    "R18": ("C23138", True, "330R Basic"),
    "R19": ("C25804", True, "10k Basic"),
    "R20": ("C723649", True, "0.12R 1206 0.5W"),
    "R21": ("C723649", True, "0.12R 1206 0.5W"),
    "R22": ("C25804", True, "10k Basic"),
    "R23": ("C723649", True, "0.12R 1206 0.5W"),
    "R24": ("C723649", True, "0.12R 1206 0.5W"),
    "R25": ("C31850", True, "22k Basic"),
    "R26": ("C25819", True, "47k Basic"),
    "R27": ("C31850", True, "22k Basic"),
    "R28": ("C31850", True, "22k Basic"),
    "R29": ("C25819", True, "47k Basic"),
    "R30": ("C31850", True, "22k Basic"),
    "R31": ("C21190", True, "1k Basic"),
    "R32": ("C21190", True, "1k Basic"),
    "R33": ("C21190", True, "1k Basic"),
    "R34": ("C21190", True, "1k Basic"),
    "R35": ("C25804", True, "10k Basic"),
    "R36": ("C25804", True, "10k Basic"),
    "R37": ("C25804", True, "10k Basic"),
    "R38": ("C25804", True, "10k Basic"),
    "R39": ("C22938", True, "2.2M Preferred Extended (no feeder fee)"),
    "R40": ("C22938", True, "2.2M Preferred Extended"),
    "R41": ("C22938", True, "2.2M Preferred Extended"),
    "R42": ("C22938", True, "2.2M Preferred Extended"),
    "R43": ("C17415", True, "10R 0805 Basic"),
    "R44": ("C17415", True, "10R 0805 Basic"),
    "R45": ("C17415", True, "10R 0805 Basic"),
    "R46": ("C17415", True, "10R 0805 Basic"),
    "RV1": ("C719176", True, "TC33X-2-103E"),
    "RV2": ("C719176", True, "TC33X-2-103E"),
    "U1": ("C114425", True, "TPS5450DDAR"),
    "U2": ("C55144", True, "TLP291(GB-TP,SE CTR>=100%)"),
    "U3": ("C2150710", True, "TMC2209-LA-T"),
    "U4": ("C2150710", True, "TMC2209-LA-T"),
    "U5": ("C398360", True, "TLV9002IDR"),
    "U6": ("C398360", True, "TLV9002IDR"),
}

RING_MAP: dict[str, tuple[str, bool, str]] = {
    # Nichia not in JLCPCB stock — full assembly = customer-supplied + factory place.
    **{
        f"D{i}": (
            "Customer Supplied",
            True,
            "CUSTOMER SUPPLIED: Nichia NF2W757G-F1 Optisolis 5000K CRI>=95 — ship to JLCPCB",
        )
        for i in range(1, 13)
    },
    "J1": ("C160353", True, "SMD PH bottom — double-sided assembly: B3B-PH-SM4-TB"),
    "J2": ("C160353", True, "SMD PH bottom — double-sided assembly: B3B-PH-SM4-TB"),
}


def expand_refs(refs: str) -> list[str]:
    out: list[str] = []
    for part in refs.split(","):
        part = part.strip()
        m = re.match(r"^([A-Z]+)(\d+)$", part)
        if not m:
            raise ValueError(f"bad ref {part!r}")
        out.append(part)
    return out


def read_bom(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_pos(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def jlc_rotation(rot: float, side: str) -> float:
    """KiCad → JLCPCB rotation. Bottom side is mirrored."""
    r = float(rot) % 360
    if side.lower() == "bottom":
        r = (180.0 - r) % 360
    return round(r, 3)


def write_hat() -> None:
    bom_rows = read_bom(ROOT / "docs/bom/scanner-hat-bom.csv")
    pos_rows = {r["Ref"].strip('"'): r for r in read_pos(ROOT / "fab/scanner-hat/scanner-hat-pos.csv")}

    bom_out = OUT / "scanner-hat-bom.csv"
    cpl_out = OUT / "scanner-hat-cpl.csv"
    notes_out = OUT / "scanner-hat-notes.txt"

    bom_lines = []
    notes = []
    missing = []
    for row in bom_rows:
        refs = expand_refs(row["Refs"])
        for ref in refs:
            if ref not in HAT_MAP:
                missing.append(ref)
                continue
            lcsc, assemble, note = HAT_MAP[ref]
            bom_lines.append(
                {
                    "Comment": row["Value"],
                    "Designator": ref,
                    "Footprint": row["Footprint"].split(":")[-1],
                    "LCSC Part #": lcsc,
                    "Assemble": "yes" if assemble else "no",
                    "Note": note,
                }
            )
            if note:
                notes.append(f"{ref}: {note}")

    if missing:
        raise SystemExit(f"HAT refs without LCSC map: {missing}")

    # JLCPCB upload BOM: Comment, Designator, Footprint, LCSC Part #
    # Keep Assemble/Note in a companion file and also a full BOM for humans.
    with bom_out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["Comment", "Designator", "Footprint", "LCSC Part #"])
        w.writeheader()
        for line in bom_lines:
            if line["Assemble"] == "yes":
                w.writerow({k: line[k] for k in w.fieldnames})

    with (OUT / "scanner-hat-bom-full.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f, fieldnames=["Comment", "Designator", "Footprint", "LCSC Part #", "Assemble", "Note"]
        )
        w.writeheader()
        w.writerows(bom_lines)

    with cpl_out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writeheader()
        for line in bom_lines:
            if line["Assemble"] != "yes":
                continue
            ref = line["Designator"]
            p = pos_rows[ref]
            side = p["Side"].strip('"').lower()
            w.writerow(
                {
                    "Designator": ref,
                    "Mid X": f"{float(p['PosX']):.4f}mm",
                    "Mid Y": f"{float(p['PosY']):.4f}mm",
                    "Layer": "top" if side == "top" else "bottom",
                    "Rotation": f"{jlc_rotation(float(p['Rot']), side):.3f}",
                }
            )

    notes_out.write_text(
        "Scanner HAT – JLCPCB notes (FULL assembly)\n"
        "==========================================\n\n"
        "Upload scanner-hat-gerbers.zip + scanner-hat-bom.csv + scanner-hat-cpl.csv.\n"
        "Includes ALL SMD and through-hole connectors J1–J10.\n"
        "J3 is on the BOTTOM — order double-sided PCBA (Standard if Economic is top-only).\n"
        "Request X-ray for U3/U4 (TMC2209 QFN).\n\n"
        + "\n".join(notes)
        + "\n",
        encoding="utf-8",
    )


def write_ring() -> None:
    bom_rows = read_bom(ROOT / "docs/bom/ring-light-bom.csv")
    pos_rows = {r["Ref"].strip('"'): r for r in read_pos(ROOT / "fab/ring-light/ring-light-pos.csv")}

    bom_lines = []
    notes = []
    for row in bom_rows:
        for ref in expand_refs(row["Refs"]):
            lcsc, assemble, note = RING_MAP[ref]
            bom_lines.append(
                {
                    "Comment": row["Value"],
                    "Designator": ref,
                    "Footprint": row["Footprint"].split(":")[-1],
                    "LCSC Part #": lcsc,
                    "Assemble": "yes" if assemble else "no",
                    "Note": note,
                }
            )
            notes.append(f"{ref}: {note}")

    # No SMT parts by default (LEDs customer-supplied, connectors hand-soldered).
    # Still write empty-ish BOM for PCB-only orders, and a full BOM for consignment.
    with (OUT / "ring-light-bom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["Comment", "Designator", "Footprint", "LCSC Part #"])
        w.writeheader()
        for line in bom_lines:
            if line["Assemble"] == "yes":
                w.writerow({k: line[k] for k in w.fieldnames})

    with (OUT / "ring-light-bom-full.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f, fieldnames=["Comment", "Designator", "Footprint", "LCSC Part #", "Assemble", "Note"]
        )
        w.writeheader()
        w.writerows(bom_lines)

    with (OUT / "ring-light-cpl.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writeheader()
        for line in bom_lines:
            if line["Assemble"] != "yes":
                continue
            ref = line["Designator"]
            p = pos_rows[ref]
            side = p["Side"].strip('"').lower()
            w.writerow(
                {
                    "Designator": ref,
                    "Mid X": f"{float(p['PosX']):.4f}mm",
                    "Mid Y": f"{float(p['PosY']):.4f}mm",
                    "Layer": "top" if side == "top" else "bottom",
                    "Rotation": f"{jlc_rotation(float(p['Rot']), side):.3f}",
                }
            )

    # Helper CPL that includes LED positions for consignment / self-assembly
    with (OUT / "ring-light-cpl-all.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writeheader()
        for ref, p in sorted(pos_rows.items()):
            side = p["Side"].strip('"').lower()
            w.writerow(
                {
                    "Designator": ref,
                    "Mid X": f"{float(p['PosX']):.4f}mm",
                    "Mid Y": f"{float(p['PosY']):.4f}mm",
                    "Layer": "top" if side == "top" else "bottom",
                    "Rotation": f"{jlc_rotation(float(p['Rot']), side):.3f}",
                }
            )

    (OUT / "ring-light-notes.txt").write_text(
        "Ring light – JLCPCB notes (FULL assembly)\n"
        "=========================================\n\n"
        "Upload ring-light-gerbers.zip + ring-light-bom.csv + ring-light-cpl.csv.\n"
        "D1–D12 are Customer Supplied Nichia NF2W757G-F1 — buy and ship to JLCPCB.\n"
        "J1/J2 are bottom-side PH — needs double-sided assembly.\n\n"
        + "\n".join(notes)
        + "\n",
        encoding="utf-8",
    )


def _spare_qty(per_board: int, assemble: bool, lcsc: str) -> int:
    """Suggested buy qty for one board when self-sourcing (extras for loss)."""
    if not lcsc:
        # e.g. Nichia LEDs: a few spares for soldering loss
        return per_board + max(3, per_board // 4)
    if per_board <= 1:
        return 2
    if per_board <= 4:
        return per_board + 2
    return per_board + max(5, per_board // 5)


def _group_bom_rows(rows: list[dict]) -> list[dict]:
    groups: dict[str, dict] = {}
    for row in rows:
        lcsc = (row.get("LCSC Part #") or "").strip()
        key = lcsc if lcsc else f"NO-LCSC:{row['Comment']}:{row['Footprint']}"
        g = groups.setdefault(
            key,
            {
                "Comment": row["Comment"],
                "Footprint": row["Footprint"],
                "LCSC Part #": lcsc,
                "Assemble": row.get("Assemble", ""),
                "Note": row.get("Note", ""),
                "refs": [],
            },
        )
        g["refs"].append(row["Designator"])
        if row.get("Note") and not g["Note"]:
            g["Note"] = row["Note"]
    return sorted(
        groups.values(),
        key=lambda x: (0 if x["LCSC Part #"] else 1, x["Comment"], x["LCSC Part #"]),
    )


def _where_for(g: dict) -> str:
    lcsc = g["LCSC Part #"]
    if lcsc:
        return "LCSC / JLCPCB parts cart"
    if "Nichia" in g["Note"] or "NF2W757" in g["Comment"]:
        return "Digi-Key / Mouser (not at JLCPCB)"
    return "buy elsewhere"


KIT_FIELDS = [
    "Comment",
    "Designators",
    "Footprint",
    "LCSC Part #",
    "Qty (1 board)",
    "Qty (buy suggested)",
    "Where",
    "Note",
]


def _write_kit_csv(path: Path, groups: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=KIT_FIELDS)
        w.writeheader()
        for g in groups:
            n = len(g["refs"])
            lcsc = g["LCSC Part #"]
            w.writerow(
                {
                    "Comment": g["Comment"],
                    "Designators": " ".join(g["refs"]),
                    "Footprint": g["Footprint"],
                    "LCSC Part #": lcsc,
                    "Qty (1 board)": n,
                    "Qty (buy suggested)": _spare_qty(n, True, lcsc),
                    "Where": _where_for(g),
                    "Note": g["Note"],
                }
            )


def write_parts_kits() -> None:
    """Side-buy lists (Path A companion) + full kits (Path B bare PCB)."""
    # Path A companion: only parts NOT in JLCPCB SMT (Assemble=no).
    hat_rows = read_bom(OUT / "scanner-hat-bom-full.csv")
    ring_rows = read_bom(OUT / "ring-light-bom-full.csv")

    hat_side = _group_bom_rows([r for r in hat_rows if r.get("Assemble") == "no"])
    ring_side = _group_bom_rows([r for r in ring_rows if r.get("Assemble") == "no"])
    _write_kit_csv(OUT / "parts-kit-scanner-hat.csv", hat_side)
    _write_kit_csv(OUT / "parts-kit-ring-light.csv", ring_side)

    (OUT / "parts-kit-scanner-hat-notes.txt").write_text(
        "Parts kit (side buy) – scanner-hat\n"
        "==================================\n\n"
        "For Path A (JLCPCB SMT): buy ONLY these parts. Everything else is in\n"
        "scanner-hat-bom.csv and is assembled at the factory, including TMC2209\n"
        "U3/U4 (LCSC C2150710, QFN-28).\n\n"
        "This list is the through-hole connectors J1–J10. Hand-solder after SMT.\n"
        "J6 (camera trigger) is optional and may be left empty.\n",
        encoding="utf-8",
    )
    (OUT / "parts-kit-ring-light-notes.txt").write_text(
        "Parts kit (side buy) – ring-light\n"
        "=================================\n\n"
        "Ring PCBs are ordered bare (no SMT at JLCPCB). Buy:\n"
        "  - 12x Nichia NF2W757G-F1 (Digi-Key / Mouser; not in JLCPCB stock)\n"
        "  - 2x JST-PH B3B-PH-SM4-TB (LCSC C160353), bottom side\n\n"
        "Placement: ring-light-cpl-all.csv\n",
        encoding="utf-8",
    )

    # Path B / PCB-only: every part (SMD + TH + Nichia), for full hand assembly.
    _write_kit_csv(OUT / "parts-kit-scanner-hat-all.csv", _group_bom_rows(hat_rows))
    _write_kit_csv(OUT / "parts-kit-ring-light-all.csv", _group_bom_rows(ring_rows))
    (OUT / "parts-kit-scanner-hat-all-notes.txt").write_text(
        "Parts kit (ALL) – scanner-hat – PCB-only / hand assembly\n"
        "========================================================\n\n"
        "Order bare PCBs only. Buy every line here, including TMC2209 QFN\n"
        "(U3/U4, LCSC C2150710). Needs hot air / hot plate + paste (or stencil).\n"
        "Placement: scanner-hat-cpl-hand.csv (in pcb-only/).\n",
        encoding="utf-8",
    )

    # Human-readable split for Path A (factory SMT) — kept for optional use.
    (OUT / "PATH-A-SPLIT.txt").write_text(
        "מסלול א׳ – מה במפעל ומה בצד\n"
        "===========================\n\n"
        "במפעל (JLCPCB Economic SMT, צד עליון):\n"
        "  - כל רכיבי ה-SMD של ה-HAT, כולל שני TMC2209-LA-T (U3/U4, LCSC C2150710, QFN)\n"
        "  - קבצים: scanner-hat-gerbers.zip + scanner-hat-bom.csv + scanner-hat-cpl.csv\n"
        "  - פירוט שורות: scanner-hat-bom.csv (106 רכיבים)\n\n"
        "לקנייה בצד + הלחמה ידנית (HAT):\n"
        "  - J1 שקע DC, J2 מאוורר, J3 כותרת 2x20 ל-Pi\n"
        "  - J4/J5 endstop, J6 טריגר מצלמה (אופציונלי)\n"
        "  - J7/J8 מנועים, J9/J10 טבעת\n"
        "  - קובץ: parts-kit-scanner-hat.csv\n\n"
        "טבעת התאורה (תמיד לוח ריק במסלול א׳):\n"
        "  - במפעל: רק ייצור PCB — ring-light-gerbers.zip\n"
        "  - בצד: 12 לדים Nichia + 2 מחברי PH — parts-kit-ring-light.csv\n",
        encoding="utf-8",
    )


def write_pcb_only_package() -> None:
    """Self-contained folder: bare Gerbers + full kits + hand-placement CPLs."""
    dest = OUT / "pcb-only"
    dest.mkdir(parents=True, exist_ok=True)

    for name in ("scanner-hat", "ring-light"):
        src = OUT / f"{name}-gerbers.zip"
        if src.exists():
            (dest / f"{name}-gerbers.zip").write_bytes(src.read_bytes())

    # Full shopping lists (canonical copies for this path).
    for name in (
        "parts-kit-scanner-hat-all.csv",
        "parts-kit-ring-light-all.csv",
        "parts-kit-scanner-hat-all-notes.txt",
        "parts-kit-ring-light-notes.txt",
        "scanner-hat-bom-full.csv",
        "ring-light-bom-full.csv",
        "ring-light-cpl-all.csv",
    ):
        src = OUT / name
        if src.exists():
            (dest / name).write_bytes(src.read_bytes())

    # Hand-assembly CPL: every HAT designator from KiCad pos (SMD + TH).
    hat_pos = {r["Ref"].strip('"'): r for r in read_pos(ROOT / "fab/scanner-hat/scanner-hat-pos.csv")}
    with (dest / "scanner-hat-cpl-hand.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writeheader()
        for ref, p in sorted(hat_pos.items()):
            side = p["Side"].strip('"').lower()
            w.writerow(
                {
                    "Designator": ref,
                    "Mid X": f"{float(p['PosX']):.4f}mm",
                    "Mid Y": f"{float(p['PosY']):.4f}mm",
                    "Layer": "top" if side == "top" else "bottom",
                    "Rotation": f"{jlc_rotation(float(p['Rot']), side):.3f}",
                }
            )

    (dest / "README.md").write_text(
        "# ייצור בלי הרכבה — הלחמה עצמית מלאה\n"
        "\n"
        "זו החבילה להזמנה כש־**אין SMT במפעל**: רק לוחות ריקים, וכל הרכיבים "
        "(כולל שני ה־TMC2209 ב־QFN) נקנים ומוחמים אצלכם / בעבודה.\n"
        "\n"
        "## מה מעלים ל־JLCPCB (PCB only, בלי PCBA)\n"
        "\n"
        "| קובץ | לוח | הגדרות מומלצות |\n"
        "|---|---|---|\n"
        "| `scanner-hat-gerbers.zip` | HAT | 4 שכבות, 85×56 מ״מ, 1.6 מ״מ, **ENIG**, כמות 5, **בלי הרכבה** |\n"
        "| `ring-light-gerbers.zip` | טבעת | 2 שכבות, 54×54 מ״מ, 1.6 מ״מ, ENIG או HASL, **בלי SMT** |\n"
        "\n"
        "באתר: לא בוחרים Assembly / PCBA.\n"
        "\n"
        "## מה קונים בנפרד (קיט מלא)\n"
        "\n"
        "| קובץ | תוכן |\n"
        "|---|---|\n"
        "| `parts-kit-scanner-hat-all.csv` | **כל** רכיבי ה־HAT: נגדים, קבלים, שבבים, **TMC2209 ×2 (C2150710)**, מחברים |\n"
        "| `parts-kit-ring-light-all.csv` | 12× Nichia NF2W757G-F1 + 2× PH (C160353) |\n"
        "\n"
        "עמודת `Qty (buy suggested)` כוללת עודפים. שורות בלי LCSC (הלדים) — Digi-Key / Mouser.\n"
        "\n"
        "## מיקומים להלחמה\n"
        "\n"
        "| קובץ | שימוש |\n"
        "|---|---|\n"
        "| `scanner-hat-cpl-hand.csv` | מיקום וזווית לכל רכיב על ה־HAT |\n"
        "| `ring-light-cpl-all.csv` | מיקום לכל לדים ומחברי הטבעת |\n"
        "| `scanner-hat-bom-full.csv` | BOM מפורט לפי Designator |\n"
        "\n"
        "## הערות\n"
        "\n"
        "- U3/U4 הם QFN-28: פלטה חמה / אוויר חם + משחת הלחמה (או שבלונה).\n"
        "- J3 (כותרת 2×20) בצד התחתון של ה־HAT; J1–J10 של הטבעת — J1/J2 בצד אחורי.\n"
        "- תחליפים: C7=`C134173` (6.3V), L1=`C151872`, J1=`C381116` (פינה 2.0 מ״מ).\n"
        "- יצירה מחדש מהשורש: `python3 tools/jlcpcb_export.py`\n",
        encoding="utf-8",
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    write_hat()
    write_ring()
    write_parts_kits()
    # copy gerbers next to the order files for convenience
    for name in ("scanner-hat", "ring-light"):
        src = ROOT / f"fab/{name}/{name}-gerbers.zip"
        dst = OUT / f"{name}-gerbers.zip"
        if src.exists():
            dst.write_bytes(src.read_bytes())
    write_pcb_only_package()
    print(f"wrote files in {OUT}")
    print(f"pcb-only package: {OUT / 'pcb-only'}")


if __name__ == "__main__":
    main()
