#!/usr/bin/env python3
"""Generate the printed parts, check that they fit and export them.

    python3 tools/build_mech.py             # parts, checks, STL/STEP, pictures
    python3 tools/build_mech.py --no-render # skip the pictures (no VTK needed)

Needs cadquery-ocp; the pictures need vtk and matplotlib (see tools/requirements-mech.txt).

The checks against the OpenScan base and imaging unit only run when a checkout of the OpenScan
design is present: run tools/fetch_openscan.py once. Without it the script still builds everything
and says which checks were skipped.

Output
    mechanical/print/*.stl          ready to slice, already in the printing position
    mechanical/step/*.step          the same parts and the assembly, for CAD
    mechanical/polarizer-foil-template.pdf   1:1 cutting template for the polarizer sheet
    docs/mechanical/*.png, checks.txt
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mech import cad, enclosure, openscan, polarizer, reference  # noqa: E402
from mech import layout as L  # noqa: E402

OUT = ROOT / "mechanical"
DOCS = ROOT / "docs/mechanical"

DARK = (0.16, 0.16, 0.18)
COVER = (0.85, 0.50, 0.12)
MASK = (0.45, 0.45, 0.50)
BASE = (0.36, 0.38, 0.42)
BOARD = (0.08, 0.42, 0.20)

M3_HEAD_R = 3.0             # cap head 5.5 mm plus play
MIN_WALL_GAP = 0.3          # smallest gap accepted between a connector and the cover


class Report:
    def __init__(self):
        self.lines = []
        self.failed = False

    def check(self, ok, text):
        self.lines.append(f"[{'ok' if ok else 'FAIL'}] {text}")
        self.failed |= not ok

    def note(self, text):
        self.lines.append(f"[--] {text}")

    def section(self, text):
        self.lines.append("")
        self.lines.append(text)

    def text(self):
        return "\n".join(self.lines).strip() + "\n"


# ---- parts in their printing position -----------------------------------------------------------------

def print_position_cover(shape):
    """Roof on the bed."""
    return cad.move(cad.rotate(shape, (1, 0, 0), 180.0), 0.0, 0.0, L.Z_ROOF_OUT)


def print_position_mask(shape):
    """Front face on the bed."""
    return cad.move(shape, 0.0, 0.0, -polarizer.PLATE_FRONT)


# ---- checks ---------------------------------------------------------------------------------------------

def check_solid(rep, name, shape):
    rep.check(cad.valid(shape) and cad.solids(shape) == 1,
              f"{name}: one valid solid, {cad.volume(shape) / 1000:.1f} cm3")


def check_enclosure(rep, trays, cover):
    rep.section("Electronics enclosure against the Raspberry Pi 4 and the Scanner HAT")
    pi = reference.pi4()
    hat = reference.hat()
    others = reference.riser() + reference.standoffs() + reference.fan()
    for variant, tray in trays.items():
        rep.check(cad.interference(tray, cover) < 1e-3, f"base cover {variant} and electronics cover do not overlap")
        hits = [n for n, s, _ in pi + others if cad.interference(s, tray) > 1e-3]
        hits += ["hat"] if cad.interference(hat, tray) > 1e-3 else []
        rep.check(not hits, f"base cover {variant} clear of Pi, riser, standoffs, HAT and fan" +
                  (f": hits {', '.join(hits)}" if hits else ""))
    hits = [n for n, s, _ in pi + others if cad.interference(s, cover) > 1e-3]
    hits += ["hat"] if cad.interference(hat, cover) > 1e-3 else []
    rep.check(not hits, "electronics cover clear of Pi, riser, standoffs, HAT and fan" +
              (f": hits {', '.join(hits)}" if hits else ""))
    fan = reference.fan()[0][1]
    rep.check(cad.interference(fan, hat) < 1e-3, f"fan clear of the HAT parts, gap {cad.distance(fan, hat):.1f} mm")

    by_name = {n: s for n, s, _ in pi}
    for name in ("pi-ethernet", "pi-usb-a", "pi-usb-b", "pi-usb-c", "pi-hdmi0", "pi-hdmi1", "pi-audio"):
        gap = cad.distance(by_name[name], cover)
        rep.check(gap >= MIN_WALL_GAP, f"{name}: {gap:.2f} mm to the cover")
    gap = cad.distance(hat, cover)
    rep.check(gap >= MIN_WALL_GAP, f"HAT (DC jack and board edge): {gap:.2f} mm to the cover")
    rep.note(f"stack height used: {L.STACK:.1f} mm between the boards; cover is {L.Z_ROOF_OUT - L.PLATE_T:.1f} mm "
             f"proud of the base")

    # the three screws that hold the cover must not be buried, and neither must the base screws
    for variant, tray in trays.items():
        heads = [cad.cyl(x, y, L.PLATE_T, L.PLATE_T + 30.0, M3_HEAD_R) for x, y in L.OPENSCAN[variant]["screws"]]
        blocked = [i + 1 for i, h in enumerate(heads)
                   if cad.interference(h, tray) > 1e-3 or cad.interference(h, cover) > 1e-3]
        rep.check(not blocked, f"base cover {variant}: all three base screws reachable with the electronics mounted" +
                  (f" (blocked: {blocked})" if blocked else ""))
    heads = [cad.cyl(x, y, L.TRAY_WALL_Z + L.EAR_T, L.Z_ROOF_OUT + 5.0, M3_HEAD_R) for x, y in L.EARS]
    rep.check(all(cad.interference(h, cover) < 1e-3 for h in heads), "cover screws reachable with a straight driver")


def check_base(rep, trays, cover):
    rep.section("Against the OpenScan base (STEP files of V2.4)")
    if not openscan.available():
        rep.note("skipped: no OpenScan-Design checkout (run tools/fetch_openscan.py)")
        return
    for variant, tray in trays.items():
        base = openscan.base(variant)
        theirs = openscan.original_base_cover(variant)
        rep.check(cad.interference(tray, base) < 1e-3 and cad.interference(cover, base) < 1e-3,
                  f"{variant}: base cover and electronics cover do not cut into the base")
        # Our plate must cover what OpenScan's cover covers and keep the same play to the rim of the base.
        slab = cad.box(-300, -50, 0.3, 300, 400, L.PLATE_T)
        plate = outline_solid(variant)
        outside = cad.volume(cad.cut(cad.common(theirs, slab), plate)) / (L.PLATE_T - 0.3)
        gap_ours = cad.distance(cad.common(tray, slab), base)
        gap_theirs = cad.distance(cad.common(theirs, slab), base)
        rep.check(outside < 1.0 and gap_ours > 0.05,
                  f"{variant}: plate follows the outline of OpenScan's base cover (area of theirs outside ours "
                  f"{outside:.2f} mm2); play to the rim of the base {gap_ours:.2f} mm, OpenScan's cover {gap_theirs:.2f} mm")
        for i, (x, y) in enumerate(L.OPENSCAN[variant]["screws"]):
            hole = cad.volume(cad.common(base, cad.cyl(x, y, -4.0, -0.2, 1.5)))
            tab = cad.volume(cad.common(base, cad.cyl(x, y, -4.0, -0.2, 3.2)))
            rep.check(hole < 1e-3 and tab > 20.0, f"{variant}: screw {i + 1} at ({x}, {y}) is over an insert hole of the base")


def outline_solid(variant):
    spec = L.OPENSCAN[variant]
    return cad.profile(spec["outline"][0], *spec["outline"][1:], z0=0.0, z1=L.PLATE_T)


def led_positions():
    """{reference: (x, y)} of the ring-light LEDs in the imaging-unit frame, read from the board file."""
    text = (ROOT / "hardware/ring-light/ring-light.kicad_pcb").read_text()
    found = {}
    for block in text.split('(footprint "')[1:]:
        ref = re.search(r'\(property "Reference" "(D\d+)"', block)
        at = re.search(r'\(at ([-\d.]+) ([-\d.]+)', block)
        if ref and at and block.startswith("scanner:LED"):
            found[ref.group(1)] = (float(at.group(1)), float(at.group(2)))
    cx = sum(p[0] for p in found.values()) / len(found)
    cy = sum(p[1] for p in found.values()) / len(found)
    # board: x right, y down, seen from the LED side; imaging unit: seen from behind the LEDs, y up
    return {ref: (-(x - cx), -(y - cy)) for ref, (x, y) in found.items()}


def check_mask(rep, mask):
    rep.section("Light polarizer mask against the ring light and the OpenScan imaging unit")
    leds = led_positions()
    group_a = {f"D{i}" for i in range(1, 7)}        # strings 1 and 2, see hardware/ring-light
    rep.check(len(leds) == 12, f"{len(leds)} LEDs found on the ring-light board")
    wrong = []
    for ref, (x, y) in sorted(leds.items()):
        ang = math.degrees(math.atan2(y, x)) % 360.0
        expected = polarizer.GROUP_A if ref in group_a else polarizer.GROUP_B
        near = min(abs((ang - a + 180.0) % 360.0 - 180.0) for a in expected)
        if near > 0.01 or abs(math.hypot(x, y) - polarizer.LED_RADIUS) > 0.01:
            wrong.append(ref)
    rep.check(not wrong, "group A LEDs (D1-D6) are under the round cells, group B (D7-D12) under the square cells" +
              (f": wrong {wrong}" if wrong else ""))
    ring = reference.ring_in_imaging_unit()
    rep.check(cad.interference(mask, ring) < 1e-3,
              f"mask clear of the ring-light board, gap {cad.distance(mask, ring):.2f} mm")
    if not openscan.available():
        rep.note("OpenScan imaging unit: skipped, no OpenScan-Design checkout (run tools/fetch_openscan.py)")
        return
    for name in ("1-IU-Cover", "2-cam-mount-slide-in", "3-IU-frame", "6-Polarizer-Hood"):
        rep.check(cad.interference(mask, openscan.imaging_unit(name)) < 1e-3, f"mask clear of OpenScan part {name}")
    camera = openscan.imaging_unit("4-camera-polarizer-opaque")
    for turn in (0.0, 90.0):
        rep.check(cad.interference(mask, cad.rotate(camera, (0, 0, 1), turn)) < 1e-3,
                  f"camera polarizer (OpenScan part 4) fits when turned {turn:.0f} degrees")
    rep.note("the camera polarizer goes in at 0/90/180/270 degrees only; at 45 degrees its square body meets the cell walls")
    frame = openscan.imaging_unit("3-IU-frame")
    b, d = polarizer.BOSS
    seats = [cad.volume(cad.common(frame, cad.cyl(sx * b, sy * b, polarizer.PLATE_BACK, polarizer.BOSS_BACK, d / 2 + 0.6)))
             for sx in (-1, 1) for sy in (-1, 1)]
    rep.check(all(s > 0.5 for s in seats), "the four plugs sit in the screw counterbores of the imaging-unit frame")


# ---- output -----------------------------------------------------------------------------------------------

def foil_template_pdf(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    mm = 1 / 25.4
    fig = plt.figure(figsize=(210 * mm, 297 * mm))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-105, 105)
    ax.set_ylim(-148.5, 148.5)
    ax.set_aspect("equal")
    ax.axis("off")

    # drawn from the model itself, mirrored: the sheet is seen here from the front, the model from behind
    for line in cad.section_polylines(polarizer.foil_template(), 0.1):
        ax.plot([-x for x, _ in line], [60 + y for _, y in line], "k", lw=0.6)
    ax.add_patch(Rectangle((-10, -40), 20, 12, fill=False, lw=0.6))
    ax.plot([-25, 25], [-80, -80], "k", lw=0.8)
    for x in (-25, 25):
        ax.plot([x, x], [-82, -78], "k", lw=0.8)
    ax.text(0, -86, "50 mm - measure this line after printing; print at 100 %, no scaling", ha="center", fontsize=8)
    ax.text(0, 100, "Polarizer sheet for the light polarizer mask, seen from the front (scene side)", ha="center",
            fontsize=9)
    ax.text(0, 95, "Cut the outline, the octagon and the six squares. Keep the edges parallel to the edges of the sheet.",
            ha="center", fontsize=8)
    ax.text(0, -46, "20 x 12 mm piece for the camera polarizer (OpenScan part 4), cut parallel to the same edges",
            ha="center", fontsize=8)
    fig.savefig(path, metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-render", action="store_true")
    args = ap.parse_args()

    trays = {v: enclosure.base_cover(v) for v in ("mini", "midi")}
    cover = enclosure.electronics_cover()
    mask = polarizer.mask()

    rep = Report()
    rep.section("Printed parts")
    for variant, tray in trays.items():
        check_solid(rep, f"base-cover-{variant}", tray)
    check_solid(rep, "electronics-cover", cover)
    check_solid(rep, "light-polarizer-mask", mask)
    check_enclosure(rep, trays, cover)
    check_base(rep, trays, cover)
    check_mask(rep, mask)

    printed = {f"base-cover-{v}": (t, DARK) for v, t in trays.items()}
    printed["electronics-cover"] = (print_position_cover(cover), DARK)
    printed["light-polarizer-mask"] = (print_position_mask(mask), DARK)
    rep.section("Size on the print bed (x, y, z in mm)")
    for name, (shape, colour) in printed.items():
        cad.write_stl(OUT / "print" / f"{name}.stl", shape)
        cad.write_step(OUT / "step" / f"{name}.step", [(name, shape, colour)])
        b = cad.bbox(shape)
        rep.note(f"{name}: {b[3] - b[0]:.1f} x {b[4] - b[1]:.1f} x {b[5] - b[2]:.1f}")

    for variant, tray in trays.items():
        assembly = [(f"base-cover-{variant}", tray, DARK), ("electronics-cover", cover, COVER)]
        assembly += reference.pi4() + reference.riser() + reference.standoffs() + reference.fan()
        assembly += reference.hat_envelope()     # the full board model is fab/scanner-hat/scanner-hat.step
        cad.write_step(OUT / "step" / f"electronics-assembly-{variant}.step", assembly)
    foil_template_pdf(OUT / "polarizer-foil-template.pdf")

    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "checks.txt").write_text(rep.text())
    print(rep.text())

    if not args.no_render:
        pictures(trays, cover, mask)
    if rep.failed:
        raise SystemExit("mechanical checks FAILED")


def pictures(trays, cover, mask):
    from mech import render

    tray = trays["mini"]
    DARK = (0.30, 0.30, 0.34)       # lighter than the real parts, so that the shapes can be seen
    stack = [(s, c) for _, s, c in reference.pi4() + reference.riser() + reference.standoffs()]
    stack.append((reference.hat(), BOARD))
    up = (0, 1, 0)
    render.render([(tray, DARK)], DOCS / "base-cover-mini.png", view=(-0.5, 0.5, 0.8), up=up)
    render.render([(trays["midi"], DARK)], DOCS / "base-cover-midi.png", view=(-0.5, 0.5, 0.8), up=up)
    render.render([(tray, DARK)] + stack, DOCS / "electronics-open.png", view=(-0.5, 0.5, 0.8), up=up)
    render.render([(tray, DARK)] + stack, DOCS / "electronics-open-right.png", view=(0.6, 0.5, 0.7), up=up)
    render.render([(tray, DARK), (cover, COVER)], DOCS / "electronics-closed-left.png", view=(-0.6, 0.45, 0.7), up=up)
    render.render([(tray, DARK), (cover, COVER)], DOCS / "electronics-closed-right.png", view=(0.7, 0.4, 0.7), up=up)
    fan = [(s, c) for _, s, c in reference.fan()]
    render.render([(tray, DARK), (cover, COVER, 0.35)] + stack + fan, DOCS / "electronics-xray.png",
                  view=(-0.6, 0.45, 0.7), up=up)
    render.render([(print_position_cover(cover), COVER)], DOCS / "electronics-cover-inside.png", view=(0.5, -0.6, 0.7))
    render.render([(print_position_mask(mask), MASK)], DOCS / "polarizer-mask-back.png", view=(0.4, -0.6, 0.7))
    render.render([(mask, MASK)], DOCS / "polarizer-mask-front.png", view=(0, 0, -1), up=up, size=(1000, 1000))
    if openscan.available():
        for variant in ("mini", "midi"):
            render.render([(openscan.base(variant), BASE), (trays[variant], DARK), (cover, COVER)],
                          DOCS / f"scanner-base-{variant}.png", view=(-0.5, 0.4, 0.8), up=up)
        ring = reference.ring_in_imaging_unit()
        frame = openscan.imaging_unit("3-IU-frame")
        camera = openscan.imaging_unit("4-camera-polarizer-opaque")
        render.render([(frame, BASE), (ring, BOARD), (mask, MASK), (camera, (0.6, 0.2, 0.2))],
                      DOCS / "polarizer-mask-on-imaging-unit.png", view=(0.4, -0.5, -0.8), up=up)


if __name__ == "__main__":
    main()
