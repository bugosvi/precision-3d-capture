"""Grid-unit drawing helpers on top of `sch.Schematic`.

All coordinates here are in units of 2.54 mm (100 mil); halves are allowed.
"""

from __future__ import annotations

from .sch import Schematic

G = 2.54
DIRS = {"r": (1, 0), "l": (-1, 0), "u": (0, -1), "d": (0, 1)}

# footprints
R0603 = "Resistor_SMD:R_0603_1608Metric"
R0805 = "Resistor_SMD:R_0805_2012Metric"
R1206 = "Resistor_SMD:R_1206_3216Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1210 = "Capacitor_SMD:C_1210_3225Metric"


def mm(v: float) -> float:
    out = round(v * G, 4)
    if abs(out / 1.27 - round(out / 1.27)) > 1e-6:
        raise ValueError(f"{v} is off the 1.27 mm grid")
    return out


class GPart:
    """A placed part with pin positions in grid units."""

    def __init__(self, part):
        self.part = part
        self.ref = part.ref

    def p(self, pin):
        x, y = self.part.pin(pin)
        return (round(x / G, 4), round(y / G, 4))

    def out(self, pin):
        return self.part.out(pin)


class Draw:
    def __init__(self, sch: Schematic):
        self.s = sch

    # ---- parts ---------------------------------------------------------
    def part(self, lib_id, ref, value, x, y, rot=0, mirror=None, **kw):
        for key in ("ref_at", "val_at"):
            if key in kw and kw[key] is not None:
                v = kw[key]
                kw[key] = (v[0] * G, v[1] * G) + tuple(v[2:])
        return GPart(self.s.part(lib_id, ref, value, mm(x), mm(y), rot=rot, mirror=mirror, **kw))

    def two(self, lib_id, ref, value, p1, d, style="rc", **kw):
        """Two-pin part with pin 1 at `p1` and pin 2 three grid units along `d`."""
        dx, dy = DIRS[d]
        rot = {"rc": {"d": 0, "r": 90, "u": 180, "l": 270},
               "dio": {"r": 0, "u": 90, "l": 180, "d": 270}}[style][d]
        return self.part(lib_id, ref, value, p1[0] + 1.5 * dx, p1[1] + 1.5 * dy, rot=rot, **kw)

    def R(self, ref, value, p1, d, fp=R0603, **kw):
        return self.two("Device:R", ref, value, p1, d, footprint=fp, **kw)

    @staticmethod
    def _cap_text(d, kw):
        if d in ("l", "r"):  # the plates are taller than the default text offset
            kw.setdefault("ref_at", (0, -1.7, "center"))
            kw.setdefault("val_at", (0, 1.7, "center"))
        return kw

    def C(self, ref, value, p1, d, fp=C0603, **kw):
        return self.two("Device:C", ref, value, p1, d, footprint=fp, **self._cap_text(d, kw))

    def CP(self, ref, value, p1, d, fp, **kw):
        return self.two("Device:C_Polarized", ref, value, p1, d, footprint=fp, **self._cap_text(d, kw))

    def D(self, lib_id, ref, value, k, d, **kw):
        """Diode with cathode at `k`; `d` points from cathode to anode."""
        return self.two(lib_id, ref, value, k, d, style="dio", **kw)

    # ---- wiring --------------------------------------------------------
    @staticmethod
    def _mm(p):
        return (mm(p[0]), mm(p[1]))

    def wire(self, *pts):
        self.s.wire(*[self._mm(p) for p in pts])

    def dot(self, *pts):
        for p in pts:
            self.s.junction(self._mm(p))

    def nc(self, *pts):
        for p in pts:
            self.s.nc(self._mm(p))

    def label(self, name, at, d="r", glob=False):
        self.s.label(name, self._mm(at), DIRS[d], glob=glob)

    def glabel(self, name, at, d="r"):
        self.label(name, at, d, glob=True)

    def power(self, net, at, d=None):
        self.s.power(net, self._mm(at), DIRS[d] if d else None)

    def gnd(self, *pts):
        for p in pts:
            self.power("GND", p)

    def flag(self, at, d="u"):
        self.s.flag(self._mm(at), DIRS[d])

    def lab(self, name, part: GPart, pin, length=1, glob=False):
        self.s.lab(name, part.part, pin, length * G, glob=glob)

    def glab(self, name, part: GPart, pin, length=1):
        self.lab(name, part, pin, length, glob=True)

    def pwr(self, net, part: GPart, pin, length=1):
        self.s.pwr(net, part.part, pin, length * G)

    # ---- graphics ------------------------------------------------------
    def text(self, s, at, size=1.27, bold=False):
        self.s.text(s, (at[0] * G, at[1] * G), size=size, bold=bold)

    def box(self, x0, y0, x1, y1, title=None):
        self.s.box(x0 * G, y0 * G, x1 * G, y1 * G, title)
