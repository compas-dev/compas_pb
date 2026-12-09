import copy
import json

import pytest
from compas.geometry import Box
from compas.geometry import Brep
from compas.geometry import Cone
from compas.geometry import Cylinder
from compas.geometry import Sphere
from compas.geometry import Torus
from compas.geometry import brep_json_context

from compas_pb import pb_dump_bts
from compas_pb import pb_load_bts
from compas_pb.conversions import _brep_document_from_pb
from compas_pb.conversions import _brep_document_to_pb
from compas_pb.conversions import brep_from_pb
from compas_pb.conversions import brep_to_pb
from compas_pb.generated import geometry_pb2

pytest.importorskip("compas_brep")
pytest.importorskip("OCP")


def document(brep):
    with brep_json_context(units="mm"):
        return brep.__data__


def box_with_every_curve_kind():
    """A unit box document with an edge and a trim rewritten as equivalent NURBS, and element records."""
    data = copy.deepcopy(document(Brep.from_box(Box(1.0))))
    component = data["components"][0]
    edge = component["edges"][0]
    start, end = edge["curve"]["data"]["start"], edge["curve"]["data"]["end"]
    edge["curve"] = {
        "type": "nurbs",
        "data": {"degree": 1, "knots": [0.0, 1.0], "multiplicities": [2, 2], "points": [start, end], "weights": [1.0, 1.0], "is_periodic": False},
    }
    trim = component["faces"][0]["loops"][0]["trims"][0]
    trim["curve"] = {"type": "nurbs", "degree": 1, "knots": [0.0, 0.0, 1.0, 1.0], "points": trim["curve"]["points"], "weights": [1.0, 1.0]}
    component["element_data"] = {
        "vertices": [{"index": 0, "id": "0b6f6c2e-6d4c-4c39-9d54-0d4c1f1b7a10"}],
        "faces": [{"index": 2, "id": "5a3e0b8e-1c5b-4f0e-8d2b-7a5f8e2c9b31", "attributes_json": '{"material":"oak"}'}],
    }
    return data


@pytest.mark.parametrize(
    "brep",
    [
        Brep.from_box(Box(2.0)),
        Brep.from_cylinder(Cylinder(1.0, 2.0)),
        Brep.from_cone(Cone(1.0, 2.0)),
        Brep.from_sphere(Sphere(1.0)),
        Brep.from_torus(Torus(2.0, 0.5)),
    ],
    ids=["box", "cylinder", "cone", "sphere", "torus"],
)
def test_message_carries_the_interchange_document(brep):
    expected = document(brep)
    with brep_json_context(units="mm"):
        proto_data = brep_to_pb(brep)

    assert _brep_document_from_pb(proto_data) == expected


def test_nurbs_arcs_and_element_data():
    expected = box_with_every_curve_kind()
    frame = {"point": [0.0, 0.0, 0.0], "xaxis": [1.0, 0.0, 0.0], "yaxis": [0.0, 1.0, 0.0]}
    arc = {"type": "arc", "data": {"radius": 0.5, "frame": frame, "start_angle": 0.0, "end_angle": 1.5}}
    expected["components"][0]["edges"][1]["curve"] = arc
    proto_data = geometry_pb2.BrepData()
    _brep_document_to_pb(proto_data, expected)

    component = proto_data.components[0]
    assert component.edges[0].WhichOneof("curve") == "nurbs"
    assert component.edges[1].arc.circle.radius == 0.5
    assert component.faces[0].loops[0].trims[0].WhichOneof("curve") == "nurbs"
    assert json.loads(component.element_data.faces[0].attributes_json) == {"material": "oak"}
    assert _brep_document_from_pb(proto_data) == expected


def test_nurbs_edges_reach_the_backend():
    expected = box_with_every_curve_kind()
    component = expected["components"][0]
    component["faces"][0]["loops"][0]["trims"][0] = document(Brep.from_box(Box(1.0)))["components"][0]["faces"][0]["loops"][0]["trims"][0]
    proto_data = geometry_pb2.BrepData()
    _brep_document_to_pb(proto_data, expected)

    with brep_json_context(backend="ocp"):
        result = brep_from_pb(proto_data)

    assert result.volume == pytest.approx(1.0)


def test_brep_roundtrip():
    brep = Brep.from_box(Box(2.0))
    brep.name = "block"
    guid = brep.guid

    with brep_json_context(units="mm"):
        data = pb_dump_bts(brep)
    with brep_json_context(backend="ocp"):
        result = pb_load_bts(data)

    assert isinstance(result, Brep)
    assert result.guid == guid
    assert result.name == "block"
    assert result.units == "mm"
    assert result.volume == pytest.approx(8.0)
    assert len(result.faces) == 6


def test_message_is_typed():
    with brep_json_context(units="mm"):
        proto_data = brep_to_pb(Brep.from_cylinder(Cylinder(1.0, 2.0)))

    assert proto_data.kind == geometry_pb2.BREP_KIND_SOLID
    assert proto_data.units == "mm"
    component = proto_data.components[0]
    assert {edge.WhichOneof("curve") for edge in component.edges} == {"line", "circle"}
    assert {face.WhichOneof("surface") for face in component.faces} == {"plane", "cylinder"}
    assert component.shells[0].role == geometry_pb2.BREP_BOUNDARY_ROLE_OUTER


def test_brep_needs_units():
    with pytest.raises(ValueError, match="units"):
        pb_dump_bts(Brep.from_box(Box(1.0)))


def test_brep_needs_a_reader():
    with brep_json_context(units="mm"):
        data = pb_dump_bts(Brep.from_box(Box(1.0)))

    with pytest.raises(ValueError, match="reader"):
        pb_load_bts(data)
