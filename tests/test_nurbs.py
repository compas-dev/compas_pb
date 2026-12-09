import pytest
from compas.geometry import NurbsCurve
from compas.geometry import NurbsSurface
from compas.geometry import Point

from compas_pb import pb_dump_bts
from compas_pb import pb_load_bts

CURVE_PARAMETERS = ("points", "weights", "knots", "multiplicities", "degree", "is_periodic")
SURFACE_PARAMETERS = (
    "points",
    "weights",
    "knots_u",
    "knots_v",
    "mults_u",
    "mults_v",
    "degree_u",
    "degree_v",
    "is_periodic_u",
    "is_periodic_v",
)


@pytest.fixture
def nurbs_backend(monkeypatch):
    """Stand in for a NURBS plugin by keeping the parameters as the native object."""

    def curve_from_parameters(*args, **kwargs):
        return NurbsCurve(native_curve=dict(zip(CURVE_PARAMETERS, args), **kwargs))

    def surface_from_parameters(*args, **kwargs):
        return NurbsSurface(native_surface=dict(zip(SURFACE_PARAMETERS, args), **kwargs))

    curves = "compas.geometry.curves.nurbs."
    monkeypatch.setattr(curves + "from_parameters", curve_from_parameters)
    for name in CURVE_PARAMETERS[1:]:
        monkeypatch.setattr(curves + "curve_" + name, lambda curve, name=name: curve.native_curve[name])
    monkeypatch.setattr(curves + "curve_points", lambda curve: [Point(*point) for point in curve.native_curve["points"]])

    surfaces = "compas.geometry.surfaces.nurbs."
    monkeypatch.setattr(surfaces + "from_parameters", surface_from_parameters)
    for name in SURFACE_PARAMETERS[1:]:
        monkeypatch.setattr(surfaces + "surface_" + name, lambda surface, name=name: surface.native_surface[name])
    monkeypatch.setattr(
        surfaces + "surface_points",
        lambda surface: [[Point(*point) for point in row] for row in surface.native_surface["points"]],
    )


def test_nurbs_curve_roundtrip(nurbs_backend):
    curve = NurbsCurve.from_parameters(
        points=[[0, 0, 0], [1, 2, 0], [3, 2, 1], [4, 0, 0]],
        weights=[1.0, 0.5, 2.0, 1.0],
        knots=[0.0, 0.5, 1.0],
        multiplicities=[3, 1, 3],
        degree=2,
        is_periodic=False,
    )
    curve.name = "rail"
    guid = curve.guid

    result = pb_load_bts(pb_dump_bts(curve))

    assert isinstance(result, NurbsCurve)
    assert result.guid == guid
    assert result.name == "rail"
    assert result.__data__ == curve.__data__


def test_nurbs_surface_roundtrip(nurbs_backend):
    # Three rows along V, each with two control points along U.
    points = [
        [[0, 0, 0], [1, 0, 0]],
        [[0, 1, 1], [1, 1, 1]],
        [[0, 2, 0], [1, 2, 0]],
    ]
    surface = NurbsSurface.from_parameters(
        points=points,
        weights=[[1.0, 1.0], [0.5, 2.0], [1.0, 1.0]],
        knots_u=[0.0, 1.0],
        knots_v=[0.0, 1.0],
        mults_u=[2, 2],
        mults_v=[3, 3],
        degree_u=1,
        degree_v=2,
        is_periodic_u=False,
        is_periodic_v=True,
    )
    surface.name = "skin"
    guid = surface.guid

    result = pb_load_bts(pb_dump_bts(surface))

    assert isinstance(result, NurbsSurface)
    assert result.guid == guid
    assert result.name == "skin"
    assert result.control_points == points
    assert result.__data__ == surface.__data__
