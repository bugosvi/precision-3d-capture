"""Shaded pictures of OCP shapes, rendered off screen with VTK (pip install vtk)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import vtk
from OCP.BRep import BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray


def mesh(shape, deflection=0.1, angle=0.3):
    """Triangulate a shape: (points [n, 3], triangles [m, 3])."""
    BRepMesh_IncrementalMesh(shape, deflection, False, angle, True)
    points, triangles = [], []
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        face = TopoDS.Face(ex.Current())
        location = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, location)
        if tri is not None:
            trsf = location.Transformation()
            first = len(points)
            for i in range(1, tri.NbNodes() + 1):
                p = tri.Node(i).Transformed(trsf)
                points.append((p.X(), p.Y(), p.Z()))
            flip = face.Orientation() == TopAbs_REVERSED
            for i in range(1, tri.NbTriangles() + 1):
                a, b, c = (first + n - 1 for n in tri.Triangle(i).Get())
                triangles.append((a, c, b) if flip else (a, b, c))
        ex.Next()
    return np.array(points, float), np.array(triangles, np.int64)


def actor(shape, rgb, opacity=1.0):
    points, triangles = mesh(shape)
    poly = vtk.vtkPolyData()
    vtk_points = vtk.vtkPoints()
    vtk_points.SetData(numpy_to_vtk(points, deep=True))
    poly.SetPoints(vtk_points)
    cells = vtk.vtkCellArray()
    flat = np.hstack([np.full((len(triangles), 1), 3, np.int64), triangles]).ravel()
    cells.SetCells(len(triangles), numpy_to_vtkIdTypeArray(flat, deep=True))
    poly.SetPolys(cells)

    merged = vtk.vtkCleanPolyData()
    merged.SetInputData(poly)
    merged.SetTolerance(1e-6)
    normals = vtk.vtkPolyDataNormals()
    normals.SetInputConnection(merged.GetOutputPort())
    normals.SetFeatureAngle(35)
    normals.SplittingOn()
    normals.ConsistencyOff()
    normals.AutoOrientNormalsOff()
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(normals.GetOutputPort())

    a = vtk.vtkActor()
    a.SetMapper(mapper)
    prop = a.GetProperty()
    prop.SetColor(*rgb)
    prop.SetOpacity(opacity)
    prop.SetAmbient(0.25)
    prop.SetDiffuse(0.75)
    prop.SetSpecular(0.08)
    return a


def render(items, out, view=(1, -1, 0.8), up=(0, 0, 1), size=(1400, 1000), zoom=1.0):
    """items = [(shape, rgb) or (shape, rgb, opacity)]; view = direction from the model to the camera."""
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(1, 1, 1)
    for item in items:
        renderer.AddActor(actor(*item))
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetMultiSamples(8)
    window.AddRenderer(renderer)
    window.SetSize(*size)

    camera = renderer.GetActiveCamera()
    renderer.ResetCamera()
    focal = np.array(camera.GetFocalPoint())
    direction = np.array(view, float)
    direction /= np.linalg.norm(direction)
    camera.SetFocalPoint(*focal)
    camera.SetPosition(*(focal + direction * 1000))
    camera.SetViewUp(*up)
    camera.SetParallelProjection(True)
    renderer.ResetCamera()
    camera.Zoom(zoom)
    renderer.ResetCameraClippingRange()
    vtk.vtkLightKit().AddLightsToRenderer(renderer)
    window.Render()

    grab = vtk.vtkWindowToImageFilter()
    grab.SetInput(window)
    grab.Update()
    writer = vtk.vtkPNGWriter()
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    writer.SetFileName(str(out))
    writer.SetInputConnection(grab.GetOutputPort())
    writer.Write()
