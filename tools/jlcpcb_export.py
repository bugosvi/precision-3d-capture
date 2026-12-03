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
    "J1": ("C381116", False, "Hand solder. LCSC is DC-005-5A-2.0 (2.0 mm pin); design is 5.5/2.1. Verify or buy exact jack elsewhere"),
    "J2": ("C32713268", False, "Hand solder 1x2 pin header"),
    "J3": ("C5124634", False, "Hand solder 2x20 female, bottom side"),
    "J4": ("C2908601", False, "Hand solder XH-3"),
    "J5": ("C2908601", False, "Hand solder XH-3"),
    "J6": ("C2908600", False, "Hand solder XH-2; optional"),
    "J7": ("C144395", False, "Hand solder XH-4"),
    "J8": ("C144395", False, "Hand solder XH-4"),
    "J9": ("C131339", False, "Hand solder PH-3"),
    "J10": ("C131339", False, "Hand solder PH-3"),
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
    # Not in JLCPCB stock. Leave LCSC empty; buy elsewhere and consign or solder yourself.
    **{f"D{i}": ("", False, "CUSTOMER SUPPLIED: Nichia NF2W757G-F1 Optisolis 5000K CRI>=95") for i in range(1, 13)},
    "J1": ("C160353", False, "Hand solder or second-side SMT: B3B-PH-SM4-TB"),
    "J2": ("C160353", False, "Hand solder or second-side SMT: B3B-PH-SM4-TB"),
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
        "Scanner HAT – JLCPCB notes\n"
        "==========================\n\n"
        "Upload scanner-hat-bom.csv and scanner-hat-cpl.csv for Economic SMT (top side only).\n"
        "Hand-solder parts are omitted from those files; see scanner-hat-bom-full.csv.\n\n"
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
        "Ring light – JLCPCB notes\n"
        "=========================\n\n"
        "Default: order bare PCBs only. LEDs are not in JLCPCB stock.\n"
        "Buy Nichia NF2W757G-F1 elsewhere, then either:\n"
        "  - consign them to JLCPCB and ask for SMT of D1-D12 (use ring-light-cpl-all.csv), or\n"
        "  - solder them on a hot plate yourself.\n"
        "J1/J2 are on the bottom; hand-solder unless you pay for double-sided assembly.\n\n"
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


def write_parts_kits() -> None:
    """Aggregated LCSC shopping lists for bare-PCB + self-source parts."""
    for board, bom_name, out_name, extra_note in (
        (
            "scanner-hat",
            "scanner-hat-bom-full.csv",
            "parts-kit-scanner-hat.csv",
            "TMC2209 (U3/U4) is QFN-28: needs hot air or a stencil + paste. "
            "Through-hole connectors are in this list; solder them by hand.",
        ),
        (
            "ring-light",
            "ring-light-bom-full.csv",
            "parts-kit-ring-light.csv",
            "Nichia LEDs have no LCSC number — buy from Digi-Key/Mouser. "
            "J1/J2 are bottom-side PH connectors.",
        ),
    ):
        bom_path = OUT / bom_name
        rows = read_bom(bom_path)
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

        kit_path = OUT / out_name
        with kit_path.open("w", newline="", encoding="utf-8") as f:
            fields = [
                "Comment",
                "Designators",
                "Footprint",
                "LCSC Part #",
                "Qty (1 board)",
                "Qty (buy suggested)",
                "Where",
                "Note",
            ]
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for g in sorted(
                groups.values(),
                key=lambda x: (0 if x["LCSC Part #"] else 1, x["Comment"], x["LCSC Part #"]),
            ):
                n = len(g["refs"])
                lcsc = g["LCSC Part #"]
                assemble = g["Assemble"] == "yes"
                if lcsc:
                    where = "LCSC / JLCPCB parts cart"
                elif "Nichia" in g["Note"] or "NF2W757" in g["Comment"]:
                    where = "Digi-Key / Mouser (not at JLCPCB)"
                else:
                    where = "buy elsewhere"
                note = g["Note"]
                if not note and extra_note and any(
                    r.startswith("U3") or r.startswith("U4") for r in g["refs"]
                ):
                    note = "QFN — hard to hand-solder"
                w.writerow(
                    {
                        "Comment": g["Comment"],
                        "Designators": " ".join(g["refs"]),
                        "Footprint": g["Footprint"],
                        "LCSC Part #": lcsc,
                        "Qty (1 board)": n,
                        "Qty (buy suggested)": _spare_qty(n, assemble or bool(lcsc), lcsc),
                        "Where": where,
                        "Note": note,
                    }
                )

        (OUT / out_name.replace(".csv", "-notes.txt")).write_text(
            f"Parts kit – {board}\n"
            f"{'=' * (12 + len(board))}\n\n"
            "Order bare PCBs only at JLCPCB (no SMT). Buy the parts below separately,\n"
            "then assemble yourself (hot plate / hot air / stencil) or send parts to an assembler.\n\n"
            f"{extra_note}\n\n"
            f"File: {out_name}\n"
            "Placement for hand assembly: "
            + (
                "scanner-hat-cpl.csv (SMD) + hand-solder J1–J10 from the kit.\n"
                if board == "scanner-hat"
                else "ring-light-cpl-all.csv\n"
            ),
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
    print(f"wrote files in {OUT}")


if __name__ == "__main__":
    main()
