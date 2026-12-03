"""Build KiCad 9 boards from code on top of the pcbnew Python API.

All coordinates are millimetres in a board-local frame (x to the right, y down, like the PCB editor);
`origin` is where that frame sits on the KiCad page.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path

import pcbnew

from schgen.sexpr import find_all, parse

FOOTPRINT_DIR = Path(os.environ.get("KICAD9_FOOTPRINT_DIR", "/usr/share/kicad/footprints"))
MM = pcbnew.FromMM
LAYERS = {
    "F.Cu": pcbnew.F_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu, "B.Cu": pcbnew.B_Cu,
    "F.SilkS": pcbnew.F_SilkS, "B.SilkS": pcbnew.B_SilkS, "F.Fab": pcbnew.F_Fab, "B.Fab": pcbnew.B_Fab,
    "F.Mask": pcbnew.F_Mask, "B.Mask": pcbnew.B_Mask, "F.Paste": pcbnew.F_Paste, "B.Paste": pcbnew.B_Paste,
    "F.CrtYd": pcbnew.F_CrtYd, "B.CrtYd": pcbnew.B_CrtYd, "Edge.Cuts": pcbnew.Edge_Cuts,
    "Dwgs.User": pcbnew.Dwgs_User, "Cmts.User": pcbnew.Cmts_User,
}


def _fields(node):
    return {c[0]: c[1] for c in node[1:] if isinstance(c, list) and len(c) > 1}


class Netlist:
    """The parts and nets of a KiCad s-expression netlist."""

    def __init__(self, path: Path):
        root = parse(Path(path).read_text())
        self.parts = {}
        for comp in find_all(find_all(root, "components")[0], "comp"):
            f = _fields(comp)
            sheet = _fields(find_all(comp, "sheetpath")[0])
            props = {}
            for prop in find_all(comp, "property"):
                pf = _fields(prop)
                props[pf["name"]] = pf.get("value", "")
            user = {}
            for group in find_all(comp, "fields"):
                for field in find_all(group, "field"):
                    name = _fields(field)["name"]
                    text = [c for c in field[1:] if isinstance(c, str)]
                    user[name] = text[0] if text else ""
            self.parts[f["ref"]] = {
                "value": f.get("value", ""),
                "footprint": f.get("footprint", ""),
                "path": sheet["tstamps"] + f["tstamps"],
                "sheetname": props.get("Sheetname", ""),
                "sheetfile": props.get("Sheetfile", ""),
                "fields": user,
                "props": props,
            }
        self.nets = {}
        for net in find_all(find_all(root, "nets")[0], "net"):
            name = _fields(net)["name"]
            self.nets[name] = [_fields(node) for node in find_all(net, "node")]


class Pcb:
    def __init__(self, netlist: Path, layers: int = 2, thickness: float = 1.6, origin=(100.0, 100.0),
                 libraries: dict[str, Path] | None = None, models: dict[str, str] | None = None):
        """`libraries` maps project footprint libraries to folders, `models` footprint names to a 3D model path
        that replaces the one named in the footprint."""
        self.netlist = Netlist(netlist)
        self.origin = origin
        self.libraries = libraries or {}
        self.models = models or {}
        pcbnew.KIID.SeedGenerator(1)  # reproducible UUIDs, so that rebuilding does not change the file
        self.b = pcbnew.BOARD()
        self.b.SetCopperLayerCount(layers)
        ds = self.b.GetDesignSettings()
        ds.SetBoardThickness(MM(thickness))
        ds.SetAuxOrigin(self.pt(0, 0))
        ds.SetGridOrigin(self.pt(0, 0))
        self.fp: dict[str, pcbnew.FOOTPRINT] = {}
        self.placed: set[str] = set()
        self.nets: dict[str, pcbnew.NETINFO_ITEM] = {}
        self._add_parts()

    # ---- geometry ---------------------------------------------------------
    def pt(self, x, y):
        return pcbnew.VECTOR2I(MM(self.origin[0] + x), MM(self.origin[1] + y))

    def local(self, v):
        return (pcbnew.ToMM(v.x) - self.origin[0], pcbnew.ToMM(v.y) - self.origin[1])

    def layer(self, name):
        return LAYERS[name]

    # ---- parts ------------------------------------------------------------
    def _add_parts(self):
        for name in self.netlist.nets:
            net = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(net)
            self.nets[name] = net
        for ref, part in self.netlist.parts.items():
            lib, name = part["footprint"].split(":")
            folder = self.libraries.get(lib, FOOTPRINT_DIR / f"{lib}.pretty")
            fp = pcbnew.FootprintLoad(str(folder), name)
            if fp is None:
                raise ValueError(f"{ref}: footprint {part['footprint']} not found")
            fp.SetFPID(pcbnew.LIB_ID(lib, name))
            if name in self.models:
                if not len(fp.Models()):
                    fp.Add3DModel(pcbnew.FP_3DMODEL())
                fp.Models()[0].m_Filename = self.models[name]
            fp.SetReference(ref)
            fp.SetValue(part["value"])
            fp.SetPath(pcbnew.KIID_PATH(part["path"]))
            fp.SetSheetname(part["sheetname"])
            fp.SetSheetfile(part["sheetfile"])
            for key, text in part["fields"].items():
                if key in ("Footprint", "Datasheet", "Description"):
                    field = fp.GetFieldByName(key)
                    if field is not None:
                        field.SetText(text)
                else:
                    fp.SetField(key, text)
                    fp.GetFieldByName(key).SetVisible(False)
            if "exclude_from_bom" in part["props"]:
                fp.SetExcludedFromBOM(True)
            fp.SetPosition(self.pt(-50, -50))
            self.b.Add(fp)
            self.fp[ref] = fp
        for name, nodes in self.netlist.nets.items():
            for node in nodes:
                hit = False
                for pad in self.fp[node["ref"]].Pads():
                    if pad.GetNumber() == node["pin"]:
                        pad.SetNet(self.nets[name])
                        pad.SetPinFunction(node.get("pinfunction", ""))
                        pad.SetPinType(node.get("pintype", ""))
                        hit = True
                if not hit:
                    raise ValueError(f"{node['ref']}: no pad {node['pin']}")

    def place(self, ref, x, y, rot=0.0, side="F"):
        """Put a part at (x, y); `rot` is degrees counter-clockwise as seen from the part's own side."""
        fp = self.fp[ref]
        if ref in self.placed:
            raise ValueError(f"{ref} placed twice")
        fp.SetPosition(self.pt(x, y))
        if side == "B":
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(rot)
        self.placed.add(ref)
        return fp

    def pad(self, ref, number, index=0):
        """Centre of a pad in board coordinates."""
        pads = [p for p in self.fp[ref].Pads() if p.GetNumber() == str(number)]
        return self.local(pads[index].GetPosition())

    def pad_net(self, ref, number):
        return [p for p in self.fp[ref].Pads() if p.GetNumber() == str(number)][0].GetNetname()

    def check_all_placed(self):
        missing = sorted(set(self.fp) - self.placed)
        if missing:
            raise ValueError("not placed: " + " ".join(missing))

    def reference(self, ref, layer="F.Fab", at=None, size=0.8, rot=None, visible=True):
        """Move a reference designator to another layer and/or position (board coordinates)."""
        fp = self.fp[ref]
        field = fp.Reference()
        back = fp.GetLayer() == pcbnew.B_Cu
        name = layer.replace("F.", "B.") if back and layer.startswith("F.") else layer
        field.SetLayer(self.layer(name))
        field.SetVisible(visible)
        field.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
        field.SetTextThickness(MM(size * 0.15))
        if at is not None:
            field.SetPosition(self.pt(*at))
        if rot is not None:
            field.SetTextAngleDegrees(rot)
        return field

    # ---- drawings ---------------------------------------------------------
    def _shape(self, layer, width):
        s = pcbnew.PCB_SHAPE(self.b)
        s.SetLayer(self.layer(layer))
        s.SetWidth(MM(width))
        self.b.Add(s)
        return s

    def line(self, a, b, layer="Edge.Cuts", width=0.1):
        s = self._shape(layer, width)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(self.pt(*a))
        s.SetEnd(self.pt(*b))
        return s

    def arc(self, start, mid, end, layer="Edge.Cuts", width=0.1):
        s = self._shape(layer, width)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(self.pt(*start), self.pt(*mid), self.pt(*end))
        return s

    def circle(self, centre, radius, layer="Edge.Cuts", width=0.1, fill=False):
        s = self._shape(layer, width)
        s.SetShape(pcbnew.SHAPE_T_CIRCLE)
        s.SetCenter(self.pt(*centre))
        s.SetEnd(self.pt(centre[0] + radius, centre[1]))
        s.SetFilled(fill)
        return s

    def polygon(self, pts, layer, width=0.0, fill=True):
        s = self._shape(layer, width)
        s.SetShape(pcbnew.SHAPE_T_POLY)
        s.SetPolyPoints([self.pt(*p) for p in pts])
        s.SetFilled(fill)
        return s

    def rounded_rect(self, x0, y0, x1, y1, r, layer="Edge.Cuts", width=0.1):
        k = r * (1 - math.sqrt(0.5))
        self.line((x0 + r, y0), (x1 - r, y0), layer, width)
        self.line((x1, y0 + r), (x1, y1 - r), layer, width)
        self.line((x1 - r, y1), (x0 + r, y1), layer, width)
        self.line((x0, y1 - r), (x0, y0 + r), layer, width)
        self.arc((x0, y0 + r), (x0 + k, y0 + k), (x0 + r, y0), layer, width)
        self.arc((x1 - r, y0), (x1 - k, y0 + k), (x1, y0 + r), layer, width)
        self.arc((x1, y1 - r), (x1 - k, y1 - k), (x1 - r, y1), layer, width)
        self.arc((x0 + r, y1), (x0 + k, y1 - k), (x0, y1 - r), layer, width)

    def text(self, s, at, layer="F.SilkS", size=1.0, rot=0.0, thickness=None, justify="center", bold=False):
        t = pcbnew.PCB_TEXT(self.b)
        t.SetText(s)
        t.SetLayer(self.layer(layer))
        t.SetPosition(self.pt(*at))
        t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
        t.SetTextThickness(MM(thickness if thickness else size * (0.2 if bold else 0.15)))
        t.SetTextAngleDegrees(rot)
        t.SetHorizJustify({"left": pcbnew.GR_TEXT_H_ALIGN_LEFT, "center": pcbnew.GR_TEXT_H_ALIGN_CENTER,
                           "right": pcbnew.GR_TEXT_H_ALIGN_RIGHT}[justify])
        if layer.startswith("B."):
            t.SetMirrored(True)
        self.b.Add(t)
        return t

    # ---- copper -----------------------------------------------------------
    def net(self, name):
        if name not in self.nets:
            raise ValueError(f"unknown net {name}")
        return self.nets[name]

    def track(self, net, layer, pts, width, locked=False):
        lid = self.layer(layer)
        for a, b in zip(pts, pts[1:]):
            if math.dist(a, b) < 1e-6:
                continue
            t = pcbnew.PCB_TRACK(self.b)
            t.SetStart(self.pt(*a))
            t.SetEnd(self.pt(*b))
            t.SetWidth(MM(width))
            t.SetLayer(lid)
            t.SetNet(self.net(net))
            t.SetLocked(locked)
            self.b.Add(t)

    def arc_track(self, net, layer, centre, radius, a0, a1, width, locked=False):
        """Arc from angle a0 to a1 (degrees, measured from +x towards +y of the board frame)."""
        def at(a):
            return (centre[0] + radius * math.cos(math.radians(a)), centre[1] + radius * math.sin(math.radians(a)))

        t = pcbnew.PCB_ARC(self.b)
        t.SetStart(self.pt(*at(a0)))
        t.SetMid(self.pt(*at((a0 + a1) / 2)))
        t.SetEnd(self.pt(*at(a1)))
        t.SetWidth(MM(width))
        t.SetLayer(self.layer(layer))
        t.SetNet(self.net(net))
        t.SetLocked(locked)
        self.b.Add(t)
        return at(a0), at(a1)

    def via(self, net, at, size=0.6, drill=0.3, locked=False):
        v = pcbnew.PCB_VIA(self.b)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetPosition(self.pt(*at))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetWidth(pcbnew.F_Cu, MM(size))
        v.SetDrill(MM(drill))
        v.SetNet(self.net(net))
        v.SetLocked(locked)
        self.b.Add(v)
        return v

    def zone(self, net, layers, pts, priority=0, clearance=0.5, min_width=0.25, connect="solid",
             thermal_gap=0.4, thermal_width=0.4, name="", holes=(), islands="remove"):
        """Copper zone. `clearance` is the zone's own clearance to other nets; the larger of it and the
        net-class clearance applies (0.5 mm is what pcbnew uses when nothing is set)."""
        z = pcbnew.ZONE(self.b)
        if isinstance(layers, str):
            layers = [layers]
        ls = pcbnew.LSET()
        for name_ in layers:
            ls.AddLayer(self.layer(name_))
        z.SetLayerSet(ls)
        z.SetNet(self.net(net))
        outline = z.Outline()
        outline.NewOutline()
        for p in pts:
            v = self.pt(*p)
            outline.Append(v.x, v.y)
        for hole in holes:
            outline.NewHole()
            for p in hole:
                v = self.pt(*p)
                outline.Append(v.x, v.y, 0, outline.HoleCount(0) - 1)
        z.SetAssignedPriority(priority)
        z.SetLocalClearance(MM(clearance))
        z.SetMinThickness(MM(min_width))
        z.SetPadConnection({"solid": pcbnew.ZONE_CONNECTION_FULL, "thermal": pcbnew.ZONE_CONNECTION_THERMAL,
                            "tht_thermal": pcbnew.ZONE_CONNECTION_THT_THERMAL}[connect])
        z.SetThermalReliefGap(MM(thermal_gap))
        z.SetThermalReliefSpokeWidth(MM(thermal_width))
        z.SetIslandRemovalMode({"remove": pcbnew.ISLAND_REMOVAL_MODE_ALWAYS,
                                "keep": pcbnew.ISLAND_REMOVAL_MODE_NEVER}[islands])
        z.SetZoneName(name)
        z.SetBorderDisplayStyle(pcbnew.ZONE_BORDER_DISPLAY_STYLE_DIAGONAL_EDGE, MM(0.5), True)
        self.b.Add(z)
        return z

    def keepout(self, layers, pts, name="", tracks=True, vias=True, pour=True, pads=False, footprints=False):
        z = pcbnew.ZONE(self.b)
        if isinstance(layers, str):
            layers = [layers]
        ls = pcbnew.LSET()
        for name_ in layers:
            ls.AddLayer(self.layer(name_))
        z.SetIsRuleArea(True)
        z.SetLayerSet(ls)
        outline = z.Outline()
        outline.NewOutline()
        for p in pts:
            v = self.pt(*p)
            outline.Append(v.x, v.y)
        z.SetDoNotAllowTracks(tracks)
        z.SetDoNotAllowVias(vias)
        z.SetDoNotAllowCopperPour(pour)
        z.SetDoNotAllowPads(pads)
        z.SetDoNotAllowFootprints(footprints)
        z.SetZoneName(name)
        z.SetBorderDisplayStyle(pcbnew.ZONE_BORDER_DISPLAY_STYLE_DIAGONAL_EDGE, MM(0.5), True)
        self.b.Add(z)
        return z

    def solid_pads(self, ref, numbers=None):
        """Connect pads to their zones without thermal relief (high-current pins)."""
        for pad in self.fp[ref].Pads():
            if numbers is None or pad.GetNumber() in {str(n) for n in numbers}:
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)

    def stitch(self, net, points, size=0.6, drill=0.3, clearance=0.3):
        """Add a via at every point that keeps `clearance` to all pads, tracks, vias and keep-out areas.

        Pads and keep-outs are taken as their bounding boxes, which errs on the safe side."""
        reach = size / 2 + clearance
        boxes, segments, circles = [], [], []

        def box(bb):
            (x0, y0), (x1, y1) = self.local(bb.GetOrigin()), self.local(bb.GetEnd())
            boxes.append((x0 - reach, y0 - reach, x1 + reach, y1 + reach))

        for fp in self.b.GetFootprints():
            for pad in fp.Pads():
                box(pad.GetBoundingBox())
        for z in self.b.Zones():
            if z.GetIsRuleArea() and z.GetDoNotAllowVias():
                box(z.GetBoundingBox())
        for t in self.b.GetTracks():
            if isinstance(t, pcbnew.PCB_VIA):
                circles.append((*self.local(t.GetPosition()), pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2 + reach))
            else:
                segments.append((*self.local(t.GetStart()), *self.local(t.GetEnd()),
                                 pcbnew.ToMM(t.GetWidth()) / 2 + reach))

        def free(x, y):
            if any(x0 < x < x1 and y0 < y < y1 for x0, y0, x1, y1 in boxes):
                return False
            if any(math.hypot(x - cx, y - cy) < r for cx, cy, r in circles):
                return False
            for ax, ay, bx, by, r in segments:
                dx, dy = bx - ax, by - ay
                n = dx * dx + dy * dy
                k = 0.0 if n == 0 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / n))
                if math.hypot(x - ax - k * dx, y - ay - k * dy) < r:
                    return False
            return True

        added = 0
        for x, y in points:
            if free(x, y):
                self.via(net, (x, y), size, drill)
                circles.append((x, y, size / 2 + reach))
                added += 1
        return added

    def signature(self) -> str:
        """Hash of everything an autorouter sees: outline, parts with their nets, tracks, vias and zones."""
        def xy(v):
            return [round(c, 4) for c in self.local(v)]

        parts = sorted([fp.GetReference(), str(fp.GetFPID().GetUniStringLibId()), *xy(fp.GetPosition()),
                        round(fp.GetOrientationDegrees(), 3), fp.GetLayer(),
                        sorted([p.GetNumber(), p.GetNetname()] for p in fp.Pads())] for fp in self.b.GetFootprints())
        copper = sorted([t.GetClass(), t.GetNetname(), t.GetLayer(), *xy(t.GetStart()), *xy(t.GetEnd()),
                         t.GetWidth(pcbnew.F_Cu) if isinstance(t, pcbnew.PCB_VIA) else t.GetWidth()]
                        for t in self.b.GetTracks())
        zones = sorted([z.GetNetname(), z.GetIsRuleArea(), sorted(z.GetLayerSet().Seq()),
                        [xy(z.Outline().CVertex(i)) for i in range(z.Outline().TotalVertices())]]
                       for z in self.b.Zones())
        edges = sorted([d.GetShape(), *xy(d.GetStart()), *xy(d.GetEnd())] for d in self.b.GetDrawings()
                       if isinstance(d, pcbnew.PCB_SHAPE) and d.GetLayer() == pcbnew.Edge_Cuts)
        blob = json.dumps([parts, copper, zones, edges], sort_keys=True)
        return hashlib.sha1(blob.encode()).hexdigest()

    def fill(self):
        pcbnew.ZONE_FILLER(self.b).Fill(self.b.Zones())

    # ---- files ------------------------------------------------------------
    def save(self, path: Path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        pcbnew.SaveBoard(str(path), self.b)


def circle_pts(centre, radius, n=72, start=0.0):
    return [(centre[0] + radius * math.cos(math.radians(start + 360 * i / n)),
             centre[1] + radius * math.sin(math.radians(start + 360 * i / n))) for i in range(n)]


def arc_pts(centre, radius, a0, a1, step=3.0):
    n = max(2, int(abs(a1 - a0) / step) + 1)
    return [(centre[0] + radius * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))),
             centre[1] + radius * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1)))) for i in range(n)]
