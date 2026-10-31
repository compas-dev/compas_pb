"""Public protobuf round trips against COMPAS 3 geometry contracts."""

import pytest
from compas import geometry as g
from compas_pb import pb_dump_bts, pb_load_bts


@pytest.mark.parametrize(
    "factory",
    [
        lambda frame: g.Arc(2, 0, 1, frame=frame),
        lambda frame: g.Circle(2, frame=frame),
        lambda frame: g.Ellipse(2, 1, frame=frame),
        lambda frame: g.Hyperbola(2, 1, frame=frame),
        lambda frame: g.Parabola(1, frame=frame),
        lambda frame: g.Box(2, 3, 4, frame=frame),
        lambda frame: g.Sphere(2, frame=frame),
        lambda frame: g.Cone(2, 3, frame=frame),
        lambda frame: g.Cylinder(2, 3, frame=frame),
        lambda frame: g.Capsule(2, 3, frame=frame),
        lambda frame: g.Torus(3, 1, frame=frame),
    ],
)
def test_placed_geometry_roundtrip(factory):
    frame = g.Frame([3, -2, 5], [0, 1, 0], [0, 0, 1])
    item = factory(frame)
    item.name = "placed specimen"
    guid = item.guid
    result = pb_load_bts(pb_dump_bts(item))
    assert type(result) is type(item)
    assert result.__data__ == item.__data__
    assert result.name == item.name
    assert result.guid == guid
    assert isinstance(result.frame, g.Frame)


@pytest.mark.parametrize(
    "item",
    [
        g.LineCurve([0, 0, 0], [1, 0, 0]),
        g.PlanarRegion([[0, 0, 0], [1, 0, 0], [0, 1, 0]]),
        g.PolygonalSurface([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]]),
        g.PlanarSurface(),
        g.SphericalSurface(1),
        g.CylindricalSurface(1),
        g.ConicalSurface(1, 2),
        g.ToroidalSurface(2, 1),
    ],
)
def test_new_geometry_fallback_roundtrip(item):
    result = pb_load_bts(pb_dump_bts(item))
    assert type(result) is type(item)
    assert result.__data__ == item.__data__


def test_compas3_cross_language_fixture():
    from base64 import b64decode
    from pathlib import Path

    result = pb_load_bts(b64decode(Path(__file__).with_name("compas3.b64").read_text()))
    assert result["box"].xsize == 2
    assert list(result["box"].frame.point) == [3, -2, 5]
    assert result["arc"].start_angle == 0
    assert result["arc"].end_angle == 1
