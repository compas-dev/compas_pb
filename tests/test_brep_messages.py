"""Validation of Brep messages that does not need a Brep backend."""

import pytest

from compas_pb.conversions import _brep_document_from_pb
from compas_pb.conversions import _brep_document_to_pb
from compas_pb.conversions import nurbs_surface_from_pb
from compas_pb.generated import geometry_pb2

KIND = geometry_pb2.BrepKind
ROLE = geometry_pb2.BrepBoundaryRole


def face_message():
    """A unit square face on the XY plane, bounded by four line edges."""
    proto = geometry_pb2.BrepData(interchange_version=1, kind=KIND.BREP_KIND_FACE, units="mm", model_tolerance=1e-6, uv_tolerance=1e-9)
    component = proto.components.add(kind=KIND.BREP_KIND_FACE)
    corners = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for x, y in corners:
        component.vertices.extend((x, y, 0.0))
    face = component.faces.add(u_min=0.0, u_max=1.0, v_min=0.0, v_max=1.0)
    face.plane.xsize = face.plane.ysize = 1.0
    face.plane.frame.point.SetInParent()
    face.plane.frame.xaxis.x = face.plane.frame.yaxis.y = 1.0
    loop = face.loops.add(role=ROLE.BREP_BOUNDARY_ROLE_OUTER)
    for i, (start, end) in enumerate(zip(corners, corners[1:] + corners[:1])):
        edge = component.edges.add(start_vertex=i, end_vertex=(i + 1) % 4, domain_start=0.0, domain_end=1.0)
        edge.line.start.x, edge.line.start.y = start
        edge.line.end.x, edge.line.end.y = end
        trim = loop.trims.add(edge=i, domain_start=0.0, domain_end=1.0)
        trim.line.points.extend((*start, *end))
    return proto


def test_document_round_trip():
    document = _brep_document_from_pb(face_message())
    assert document["version"] == 1
    assert document["kind"] == "face"
    assert document["components"][0]["faces"][0]["loops"][0]["role"] == "outer"
    proto = geometry_pb2.BrepData()
    _brep_document_to_pb(proto, document)
    assert proto == face_message()


@pytest.mark.parametrize("version", [0, 2])
def test_unsupported_interchange_version_is_rejected(version):
    proto = face_message()
    proto.interchange_version = version
    with pytest.raises(ValueError, match="interchange version"):
        _brep_document_from_pb(proto)


@pytest.mark.parametrize(
    "clear, message",
    [
        (lambda c: c.edges[0].ClearField("line"), "BrepEdgeData has no curve"),
        (lambda c: c.faces[0].loops[0].trims[0].ClearField("line"), "BrepTrimData has no curve"),
        (lambda c: c.faces[0].loops[0].trims[0].ClearField("edge"), "BrepTrimData has no owner"),
        (lambda c: c.faces[0].ClearField("plane"), "BrepFaceData has no surface"),
    ],
    ids=["edge-curve", "trim-curve", "trim-owner", "face-surface"],
)
def test_missing_oneof_is_rejected(clear, message):
    proto = face_message()
    clear(proto.components[0])
    with pytest.raises(ValueError, match=message):
        _brep_document_from_pb(proto)


@pytest.mark.parametrize(
    "clear, message",
    [
        (lambda p: setattr(p, "kind", 0), "BrepKind is unspecified"),
        (lambda p: setattr(p.components[0], "kind", 0), "BrepKind is unspecified"),
        (lambda p: setattr(p.components[0].faces[0].loops[0], "role", 0), "BrepBoundaryRole is unspecified"),
    ],
    ids=["brep-kind", "component-kind", "loop-role"],
)
def test_unspecified_enum_is_rejected(clear, message):
    proto = face_message()
    clear(proto)
    with pytest.raises(ValueError, match=message):
        _brep_document_from_pb(proto)


@pytest.mark.parametrize(
    "path, curve",
    [
        (("edges", 0), {"type": "ellipse", "data": {}}),
        (("faces", 0, "loops", 0, "trims", 0), {"type": "ellipse", "data": {}}),
    ],
    ids=["edge", "trim"],
)
def test_unsupported_curve_type_is_rejected(path, curve):
    document = _brep_document_from_pb(face_message())
    target = document["components"][0]
    for key in path:
        target = target[key]
    target["curve"] = curve
    with pytest.raises(ValueError, match="Unsupported BRep curve type: 'ellipse'"):
        _brep_document_to_pb(geometry_pb2.BrepData(), document)


def test_unsupported_surface_type_is_rejected():
    document = _brep_document_from_pb(face_message())
    document["components"][0]["faces"][0]["surface"] = {"type": "extrusion", "data": {}}
    with pytest.raises(ValueError, match="Unsupported BRep surface type: 'extrusion'"):
        _brep_document_to_pb(geometry_pb2.BrepData(), document)


@pytest.mark.parametrize(
    "count_u, points, weights, message",
    [
        (0, 4, 4, "does not divide"),
        (3, 4, 4, "does not divide"),
        (2, 4, 3, "3 weights for 4 control points"),
    ],
    ids=["zero-count", "ragged-rows", "weights"],
)
def test_malformed_nurbs_surface_grid_is_rejected(count_u, points, weights, message):
    proto = geometry_pb2.NurbsSurfaceData(count_u=count_u, control_points=[0.0] * (3 * points), weights=[1.0] * weights)
    with pytest.raises(ValueError, match=message):
        nurbs_surface_from_pb(proto)
