#!/usr/bin/env python3
"""Write simple STEP models for the parts that the KiCad 3D library does not cover.

Needs the OpenCascade bindings (pip install cadquery-ocp). The generated files are committed,
so this only has to run again if a model changes.
"""

from pathlib import Path

from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.IFSelect import IFSelect_RetDone
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.XCAFDoc import XCAFDoc_ColorSurf, XCAFDoc_DocumentTool

OUT = Path(__file__).resolve().parent.parent / "hardware/lib/scanner.3dshapes"


def box(lo, hi):
    return BRepPrimAPI_MakeBox(gp_Pnt(*lo), gp_Pnt(*hi)).Shape()


def cylinder(centre, radius, height):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*centre), gp_Dir(0, 0, 1)), radius, height).Shape()


def write(name, parts):
    """parts = [(label, shape, (r, g, b))]"""
    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    shapes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    colors = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    for label_text, solid, rgb in parts:
        label = shapes.AddShape(solid, False)
        TDataStd_Name.Set_s(label, TCollection_ExtendedString(label_text))
        colors.SetColor(label, Quantity_Color(*rgb, Quantity_TOC_RGB), XCAFDoc_ColorSurf)
    writer = STEPCAFControl_Writer()
    writer.SetColorMode(True)
    writer.SetNameMode(True)
    writer.Transfer(doc, STEPControl_AsIs)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.step"
    if writer.Write(str(path)) != IFSelect_RetDone:
        raise SystemExit(f"STEP export failed: {path}")
    print("wrote", path)


def led():
    # Nichia 757: package 3.0 x 3.0 x 0.65 mm with a 2.6 x 2.6 mm light-emitting window
    write("LED_Nichia_NF2W757G-F1", [
        ("body", box((-1.5, -1.5, 0.0), (1.5, 1.5, 0.55)), (0.93, 0.93, 0.90)),
        ("phosphor", box((-1.3, -1.3, 0.55), (1.3, 1.3, 0.65)), (0.98, 0.85, 0.25)),
    ])


def ph3_smd_vertical():
    # JST B3B-PH-SM4-TB, envelope only: 9.95 x 5.0 mm shroud as drawn on the KiCad footprint
    # (origin = footprint origin, model y = -footprint y), 5 mm tall, open towards the plug.
    shroud = BRepAlgoAPI_Cut(box((-4.975, -0.75, 0.0), (4.975, 4.25, 5.0)),
                             box((-3.95, 0.35, 1.0), (3.95, 3.65, 5.0))).Shape()
    parts = [("shroud", shroud, (0.93, 0.91, 0.85))]
    for i in (-1, 0, 1):
        parts.append((f"pin{i + 2}", box((2.0 * i - 0.25, 2.25, 1.0), (2.0 * i + 0.25, 2.75, 4.2)), METAL))
        parts.append((f"tail{i + 2}", box((2.0 * i - 0.25, -3.0, 0.0), (2.0 * i + 0.25, -0.75, 0.2)), (0.8, 0.8, 0.82)))
    write("JST_PH_B3B-PH-SM4-TB_envelope", parts)


METAL = (0.8, 0.8, 0.82)


def fuse_nano2():
    # Littelfuse 451/453 series: 6.1 x 2.69 x 2.69 mm, square ceramic body with end caps
    write("Fuse_Littelfuse-NANO2-451_453_envelope", [
        ("body", box((-1.9, -1.3, 0.05), (1.9, 1.3, 2.65)), (0.92, 0.90, 0.84)),
        ("cap1", box((-3.05, -1.345, 0.0), (-1.9, 1.345, 2.69)), METAL),
        ("cap2", box((1.9, -1.345, 0.0), (3.05, 1.345, 2.69)), METAL),
    ])


def inductor_srp1038c():
    # Bourns SRP1038C: 10.0 x 10.0 mm moulded body, 3.8 mm high, terminals folded under two sides
    write("L_Bourns_SRP1038C_envelope", [
        ("body", box((-5.0, -5.0, 0.1), (5.0, 5.0, 3.8)), (0.25, 0.25, 0.27)),
        ("terminal1", box((-5.5, -1.5, 0.0), (-3.2, 1.5, 0.4)), METAL),
        ("terminal2", box((3.2, -1.5, 0.0), (5.5, 1.5, 0.4)), METAL),
    ])


def trimmer_tc33x():
    # Bourns TC33X-2: 3.8 x 3.6 mm, about 1 mm high, open-frame trimmer with a slotted rotor
    rotor = BRepAlgoAPI_Cut(cylinder((-0.1, 0.0, 0.5), 1.45, 0.45), box((-1.3, -0.2, 0.75), (1.1, 0.2, 0.95))).Shape()
    write("Potentiometer_Bourns_TC33X_envelope", [
        ("base", box((-2.0, -1.8, 0.0), (1.8, 1.8, 0.5)), (0.90, 0.88, 0.80)),
        ("rotor", rotor, METAL),
    ])


if __name__ == "__main__":
    led()
    ph3_smd_vertical()
    fuse_nano2()
    inductor_srp1038c()
    trimmer_tc33x()
