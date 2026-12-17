import pytest
from compas.geometry import ConicalSurface
from compas.geometry import CylindricalSurface
from compas.geometry import Frame
from compas.geometry import PlanarSurface
from compas.geometry import PolygonalSurface
from compas.geometry import SphericalSurface
from compas.geometry import ToroidalSurface

from compas_pb import pb_dump_bts
from compas_pb import pb_load_bts

FRAME = Frame([1, 2, 3], [0, 1, 0], [-1, 0, 0])


@pytest.mark.parametrize(
    "surface, attributes",
    [
        (PlanarSurface(xsize=2.0, ysize=3.0, frame=FRAME), ["xsize", "ysize"]),
        (CylindricalSurface(radius=1.5, frame=FRAME), ["radius"]),
        (ConicalSurface(radius=1.5, height=4.0, frame=FRAME), ["radius", "height"]),
        (SphericalSurface(radius=2.5, frame=FRAME), ["radius"]),
        (ToroidalSurface(radius_axis=5.0, radius_pipe=0.5, frame=FRAME), ["radius_axis", "radius_pipe"]),
    ],
)
def test_analytic_surface_roundtrip(surface, attributes):
    surface.name = "patch"
    guid = surface.guid

    result = pb_load_bts(pb_dump_bts(surface))

    assert type(result) is type(surface)
    assert result.guid == guid
    assert result.name == "patch"
    assert result.frame == FRAME
    for attribute in attributes:
        assert getattr(result, attribute) == getattr(surface, attribute)


def test_polygonal_surface_roundtrip():
    vertices = [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [2, 0.5, 1]]
    faces = [[0, 1, 2, 3], [1, 4, 2]]
    surface = PolygonalSurface(vertices, faces, name="patches")
    guid = surface.guid

    result = pb_load_bts(pb_dump_bts(surface))

    assert isinstance(result, PolygonalSurface)
    assert result.guid == guid
    assert result.name == "patches"
    assert result.vertices == vertices
    assert result.faces == faces


def test_surfaces_in_collections():
    data = {"planes": [PlanarSurface(1, 1), PlanarSurface(2, 3)], "sphere": SphericalSurface(1.0)}

    result = pb_load_bts(pb_dump_bts(data))

    assert [plane.xsize for plane in result["planes"]] == [1, 2]
    assert result["sphere"].radius == 1.0
