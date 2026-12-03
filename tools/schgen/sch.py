"""Tiny KiCad 9 schematic writer.

Parts are placed at explicit coordinates and wired pin to pin; nets that leave
a block are joined by labels. Coordinates are millimetres on the 1.27 mm grid.
"""

from __future__ import annotations

import uuid as _uuid
from dataclasses import dataclass, field

from .sexpr import Sym, dumps, find, find_all
from .symlib import load_symbol, symbol_pins, symbol_property, unit_count

NS = _uuid.UUID("6f1f9d0e-7b3a-4a52-9a54-3d2f5c0f7e11")

FONT = [Sym("font"), [Sym("size"), 1.27, 1.27]]


def uid(*key) -> str:
    return str(_uuid.uuid5(NS, "/".join(str(k) for k in key)))


def r2(v: float) -> float:
    return round(v + 0.0, 4)


def _xf(rot: int, mirror: str | None, x: float, y: float) -> tuple[float, float]:
    """Library coordinates (Y up) to sheet offsets (Y down)."""
    x, y = x, -y
    for _ in range((rot // 90) % 4):
        x, y = y, -x
    if mirror == "x":
        y = -y
    elif mirror == "y":
        x = -x
    return x, y


@dataclass
class Project:
    name: str
    root_uuid: str
    title: str
    rev: str
    date: str
    company: str = ""
    custom_lib: str = "scanner"
    pwr_count: int = 0
    custom_symbols: dict = field(default_factory=dict)

    def next_pwr(self) -> str:
        self.pwr_count += 1
        return f"#PWR{self.pwr_count:03d}"


class Part:
    def __init__(self, sch, lib_id, sym, ref, x, y, rot, mirror, unit):
        self.sch = sch
        self.lib_id = lib_id
        self.sym = sym
        self.ref = ref
        self.x, self.y, self.rot, self.mirror, self.unit = x, y, rot, mirror, unit
        self.pins = [p for p in symbol_pins(sym) if p.unit in (0, unit)]

    def _find(self, key):
        key = str(key)
        hits = [p for p in self.pins if p.number == key]
        if not hits:
            hits = [p for p in self.pins if p.name == key and not p.hidden]
        if len(hits) != 1:
            raise KeyError(f"{self.ref}: pin {key!r} matches {len(hits)} pins")
        return hits[0]

    def pin(self, key) -> tuple[float, float]:
        p = self._find(key)
        dx, dy = _xf(self.rot, self.mirror, p.x, p.y)
        return r2(self.x + dx), r2(self.y + dy)

    def out(self, key) -> tuple[int, int]:
        """Unit vector pointing away from the symbol body at this pin."""
        import math

        p = self._find(key)
        a = math.radians(p.angle + 180)
        dx, dy = _xf(self.rot, self.mirror, math.cos(a), math.sin(a))
        return round(dx), round(dy)

    def bbox(self):
        pts = [self.pin(p.number) for p in self.pins if not p.hidden]
        xs = [p[0] for p in pts] or [self.x]
        ys = [p[1] for p in pts] or [self.y]
        return min(xs), min(ys), max(xs), max(ys)


class Schematic:
    def __init__(self, project: Project, filename: str, sheet_title: str, page: int,
                 paper: str = "A3", sheet_uuid: str | None = None):
        self.project = project
        self.filename = filename
        self.sheet_title = sheet_title
        self.page = page
        self.paper = paper
        self.is_root = sheet_uuid is None
        self.uuid = project.root_uuid if self.is_root else uid(project.name, "file", filename)
        self.path = f"/{project.root_uuid}" if self.is_root else f"/{project.root_uuid}/{sheet_uuid}"
        self.lib_symbols: dict[str, list] = {}
        self.items: list = []
        self.sheets: list = []
        self._n = 0
        self._wires: set = set()
        self._wire_list: list = []
        self._junctions: set = set()
        self._parts: list = []

    # ---- helpers -------------------------------------------------------
    def _uid(self, kind: str) -> str:
        self._n += 1
        return uid(self.project.name, self.filename, kind, self._n)

    def _lib(self, lib_id: str, base: tuple[str, str] | None, props: dict | None):
        if lib_id not in self.lib_symbols:
            lib, name = lib_id.split(":")
            if base is not None:
                sym = load_symbol(base[0], base[1], rename=name, props=props)
                self.project.custom_symbols[name] = sym
            else:
                sym = load_symbol(lib, name)
            import copy

            emb = copy.deepcopy(sym)
            emb[1] = lib_id
            self.lib_symbols[lib_id] = emb
        return self.lib_symbols[lib_id]

    @staticmethod
    def _pt(p):
        return (r2(p[0]), r2(p[1]))

    # ---- symbols -------------------------------------------------------
    def part(self, lib_id, ref, value, x, y, rot=0, mirror=None, unit=1, footprint=None,
             fields=None, base=None, base_props=None, ref_at=None, val_at=None,
             hide_value=False, hide_ref=False, dnp=False, in_bom=True, on_board=True):
        emb = self._lib(lib_id, base, base_props)
        # embedded copy uses the full lib_id as name; pins are read from a clean copy
        import copy

        clean = copy.deepcopy(emb)
        name = lib_id.split(":")[1]
        clean[1] = name
        for sub in find_all(clean, "symbol"):
            sub[1] = name + sub[1][len(name):] if sub[1].startswith(name) else sub[1]
        part = Part(self, lib_id, clean, ref, x, y, rot, mirror, unit)
        if footprint is None:
            footprint = symbol_property(emb, "Footprint") or ""
        datasheet = symbol_property(emb, "Datasheet") or ""
        desc = symbol_property(emb, "Description") or ""
        fields = dict(fields or {})
        if "Datasheet" in fields:
            datasheet = fields.pop("Datasheet")
        if "Description" in fields:
            desc = fields.pop("Description")

        x0, y0, x1, y1 = part.bbox()
        npins = len([p for p in part.pins if not p.hidden])
        plain = rot == 0 and mirror is None
        if ref_at is None or val_at is None:
            if npins == 2 and abs(x1 - x0) < 0.01:  # vertical two-pin part
                d_ref, d_val = (2.54, -1.27), (2.54, 1.27)
                just = "left"
            elif npins == 2 and abs(y1 - y0) < 0.01:  # horizontal two-pin part
                d_ref, d_val = (0, -2.54), (0, 2.54)
                just = None
            else:
                d_ref = (x0 - x + 2.54, y0 - y - 2.54)
                d_val = (x0 - x + 2.54, y1 - y + 2.54)
                just = "left"
            ref_at = ref_at or d_ref
            val_at = val_at or d_val
        else:
            just = "left"
        if len(ref_at) == 3:
            ref_just = ref_at[2]
            ref_at = ref_at[:2]
        else:
            ref_just = just
        if len(val_at) == 3:
            val_just = val_at[2]
            val_at = val_at[:2]
        else:
            val_just = just
        fang = 90 if rot in (90, 270) else 0

        def flip(j):
            if j is None or j == "center":
                return None
            # KiCad transforms field justification with the symbol
            flipped = (rot in (90, 180)) != (mirror == "y")
            if flipped:
                j = {"left": "right", "right": "left"}[j]
            return j

        def prop(key, val, at, hide=False, j=None):
            eff = [Sym("effects"), list(FONT)]
            j = flip(j)
            if j:
                eff.append([Sym("justify"), Sym(j)])
            if hide:
                eff.append([Sym("hide"), Sym("yes")])
            return [Sym("property"), key, val, [Sym("at"), r2(x + at[0]), r2(y + at[1]), fang], eff]

        node = [
            Sym("symbol"),
            [Sym("lib_id"), lib_id],
            [Sym("at"), r2(x), r2(y), rot],
        ]
        if mirror:
            node.append([Sym("mirror"), Sym(mirror)])
        node += [
            [Sym("unit"), unit],
            [Sym("exclude_from_sim"), Sym("no")],
            [Sym("in_bom"), Sym("yes" if in_bom else "no")],
            [Sym("on_board"), Sym("yes" if on_board else "no")],
            [Sym("dnp"), Sym("yes" if dnp else "no")],
            [Sym("uuid"), uid(self.project.name, "sym", ref, unit)],
            prop("Reference", ref, ref_at, hide=hide_ref or ref.startswith("#"), j=ref_just),
            prop("Value", value, val_at, hide=hide_value, j=val_just),
            prop("Footprint", footprint, (0, 0), hide=True),
            prop("Datasheet", datasheet, (0, 0), hide=True),
            prop("Description", desc, (0, 0), hide=True),
        ]
        for key, val in fields.items():
            node.append(prop(key, val, (0, 0), hide=True))
        for p in part.pins:
            node.append([Sym("pin"), p.number, [Sym("uuid"), uid(self.project.name, "pin", ref, unit, p.number)]])
        node.append(
            [Sym("instances"),
             [Sym("project"), self.project.name,
              [Sym("path"), self.path, [Sym("reference"), ref], [Sym("unit"), unit]]]]
        )
        self.items.append(node)
        self._parts.append(part)
        return part

    def power(self, net, at, direction=None):
        """Power symbol at a point; `direction` is where the symbol points."""
        x, y = self._pt(at)
        up = net != "GND"
        if direction is None:
            direction = (0, -1) if up else (0, 1)
        d = tuple(direction)
        if up:
            rot = {(0, -1): 0, (-1, 0): 90, (0, 1): 180, (1, 0): 270}[d]
        else:
            rot = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270}[d]
        off = 3.81 if d[0] == 0 else 2.54 + 0.5 * len(net)
        # field offsets are given in sheet space; text stays centred
        vx, vy = d[0] * off, d[1] * off
        return self.part(f"power:{net}", self.project.next_pwr(), net, x, y, rot=rot,
                         ref_at=(0, 0, "center"), val_at=(vx, vy, "center"), hide_ref=True)

    def flag(self, at, direction=(0, -1)):
        x, y = self._pt(at)
        rot = {(0, -1): 0, (-1, 0): 90, (0, 1): 180, (1, 0): 270}[tuple(direction)]
        return self.part("power:PWR_FLAG", self.project.next_pwr().replace("PWR", "FLG"), "PWR_FLAG",
                         x, y, rot=rot, ref_at=(0, 0, "center"),
                         val_at=(direction[0] * 6.5, direction[1] * 4.5, "center"), hide_ref=True)

    # ---- wiring --------------------------------------------------------
    def wire(self, *pts):
        pts = [self._pt(p) for p in pts]
        for a, b in zip(pts, pts[1:]):
            if a == b:
                continue
            if a[0] != b[0] and a[1] != b[1]:
                raise ValueError(f"{self.filename}: diagonal wire {a} -> {b}")
            key = (min(a, b), max(a, b))
            if key in self._wires:
                continue
            self._wires.add(key)
            self._wire_list.append(key)

    def conn(self, a, b, mode="hv"):
        """Wire between two points with one corner (hv: horizontal first)."""
        a, b = self._pt(a), self._pt(b)
        if a[0] == b[0] or a[1] == b[1]:
            self.wire(a, b)
        elif mode == "hv":
            self.wire(a, (b[0], a[1]), b)
        else:
            self.wire(a, (a[0], b[1]), b)

    def junction(self, at):
        x, y = self._pt(at)
        if (x, y) in self._junctions:
            return
        self._junctions.add((x, y))
        self.items.append(
            [Sym("junction"), [Sym("at"), x, y], [Sym("diameter"), 0], [Sym("color"), 0, 0, 0, 0],
             [Sym("uuid"), self._uid("junction")]]
        )

    def nc(self, at):
        x, y = self._pt(at)
        self.items.append([Sym("no_connect"), [Sym("at"), x, y], [Sym("uuid"), self._uid("nc")]])

    def label(self, name, at, direction=(1, 0), glob=False):
        """Label whose text runs in `direction` away from the anchor."""
        x, y = self._pt(at)
        d = tuple(direction)
        ang = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[d]
        hj = "left" if d in ((1, 0), (0, -1)) else "right"
        if glob:
            self.items.append(
                [Sym("global_label"), name, [Sym("shape"), Sym("passive")], [Sym("at"), x, y, ang],
                 [Sym("effects"), list(FONT), [Sym("justify"), Sym(hj)]],
                 [Sym("uuid"), self._uid("glabel")],
                 [Sym("property"), "Intersheetrefs", "${INTERSHEET_REFS}", [Sym("at"), x, y, 0],
                  [Sym("effects"), list(FONT), [Sym("hide"), Sym("yes")]]]]
            )
        else:
            self.items.append(
                [Sym("label"), name, [Sym("at"), x, y, ang],
                 [Sym("effects"), list(FONT), [Sym("justify"), Sym(hj), Sym("bottom")]],
                 [Sym("uuid"), self._uid("label")]]
            )

    def stub(self, at, direction, length=2.54):
        x, y = self._pt(at)
        end = (r2(x + direction[0] * length), r2(y + direction[1] * length))
        self.wire((x, y), end)
        return end

    def lab(self, name, part, pin, length=2.54, glob=False):
        """Stub out of a pin ending in a label."""
        d = part.out(pin)
        end = self.stub(part.pin(pin), d, length)
        self.label(name, end, d, glob=glob)
        return end

    def glab(self, name, part, pin, length=2.54):
        return self.lab(name, part, pin, length, glob=True)

    def pwr(self, net, part, pin, length=2.54):
        """Stub out of a pin ending in a power symbol."""
        d = part.out(pin)
        end = self.stub(part.pin(pin), d, length) if length else part.pin(pin)
        self.power(net, end, d)
        return end

    # ---- graphics ------------------------------------------------------
    def text(self, s, at, size=1.27, bold=False):
        font = [Sym("font"), [Sym("size"), size, size]]
        if bold:
            font.append([Sym("bold"), Sym("yes")])
        self.items.append(
            [Sym("text"), s, [Sym("exclude_from_sim"), Sym("no")], [Sym("at"), r2(at[0]), r2(at[1]), 0],
             [Sym("effects"), font, [Sym("justify"), Sym("left"), Sym("top")]],
             [Sym("uuid"), self._uid("text")]]
        )

    def box(self, x0, y0, x1, y1, title=None):
        self.items.append(
            [Sym("rectangle"), [Sym("start"), r2(x0), r2(y0)], [Sym("end"), r2(x1), r2(y1)],
             [Sym("stroke"), [Sym("width"), 0.2], [Sym("type"), Sym("dash")]],
             [Sym("fill"), [Sym("type"), Sym("none")]],
             [Sym("uuid"), self._uid("rect")]]
        )
        if title:
            self.text(title, (x0 + 1.27, y0 + 1.27), size=2.0, bold=True)

    def sheet(self, name, filename, x, y, w, h, page):
        sid = uid(self.project.name, "sheet", filename)
        self.items.append(
            [Sym("sheet"), [Sym("at"), r2(x), r2(y)], [Sym("size"), r2(w), r2(h)],
             [Sym("exclude_from_sim"), Sym("no")], [Sym("in_bom"), Sym("yes")],
             [Sym("on_board"), Sym("yes")], [Sym("dnp"), Sym("no")],
             [Sym("stroke"), [Sym("width"), 0.1524], [Sym("type"), Sym("solid")]],
             [Sym("fill"), [Sym("color"), 255, 255, 194, 1.0]],
             [Sym("uuid"), sid],
             [Sym("property"), "Sheetname", name, [Sym("at"), r2(x), r2(y - 0.7), 0],
              [Sym("effects"), [Sym("font"), [Sym("size"), 1.6, 1.6], [Sym("bold"), Sym("yes")]],
               [Sym("justify"), Sym("left"), Sym("bottom")]]],
             [Sym("property"), "Sheetfile", filename, [Sym("at"), r2(x), r2(y + h + 0.7), 0],
              [Sym("effects"), list(FONT), [Sym("justify"), Sym("left"), Sym("top")]]],
             [Sym("instances"),
              [Sym("project"), self.project.name,
               [Sym("path"), f"/{self.project.root_uuid}", [Sym("page"), str(page)]]]]]
        )
        return sid

    # ---- output --------------------------------------------------------
    @staticmethod
    def _inside(pt, a, b):
        """True if `pt` lies strictly between the ends of the segment a-b."""
        if a[0] == b[0] == pt[0]:
            return a[1] < pt[1] < b[1]
        if a[1] == b[1] == pt[1]:
            return a[0] < pt[0] < b[0]
        return False

    def _wire_items(self):
        """Split wires at junctions and reject T-joints that have no junction."""
        segs = []
        for a, b in self._wire_list:
            cuts = sorted(j for j in self._junctions if self._inside(j, a, b))
            pts = [a] + cuts + [b]
            segs += list(zip(pts, pts[1:]))
        ends = {p for seg in segs for p in seg}
        ends |= {part.pin(p.number) for part in self._parts for p in part.pins}
        for a, b in segs:
            for pt in ends:
                if self._inside(pt, a, b):
                    raise ValueError(f"{self.filename}: wire end or pin at {pt[0] / 2.54:g}, {pt[1] / 2.54:g} "
                                     f"touches the wire {a} - {b} without a junction")
        out = []
        for i, (a, b) in enumerate(sorted(segs)):
            out.append(
                [Sym("wire"), [Sym("pts"), [Sym("xy"), a[0], a[1]], [Sym("xy"), b[0], b[1]]],
                 [Sym("stroke"), [Sym("width"), 0], [Sym("type"), Sym("default")]],
                 [Sym("uuid"), uid(self.project.name, self.filename, "wire", a, b)]]
            )
        return out

    def render(self) -> str:
        p = self.project
        root = [
            Sym("kicad_sch"),
            [Sym("version"), 20250114],
            [Sym("generator"), "eeschema"],
            [Sym("generator_version"), "9.0"],
            [Sym("uuid"), self.uuid],
            [Sym("paper"), self.paper],
            [Sym("title_block"),
             [Sym("title"), f"{p.title} - {self.sheet_title}"],
             [Sym("date"), p.date],
             [Sym("rev"), p.rev],
             [Sym("company"), p.company]],
            [Sym("lib_symbols")] + [self.lib_symbols[k] for k in sorted(self.lib_symbols)],
        ]
        root += self.items
        root += self._wire_items()
        if self.is_root:
            root.append([Sym("sheet_instances"), [Sym("path"), "/", [Sym("page"), "1"]]])
        root.append([Sym("embedded_fonts"), Sym("no")])
        return dumps(root) + "\n"


def render_symbol_lib(symbols: dict) -> str:
    root = [Sym("kicad_symbol_lib"), [Sym("version"), 20241209], [Sym("generator"), "kicad_symbol_editor"],
            [Sym("generator_version"), "9.0"]]
    for name in sorted(symbols):
        root.append(symbols[name])
    return dumps(root) + "\n"
