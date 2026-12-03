"""Small solid-modelling helpers on top of the OpenCascade bindings (pip install cadquery-ocp).

All dimensions are millimetres. Shapes are plain TopoDS_Shape objects.
"""

from __future__ import annotations

import math
from pathlib import Path

from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse, BRepAlgoAPI_Section
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import (
    BRepBuilderAPI_MakeEdge,
    BRepBuilderAPI_MakeFace,
    BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_Transform,
)
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepGProp import BRepGProp
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakePrism
from OCP.GC import GC_MakeArcOfCircle
from OCP.GCPnts import GCPnts_AbscissaPoint
from OCP.gp import gp_Ax1, gp_Ax2, gp_Dir, gp_Pln, gp_Pnt, gp_Trsf, gp_Vec
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.Message import Message, Message_PrinterOStream
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader
from OCP.StlAPI import StlAPI_Writer
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_EDGE, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.XCAFDoc import XCAFDoc_ColorSurf, XCAFDoc_DocumentTool


# The STEP reader and writer print a transfer log for every file; keep the build output readable.
Message.DefaultMessenger_s().RemovePrinters(Message_PrinterOStream.get_type_descriptor_s())


def box(x0, y0, z0, x1, y1, z1):
    return BRepPrimAPI_MakeBox(gp_Pnt(min(x0, x1), min(y0, y1), min(z0, z1)),
                               gp_Pnt(max(x0, x1), max(y0, y1), max(z0, z1))).Shape()


def cyl(x, y, z0, z1, r):
    """Cylinder along Z."""
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, y, min(z0, z1)), gp_Dir(0, 0, 1)), r, abs(z1 - z0)).Shape()


def cyl_along(p, direction, r, length):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*p), gp_Dir(*direction)), r, length).Shape()


def arc_mid(p0, p1, centre):
    """Middle point of the short arc from p0 to p1 around centre."""
    r = math.dist(p0, centre)
    mx, my = p0[0] + p1[0] - 2 * centre[0], p0[1] + p1[1] - 2 * centre[1]
    n = math.hypot(mx, my)
    if n < 1e-6 * r:
        raise ValueError("arc of 180 degrees is ambiguous here; split it in two")
    return centre[0] + mx / n * r, centre[1] + my / n * r


def profile(start, *segments, z0, z1):
    """Prism from a closed 2D outline.

    segments: ("L", end) for a line, ("A", centre, end) for the short arc around centre.
    The outline is closed back to the start with a line if it does not end there.
    """
    wire = BRepBuilderAPI_MakeWire()
    here = start
    for seg in segments:
        end = seg[-1]
        if seg[0] == "L":
            edge = BRepBuilderAPI_MakeEdge(gp_Pnt(*here, z0), gp_Pnt(*end, z0)).Edge()
        else:
            mid = arc_mid(here, end, seg[1])
            edge = BRepBuilderAPI_MakeEdge(
                GC_MakeArcOfCircle(gp_Pnt(*here, z0), gp_Pnt(*mid, z0), gp_Pnt(*end, z0)).Value()).Edge()
        wire.Add(edge)
        here = end
    if math.dist(here, start) > 1e-6:
        wire.Add(BRepBuilderAPI_MakeEdge(gp_Pnt(*here, z0), gp_Pnt(*start, z0)).Edge())
    face = BRepBuilderAPI_MakeFace(wire.Wire()).Face()
    return BRepPrimAPI_MakePrism(face, gp_Vec(0, 0, z1 - z0)).Shape()


def rbox(x0, y0, z0, x1, y1, z1, r):
    """Box with the four vertical edges rounded."""
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    r = min(r, (x1 - x0) / 2 - 1e-3, (y1 - y0) / 2 - 1e-3)
    return profile(
        (x0 + r, y0),
        ("L", (x1 - r, y0)), ("A", (x1 - r, y0 + r), (x1, y0 + r)),
        ("L", (x1, y1 - r)), ("A", (x1 - r, y1 - r), (x1 - r, y1)),
        ("L", (x0 + r, y1)), ("A", (x0 + r, y1 - r), (x0, y1 - r)),
        ("L", (x0, y0 + r)), ("A", (x0 + r, y0 + r), (x0 + r, y0)),
        z0=z0, z1=z1)


def slot(x0, y0, x1, y1, z0, z1):
    """Obround through-cut body: a box whose two short ends are full rounds."""
    return rbox(x0, y0, z0, x1, y1, z1, min(abs(x1 - x0), abs(y1 - y0)) / 2)


def polygon(points, z0, z1):
    return profile(points[0], *[("L", p) for p in points[1:]], z0=z0, z1=z1)


def union(*shapes):
    out = shapes[0]
    for s in shapes[1:]:
        op = BRepAlgoAPI_Fuse(out, s)
        op.Build()
        out = op.Shape()
    return out


def cut(shape, *tools):
    for t in tools:
        op = BRepAlgoAPI_Cut(shape, t)
        op.Build()
        shape = op.Shape()
    return shape


def common(a, b):
    op = BRepAlgoAPI_Common(a, b)
    op.Build()
    return op.Shape()


def clean(shape):
    """Merge coplanar faces left behind by the boolean operations."""
    u = ShapeUpgrade_UnifySameDomain(shape, True, True, False)
    u.Build()
    return u.Shape()


def _apply(shape, trsf):
    return BRepBuilderAPI_Transform(shape, trsf, True).Shape()


def move(shape, dx=0.0, dy=0.0, dz=0.0):
    t = gp_Trsf()
    t.SetTranslation(gp_Vec(dx, dy, dz))
    return _apply(shape, t)


def rotate(shape, axis, degrees, origin=(0.0, 0.0, 0.0)):
    t = gp_Trsf()
    t.SetRotation(gp_Ax1(gp_Pnt(*origin), gp_Dir(*axis)), math.radians(degrees))
    return _apply(shape, t)


def volume(shape) -> float:
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, g)
    return g.Mass()


def bbox(shape):
    b = Bnd_Box()
    BRepBndLib.Add_s(shape, b)
    lo, hi = b.CornerMin(), b.CornerMax()
    return (lo.X(), lo.Y(), lo.Z(), hi.X(), hi.Y(), hi.Z())


def solids(shape) -> int:
    n = 0
    ex = TopExp_Explorer(shape, TopAbs_SOLID)
    while ex.More():
        n += 1
        ex.Next()
    return n


def distance(a, b) -> float:
    """Smallest distance between two shapes; 0 if they touch or overlap."""
    d = BRepExtrema_DistShapeShape(a, b)
    d.Perform()
    return d.Value()


def section_polylines(shape, z, step=0.25):
    """Cut the shape with the plane at height z: list of polylines [(x, y), ...], one per edge."""
    op = BRepAlgoAPI_Section(shape, gp_Pln(gp_Pnt(0, 0, z), gp_Dir(0, 0, 1)), False)
    op.Build()
    lines = []
    ex = TopExp_Explorer(op.Shape(), TopAbs_EDGE)
    while ex.More():
        curve = BRepAdaptor_Curve(TopoDS.Edge(ex.Current()))
        a, b = curve.FirstParameter(), curve.LastParameter()
        n = max(1, int(math.ceil(GCPnts_AbscissaPoint.Length_s(curve) / step)))
        pts = [curve.Value(a + (b - a) * i / n) for i in range(n + 1)]
        lines.append([(p.X(), p.Y()) for p in pts])
        ex.Next()
    return lines


def valid(shape) -> bool:
    return BRepCheck_Analyzer(shape).IsValid()


def interference(a, b) -> float:
    """Volume shared by two shapes, in mm3."""
    ba, bb = bbox(a), bbox(b)
    if any(ba[i] > bb[i + 3] or bb[i] > ba[i + 3] for i in range(3)):
        return 0.0
    return volume(common(a, b))


def load_step(path):
    reader = STEPControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone:
        raise SystemExit(f"cannot read {path}")
    reader.TransferRoots()
    return reader.OneShape()


def write_step(path: Path, parts):
    """parts = [(name, shape, (r, g, b))]"""
    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    shapes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    colors = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    for name, solid, rgb in parts:
        label = shapes.AddShape(solid, False)
        TDataStd_Name.Set_s(label, TCollection_ExtendedString(name))
        colors.SetColor(label, Quantity_Color(*rgb, Quantity_TOC_RGB), XCAFDoc_ColorSurf)
    writer = STEPCAFControl_Writer()
    writer.SetColorMode(True)
    writer.SetNameMode(True)
    writer.Transfer(doc, STEPControl_AsIs)
    path.parent.mkdir(parents=True, exist_ok=True)
    if writer.Write(str(path)) != IFSelect_RetDone:
        raise SystemExit(f"STEP export failed: {path}")


def write_stl(path: Path, shape, deflection=0.03, angle=0.15):
    path.parent.mkdir(parents=True, exist_ok=True)
    BRepMesh_IncrementalMesh(shape, deflection, False, angle, True)
    writer = StlAPI_Writer()
    writer.ASCIIMode = False
    if not writer.Write(shape, str(path)):
        raise SystemExit(f"STL export failed: {path}")
