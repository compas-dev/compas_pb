from uuid import UUID

from compas.colors import Color
from compas.colors import ColorDict
from compas.colors import ColorMap
from compas.datastructures import CellNetwork
from compas.datastructures import Graph
from compas.datastructures import HashTree
from compas.datastructures import Mesh
from compas.datastructures import Tree
from compas.datastructures import VolMesh
from compas.geometry import Arc
from compas.geometry import Bezier
from compas.geometry import Box
from compas.geometry import Brep
from compas.geometry import Capsule
from compas.geometry import Circle
from compas.geometry import Cone
from compas.geometry import ConicalSurface
from compas.geometry import Cylinder
from compas.geometry import CylindricalSurface
from compas.geometry import Ellipse
from compas.geometry import Frame
from compas.geometry import GaussianSplats
from compas.geometry import Hyperbola
from compas.geometry import Line
from compas.geometry import LineCurve
from compas.geometry import NurbsCurve
from compas.geometry import NurbsSurface
from compas.geometry import Parabola
from compas.geometry import PlanarRegion
from compas.geometry import PlanarSurface
from compas.geometry import Plane
from compas.geometry import Point
from compas.geometry import Pointcloud
from compas.geometry import Polygon
from compas.geometry import PolygonalSurface
from compas.geometry import Polyhedron
from compas.geometry import Polyline
from compas.geometry import Projection
from compas.geometry import Quaternion
from compas.geometry import Reflection
from compas.geometry import Rotation
from compas.geometry import Scale
from compas.geometry import Shear
from compas.geometry import Sphere
from compas.geometry import SphericalSurface
from compas.geometry import ToroidalSurface
from compas.geometry import Torus
from compas.geometry import Transformation
from compas.geometry import Translation
from compas.geometry import Vector

from compas_pb.core import _deserialize_any
from compas_pb.core import _deserialize_dict
from compas_pb.core import _serialize_dict
from compas_pb.core import _serializer_any
from compas_pb.generated import datastructures_pb2
from compas_pb.generated import geometry_pb2
from compas_pb.generated import message_pb2
from compas_pb.spz import SpzSplats

from .registry import pb_deserializer
from .registry import pb_serializer


def _fill_attr_map(dest_map, data_dict):
    """Populate a ``map<string, AnyData>`` proto field from a Python dict.

    Empty dicts are skipped, so absent/empty attribute maps cost zero bytes on the wire.
    """
    if data_dict:
        dest_map.MergeFrom(_serialize_dict(data_dict).items)


def _read_attr_map(src_map):
    """Read a ``map<string, AnyData>`` proto field back into a Python dict."""
    wrapper = message_pb2.DictData()
    wrapper.items.MergeFrom(src_map)
    return _deserialize_dict(wrapper)


def _extend_flat_points(dest_field, points):
    """Append points to a flat ``repeated double`` field as consecutive x, y, z triplets.

    This replaces a full ``PointData`` message per point (which also carried a per-point
    UUID/name) with three packed doubles, the dominant size/speed win for point-heavy types.
    """
    for pt in points:
        x, y, z = pt
        dest_field.extend((x, y, z))


def _flat_points_to_lists(flat):
    """Read a flat ``repeated double`` field back into a list of ``[x, y, z]`` lists."""
    return [[flat[i], flat[i + 1], flat[i + 2]] for i in range(0, len(flat), 3)]


def _fill_point_data(dest, point):
    """Populate a PointData field without allocating an intermediate message."""
    if point._guid is not None:
        dest.guid = str(point._guid)
    if point._name is not None:
        dest.name = point.name
    dest.x = point.x
    dest.y = point.y
    dest.z = point.z


def _fill_vector_data(dest, vector):
    """Populate a VectorData field without allocating an intermediate message."""
    if vector._guid is not None:
        dest.guid = str(vector._guid)
    if vector._name is not None:
        dest.name = vector.name
    dest.x = vector.x
    dest.y = vector.y
    dest.z = vector.z


def _fill_frame_data(dest, frame):
    """Populate a FrameData field and its coordinates in place."""
    if frame._guid is not None:
        dest.guid = str(frame._guid)
    if frame._name is not None:
        dest.name = frame.name
    _fill_point_data(dest.point, frame.point)
    _fill_vector_data(dest.xaxis, frame.xaxis)
    _fill_vector_data(dest.yaxis, frame.yaxis)


def _frame_components(proto_frame):
    """Return coordinate inputs accepted by Frame and frame-bearing geometry."""
    return (
        (proto_frame.point.x, proto_frame.point.y, proto_frame.point.z),
        (proto_frame.xaxis.x, proto_frame.xaxis.y, proto_frame.xaxis.z),
        (proto_frame.yaxis.x, proto_frame.yaxis.y, proto_frame.yaxis.z),
    )


def _extend_matrix(dest, matrix):
    """Append a 4x4 matrix with one protobuf bulk operation."""
    dest.extend([value for row in matrix for value in row])


def _matrix_from_pb(flat):
    """Read a flat 4x4 matrix field into rows."""
    values = list(flat)
    return [values[i : i + 4] for i in range(0, 16, 4)]


_COORD_KEYS = ("x", "y", "z")


def _fill_attribute_columns(dest, ordered_attrs, exclude=()):
    """Write per-element attribute dicts column-wise into a repeated ``AttributeColumn`` field.

    ``ordered_attrs`` is a list of attribute dicts in element order (an element's index is its
    position). Instead of a dict (and a repeated attribute-name string) per element, each
    attribute name is stored once with a packed value array. Numeric columns use packed
    ``double``/``int``/``bool`` arrays (no per-value framing, bulk-decodable); mixed columns fall
    back to ``AnyData``. A dense column (every element in order) stores no ``indices``.

    ``exclude`` names are skipped, e.g. mesh vertex coordinates that live in a separate flat
    array; for a graph nothing is excluded because coordinates live in the node attributes.
    """
    count = len(ordered_attrs)
    # Two parallel lists per column; elements are visited in order, so each column's index
    # list comes out ascending, ie. no sort needed
    col_indices = {}  # name -> [index, ...]
    col_values = {}  # name -> [value, ...]
    for idx, attr in enumerate(ordered_attrs):
        for name, value in attr.items():
            if name in exclude:
                continue
            existing = col_values.get(name)
            if existing is None:
                col_indices[name] = [idx]
                col_values[name] = [value]
            else:
                col_indices[name].append(idx)
                existing.append(value)

    for name, values in col_values.items():
        _fill_column(dest.add(), name, col_indices[name], values, count)


def _fill_column(col, name, indices, values, count):
    """Write one ``AttributeColumn``: the values carried by the elements at ``indices``, of ``count``."""
    col.name = name
    # A dense column carries every element in order, so its indices are exactly
    # range(count); testing the length is enough and skips the array entirely.
    if len(indices) != count:  # sparse: record which elements carry the attribute
        col.indices.extend(indices)
    if values and all(type(v) is float for v in values):
        col.kind = 0
        col.doubles.extend(values)
    elif values and all(type(v) is int for v in values):  # type() is int excludes bool
        col.kind = 1
        col.ints.extend(values)
    elif values and all(type(v) is bool for v in values):
        col.kind = 2
        col.bools.extend(values)
    else:
        col.kind = 3
        for v in values:
            col.values.append(_serializer_any(v))


def _read_column(col):
    """Read one ``AttributeColumn`` as a list of ``(index, value)`` pairs."""
    if col.kind == 0:
        values = list(col.doubles)
    elif col.kind == 1:
        values = list(col.ints)
    elif col.kind == 2:
        values = list(col.bools)
    else:
        values = [_deserialize_any(v) for v in col.values]
    indices = list(col.indices) if col.indices else range(len(values))
    return zip(indices, values)


def _read_attribute_columns(columns, index_to_key, target):
    """Apply column-wise attributes back onto per-element attribute dicts.

    ``index_to_key`` maps an integer index to the element key; ``target`` maps element key to
    the mutable attribute dict to update.
    """
    for col in columns:
        for idx, value in _read_column(col):
            target[index_to_key[idx]][col.name] = value


# =============================================================================
# Point
# =============================================================================


@pb_serializer(Point)
def point_to_pb(obj: Point) -> geometry_pb2.PointData:
    """
    Convert a COMPAS Point to protobuf message.

    Parameters
    ----------
    obj : Point
        The COMPAS Point object to serialize.

    Returns
    -------
    geometry_pb2.PointData
        The protobuf message representing the Point.
    """
    proto_data = geometry_pb2.PointData()
    _fill_point_data(proto_data, obj)
    return proto_data


@pb_deserializer(geometry_pb2.PointData)
def point_from_pb(proto_data: geometry_pb2.PointData) -> Point:
    """
    Convert a protobuf message to COMPAS Point.

    Parameters
    ----------
    proto_data : geometry_pb2.PointData
        The protobuf message representing a Point.

    Returns
    -------
    Point
        The deserialized COMPAS Point object.
    """
    result = Point(x=proto_data.x, y=proto_data.y, z=proto_data.z, name=(proto_data.name or None))
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Line
# =============================================================================


@pb_serializer(Line)
def line_to_pb(line_obj: Line) -> geometry_pb2.LineData:
    """
    Convert a COMPAS Line to protobuf message.

    Parameters
    ----------
    line_obj : Line
        The COMPAS Line object to serialize.

    Returns
    -------
    geometry_pb2.LineData
        The protobuf message representing the Line.
    """
    proto_data = geometry_pb2.LineData()
    if line_obj._guid is not None:
        proto_data.guid = str(line_obj._guid)
    if line_obj._name is not None:
        proto_data.name = line_obj.name

    _fill_point_data(proto_data.start, line_obj.start)
    _fill_point_data(proto_data.end, line_obj.end)

    return proto_data


@pb_deserializer(geometry_pb2.LineData)
def line_from_pb(proto_data: geometry_pb2.LineData) -> Line:
    """
    Convert a protobuf message to COMPAS Line.

    Parameters
    ----------
    proto_data : geometry_pb2.LineData
        The protobuf message representing a Line.

    Returns
    -------
    Line
        The deserialized COMPAS Line object.
    """
    result = Line(
        start=(proto_data.start.x, proto_data.start.y, proto_data.start.z),
        end=(proto_data.end.x, proto_data.end.y, proto_data.end.z),
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Vector
# =============================================================================


@pb_serializer(Vector)
def vector_to_pb(obj: Vector) -> geometry_pb2.VectorData:
    """
    Convert a COMPAS Vector to protobuf message.

    Parameters
    ----------
    obj : Vector
        The COMPAS Vector object to serialize.

    Returns
    -------
    geometry_pb2.VectorData
        The protobuf message representing the Vector.
    """
    proto_data = geometry_pb2.VectorData()
    _fill_vector_data(proto_data, obj)
    return proto_data


@pb_deserializer(geometry_pb2.VectorData)
def vector_from_pb(proto_data: geometry_pb2.VectorData) -> Vector:
    """
    Convert a protobuf message to COMPAS Vector.

    Parameters
    ----------
    proto_data : geometry_pb2.VectorData
        The protobuf message representing a Vector.

    Returns
    -------
    Vector
        The deserialized COMPAS Vector object.
    """
    result = Vector(x=proto_data.x, y=proto_data.y, z=proto_data.z, name=(proto_data.name or None))
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Frame
# =============================================================================


@pb_serializer(Frame)
def frame_to_pb(frame_obj: Frame) -> geometry_pb2.FrameData:
    """
    Convert a COMPAS Frame to protobuf message.

    Parameters
    ----------
    frame_obj : Frame
        The COMPAS Frame object to serialize.

    Returns
    -------
    geometry_pb2.FrameData
        The protobuf message representing the Frame.
    """
    proto_data = geometry_pb2.FrameData()
    _fill_frame_data(proto_data, frame_obj)
    return proto_data


@pb_deserializer(geometry_pb2.FrameData)
def frame_from_pb(proto_data: geometry_pb2.FrameData) -> Frame:
    """
    Convert a protobuf message to COMPAS Frame.

    Parameters
    ----------
    proto_data : geometry_pb2.FrameData
        The protobuf message representing a Frame.

    Returns
    -------
    Frame
        The deserialized COMPAS Frame object.
    """
    # Frame copies and normalizes its inputs. Passing freshly constructed Point/Vector
    # objects here would therefore allocate one Point and two Vectors only to have the
    # constructor immediately replace them. Coordinates preserve the same result while
    # avoiding those temporary objects, which matters for large frame collections.
    result = Frame(*_frame_components(proto_data), name=(proto_data.name or None))
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Mesh
# =============================================================================


@pb_serializer(Mesh)
def mesh_to_pb(mesh: Mesh) -> datastructures_pb2.MeshData:
    """Convert a COMPAS Mesh to protobuf message.

    Parameters
    ----------
    mesh
        The COMPAS Mesh object to serialize.

    Returns
    -------
    datastructures_pb2.MeshData
        The protobuf message representing the Mesh.
    """
    proto_data = datastructures_pb2.MeshData()
    if mesh._guid is not None:
        proto_data.guid = str(mesh._guid)
    if mesh._name is not None:
        proto_data.name = mesh.name or "Mesh"

    # Vertices as a flat coordinate array (3 doubles per vertex) instead of a message per vertex.
    # Read x/y/z straight from the vertex attribute dicts and fill the packed field in one extend,
    # avoiding a vertex_coordinates() call and a proto call per vertex. add_vertex only stores the
    # keys it was passed, so a vertex may rely on the class defaults for any of x/y/z; those are
    # hoisted out of the loop here because this array is the geometry and must hold the effective
    # coordinates (unlike the attribute columns, which travel alongside the defaults themselves).
    vertex_defaults = mesh.default_vertex_attributes
    default_x = vertex_defaults.get("x", 0.0)
    default_y = vertex_defaults.get("y", 0.0)
    default_z = vertex_defaults.get("z", 0.0)
    index_map = {}  # vertex_key → index
    vertex_keys = []
    coords = []
    for index, (key, attr) in enumerate(mesh.vertex.items()):
        coords.append(attr.get("x", default_x))
        coords.append(attr.get("y", default_y))
        coords.append(attr.get("z", default_z))
        index_map[key] = index
        vertex_keys.append(key)
    proto_data.vertices.extend(coords)

    # Faces in CSR form: concatenated indices + per-face vertex counts.
    face_keys = []
    face_vertices = []
    face_sizes = []
    for fkey in mesh.faces():
        indices = [index_map[vkey] for vkey in mesh.face_vertices(fkey)]
        face_vertices.extend(indices)
        face_sizes.append(len(indices))
        face_keys.append(fkey)
    proto_data.face_vertices.extend(face_vertices)
    proto_data.face_sizes.extend(face_sizes)

    # Defaults + top-level attributes as inline maps (empty ones cost 0 bytes).
    _fill_attr_map(proto_data.attributes, mesh.attributes)
    _fill_attr_map(proto_data.default_edge_attributes, mesh.default_edge_attributes)
    _fill_attr_map(proto_data.default_face_attributes, mesh.default_face_attributes)
    _fill_attr_map(proto_data.default_vertex_attributes, mesh.default_vertex_attributes)

    # Per-element attributes stored column-wise.
    _fill_attribute_columns(
        proto_data.vertex_attribute_columns,
        [mesh.vertex[k] for k in vertex_keys],
        exclude=_COORD_KEYS,
    )
    _fill_attribute_columns(proto_data.face_attribute_columns, [mesh.facedata.get(k, {}) for k in face_keys])
    edge_items = [(k, v) for k, v in mesh.edgedata.items() if v]
    for key, _ in edge_items:
        proto_data.edge_keys.append(_serializer_any(key))
    _fill_attribute_columns(proto_data.edge_attribute_columns, [v for _, v in edge_items])

    return proto_data


@pb_deserializer(datastructures_pb2.MeshData)
def mesh_from_pb(proto_data: datastructures_pb2.MeshData) -> Mesh:
    """
    Convert a protobuf message to COMPAS Mesh.

    Parameters
    ----------
    proto_data : datastructures_pb2.MeshData
        The protobuf message representing a Mesh.

    Returns
    -------
    Mesh
        The deserialized COMPAS Mesh object.
    """
    mesh = Mesh(name=(proto_data.name or None))
    vertex_map = []

    # Flat coordinate array: consume 3 doubles (x, y, z) per vertex.
    coords = proto_data.vertices
    for i in range(0, len(coords), 3):
        key = mesh.add_vertex(x=coords[i], y=coords[i + 1], z=coords[i + 2])
        vertex_map.append(key)

    face_map = []
    offset = 0
    for size in proto_data.face_sizes:
        indices = [vertex_map[i] for i in proto_data.face_vertices[offset : offset + size]]
        face_map.append(mesh.add_face(indices))
        offset += size

    if proto_data.guid:
        mesh._guid = UUID(proto_data.guid)
    mesh.default_edge_attributes.update(_read_attr_map(proto_data.default_edge_attributes))
    mesh.default_face_attributes.update(_read_attr_map(proto_data.default_face_attributes))
    mesh.default_vertex_attributes.update(_read_attr_map(proto_data.default_vertex_attributes))
    mesh.attributes.update(_read_attr_map(proto_data.attributes))

    # Per-element attributes, column-wise.
    _read_attribute_columns(proto_data.vertex_attribute_columns, vertex_map, mesh.vertex)
    for fkey in face_map:
        mesh.facedata.setdefault(fkey, {})
    _read_attribute_columns(proto_data.face_attribute_columns, face_map, mesh.facedata)
    edge_keys = [_deserialize_any(k) for k in proto_data.edge_keys]
    for key in edge_keys:
        mesh.edgedata.setdefault(key, {})
    _read_attribute_columns(proto_data.edge_attribute_columns, edge_keys, mesh.edgedata)

    return mesh


# =============================================================================
# Circle
# =============================================================================


@pb_serializer(Circle)
def circle_to_pb(circle: Circle) -> geometry_pb2.CircleData:
    """
    Convert a COMPAS Circle to protobuf message.

    Parameters
    ----------
    circle : Circle
        The COMPAS Circle object to serialize.

    Returns
    -------
    geometry_pb2.CircleData
        The protobuf message representing the Circle.
    """
    proto_data = geometry_pb2.CircleData()
    if circle._guid is not None:
        proto_data.guid = str(circle._guid)
    if circle._name is not None:
        proto_data.name = circle.name
    proto_data.radius = circle.radius
    _fill_frame_data(proto_data.frame, circle.frame)
    return proto_data


@pb_deserializer(geometry_pb2.CircleData)
def circle_from_pb(proto_data: geometry_pb2.CircleData) -> Circle:
    """
    Convert a protobuf message to COMPAS Circle.

    Parameters
    ----------
    proto_data : geometry_pb2.CircleData
        The protobuf message representing a Circle.

    Returns
    -------
    Circle
        The deserialized COMPAS Circle object.
    """
    result = Circle(radius=proto_data.radius, frame=frame_from_pb(proto_data.frame), name=(proto_data.name or None))
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Plane
# =============================================================================


@pb_serializer(Plane)
def plane_to_pb(plane: Plane) -> geometry_pb2.PlaneData:
    """
    Convert a COMPAS Plane to protobuf message.

    Parameters
    ----------
    plane : Plane
        The COMPAS Plane object to serialize.

    Returns
    -------
    geometry_pb2.PlaneData
        The protobuf message representing the Plane.
    """
    proto_data = geometry_pb2.PlaneData()
    if plane._guid is not None:
        proto_data.guid = str(plane._guid)
    if plane._name is not None:
        proto_data.name = plane.name

    _fill_point_data(proto_data.point, plane.point)
    _fill_vector_data(proto_data.normal, plane.normal)

    return proto_data


@pb_deserializer(geometry_pb2.PlaneData)
def plane_from_pb(proto_data: geometry_pb2.PlaneData) -> Plane:
    """
    Convert a protobuf message to COMPAS Plane.

    Parameters
    ----------
    proto_data : geometry_pb2.PlaneData
        The protobuf message representing a Plane.

    Returns
    -------
    Plane
        The deserialized COMPAS Plane object.
    """
    result = Plane(
        point=(proto_data.point.x, proto_data.point.y, proto_data.point.z),
        normal=(proto_data.normal.x, proto_data.normal.y, proto_data.normal.z),
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Polygon
# =============================================================================


@pb_serializer(Polygon)
def polygon_to_pb(polygon: Polygon) -> geometry_pb2.PolygonData:
    """
    Convert a COMPAS Polygon to protobuf message.

    Parameters
    ----------
    polygon : Polygon
        The COMPAS Polygon object to serialize.

    Returns
    -------
    geometry_pb2.PolygonData
        The protobuf message representing the Polygon.
    """
    proto_data = geometry_pb2.PolygonData()
    if polygon._guid is not None:
        proto_data.guid = str(polygon._guid)
    if polygon._name is not None:
        proto_data.name = polygon.name

    _extend_flat_points(proto_data.points, polygon.points)

    return proto_data


@pb_deserializer(geometry_pb2.PolygonData)
def polygon_from_pb(proto_data: geometry_pb2.PolygonData) -> Polygon:
    """
    Convert a protobuf message to COMPAS Polygon.

    Parameters
    ----------
    proto_data : geometry_pb2.PolygonData
        The protobuf message representing a Polygon.

    Returns
    -------
    Polygon
        The deserialized COMPAS Polygon object.
    """
    points = _flat_points_to_lists(proto_data.points)
    result = Polygon(points=points, name=(proto_data.name or None))
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Box
# =============================================================================


@pb_serializer(Box)
def box_to_pb(box: Box) -> geometry_pb2.BoxData:
    """
    Convert a COMPAS Box to protobuf message.

    Parameters
    ----------
    box : Box
        The COMPAS Box object to serialize.

    Returns
    -------
    geometry_pb2.BoxData
        The protobuf message representing the Box.
    """
    proto_data = geometry_pb2.BoxData()
    if box._guid is not None:
        proto_data.guid = str(box._guid)
    if box._name is not None:
        proto_data.name = box.name
    proto_data.xsize = box.xsize
    proto_data.ysize = box.ysize
    proto_data.zsize = box.zsize

    _fill_frame_data(proto_data.frame, box.frame)

    return proto_data


@pb_deserializer(geometry_pb2.BoxData)
def box_from_pb(proto_data: geometry_pb2.BoxData) -> Box:
    """
    Convert a protobuf message to COMPAS Box.

    Parameters
    ----------
    proto_data : geometry_pb2.BoxData
        The protobuf message representing a Box.

    Returns
    -------
    Box
        The deserialized COMPAS Box object.
    """
    result = Box(
        frame=frame_from_pb(proto_data.frame),
        xsize=proto_data.xsize,
        ysize=proto_data.ysize,
        zsize=proto_data.zsize,
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Arc
# =============================================================================


@pb_serializer(Arc)
def arc_to_pb(arc: Arc) -> geometry_pb2.ArcData:
    """
    Convert a COMPAS Arc to protobuf message.

    Parameters
    ----------
    arc : Arc
        The COMPAS Arc object to serialize.

    Returns
    -------
    geometry_pb2.ArcData
        The protobuf message representing the Arc.
    """
    proto_data = geometry_pb2.ArcData()
    if arc._guid is not None:
        proto_data.guid = str(arc._guid)
    if arc._name is not None:
        proto_data.name = arc.name
    proto_data.start_angle = arc.start_angle
    proto_data.end_angle = arc.end_angle

    # Arc.circle is a derived property that constructs and normalizes a new Circle and
    # Frame on every access. Encode the equivalent radius/frame fields directly.
    proto_data.circle.radius = arc.radius
    _fill_frame_data(proto_data.circle.frame, arc.frame)

    return proto_data


@pb_deserializer(geometry_pb2.ArcData)
def arc_from_pb(proto_data: geometry_pb2.ArcData) -> Arc:
    """
    Convert a protobuf message to COMPAS Arc.

    Parameters
    ----------
    proto_data : geometry_pb2.ArcData
        The protobuf message representing an Arc.

    Returns
    -------
    Arc
        The deserialized COMPAS Arc object.
    """
    result = Arc(
        radius=proto_data.circle.radius,
        start_angle=proto_data.start_angle,
        end_angle=proto_data.end_angle,
        frame=frame_from_pb(proto_data.circle.frame),
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Sphere
# =============================================================================


@pb_serializer(Sphere)
def sphere_to_pb(sphere: Sphere) -> geometry_pb2.SphereData:
    """
    Convert a COMPAS Sphere to protobuf message.

    Parameters
    ----------
    sphere : Sphere
        The COMPAS Sphere object to serialize.

    Returns
    -------
    geometry_pb2.SphereData
        The protobuf message representing the Sphere.
    """
    proto_data = geometry_pb2.SphereData()
    if sphere._guid is not None:
        proto_data.guid = str(sphere._guid)
    if sphere._name is not None:
        proto_data.name = sphere.name
    proto_data.radius = sphere.radius

    _fill_frame_data(proto_data.frame, sphere.frame)

    return proto_data


@pb_deserializer(geometry_pb2.SphereData)
def sphere_from_pb(proto_data: geometry_pb2.SphereData) -> Sphere:
    """
    Convert a protobuf message to COMPAS Sphere.

    Parameters
    ----------
    proto_data : geometry_pb2.SphereData
        The protobuf message representing a Sphere.

    Returns
    -------
    Sphere
        The deserialized COMPAS Sphere object.
    """
    result = Sphere(radius=proto_data.radius, frame=frame_from_pb(proto_data.frame), name=(proto_data.name or None))
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Cylinder
# =============================================================================


@pb_serializer(Cylinder)
def cylinder_to_pb(cylinder: Cylinder) -> geometry_pb2.CylinderData:
    """
    Convert a COMPAS Cylinder to protobuf message.

    Parameters
    ----------
    cylinder : Cylinder
        The COMPAS Cylinder object to serialize.

    Returns
    -------
    geometry_pb2.CylinderData
        The protobuf message representing the Cylinder.
    """
    proto_data = geometry_pb2.CylinderData()
    if cylinder._guid is not None:
        proto_data.guid = str(cylinder._guid)
    if cylinder._name is not None:
        proto_data.name = cylinder.name
    proto_data.radius = cylinder.radius
    proto_data.height = cylinder.height

    _fill_frame_data(proto_data.frame, cylinder.frame)

    return proto_data


@pb_deserializer(geometry_pb2.CylinderData)
def cylinder_from_pb(proto_data: geometry_pb2.CylinderData) -> Cylinder:
    """
    Convert a protobuf message to COMPAS Cylinder.

    Parameters
    ----------
    proto_data : geometry_pb2.CylinderData
        The protobuf message representing a Cylinder.

    Returns
    -------
    Cylinder
        The deserialized COMPAS Cylinder object.
    """
    result = Cylinder(
        radius=proto_data.radius,
        height=proto_data.height,
        frame=frame_from_pb(proto_data.frame),
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Cone
# =============================================================================


@pb_serializer(Cone)
def cone_to_pb(cone: Cone) -> geometry_pb2.ConeData:
    """
    Convert a COMPAS Cone to protobuf message.

    Parameters
    ----------
    cone : Cone
        The COMPAS Cone object to serialize.

    Returns
    -------
    geometry_pb2.ConeData
        The protobuf message representing the Cone.
    """
    proto_data = geometry_pb2.ConeData()
    if cone._guid is not None:
        proto_data.guid = str(cone._guid)
    if cone._name is not None:
        proto_data.name = cone.name
    proto_data.radius = cone.radius
    proto_data.height = cone.height

    _fill_frame_data(proto_data.frame, cone.frame)

    return proto_data


@pb_deserializer(geometry_pb2.ConeData)
def cone_from_pb(proto_data: geometry_pb2.ConeData) -> Cone:
    """
    Convert a protobuf message to COMPAS Cone.

    Parameters
    ----------
    proto_data : geometry_pb2.ConeData
        The protobuf message representing a Cone.

    Returns
    -------
    Cone
        The deserialized COMPAS Cone object.
    """
    result = Cone(
        radius=proto_data.radius,
        height=proto_data.height,
        frame=frame_from_pb(proto_data.frame),
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Torus
# =============================================================================


@pb_serializer(Torus)
def torus_to_pb(torus: Torus) -> geometry_pb2.TorusData:
    """
    Convert a COMPAS Torus to protobuf message.

    Parameters
    ----------
    torus : Torus
        The COMPAS Torus object to serialize.

    Returns
    -------
    geometry_pb2.TorusData
        The protobuf message representing the Torus.
    """
    proto_data = geometry_pb2.TorusData()
    if torus._guid is not None:
        proto_data.guid = str(torus._guid)
    if torus._name is not None:
        proto_data.name = torus.name
    proto_data.radius_axis = torus.radius_axis
    proto_data.radius_pipe = torus.radius_pipe

    _fill_frame_data(proto_data.frame, torus.frame)

    return proto_data


@pb_deserializer(geometry_pb2.TorusData)
def torus_from_pb(proto_data: geometry_pb2.TorusData) -> Torus:
    """
    Convert a protobuf message to COMPAS Torus.

    Parameters
    ----------
    proto_data : geometry_pb2.TorusData
        The protobuf message representing a Torus.

    Returns
    -------
    Torus
        The deserialized COMPAS Torus object.
    """
    result = Torus(
        radius_axis=proto_data.radius_axis,
        radius_pipe=proto_data.radius_pipe,
        frame=frame_from_pb(proto_data.frame),
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Ellipse
# =============================================================================


@pb_serializer(Ellipse)
def ellipse_to_pb(ellipse: Ellipse) -> geometry_pb2.EllipseData:
    """
    Convert a COMPAS Ellipse to protobuf message.

    Parameters
    ----------
    ellipse : Ellipse
        The COMPAS Ellipse object to serialize.

    Returns
    -------
    geometry_pb2.EllipseData
        The protobuf message representing the Ellipse.
    """
    proto_data = geometry_pb2.EllipseData()
    if ellipse._guid is not None:
        proto_data.guid = str(ellipse._guid)
    if ellipse._name is not None:
        proto_data.name = ellipse.name
    proto_data.major = ellipse.major
    proto_data.minor = ellipse.minor

    _fill_frame_data(proto_data.frame, ellipse.frame)

    return proto_data


@pb_deserializer(geometry_pb2.EllipseData)
def ellipse_from_pb(proto_data: geometry_pb2.EllipseData) -> Ellipse:
    """
    Convert a protobuf message to COMPAS Ellipse.

    Parameters
    ----------
    proto_data : geometry_pb2.EllipseData
        The protobuf message representing an Ellipse.

    Returns
    -------
    Ellipse
        The deserialized COMPAS Ellipse object.
    """
    result = Ellipse(
        major=proto_data.major,
        minor=proto_data.minor,
        frame=frame_from_pb(proto_data.frame),
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Polyline
# =============================================================================


@pb_serializer(Polyline)
def polyline_to_pb(polyline: Polyline) -> geometry_pb2.PolylineData:
    """
    Convert a COMPAS Polyline to protobuf message.

    Parameters
    ----------
    polyline : Polyline
        The COMPAS Polyline object to serialize.

    Returns
    -------
    geometry_pb2.PolylineData
        The protobuf message representing the Polyline.
    """
    proto_data = geometry_pb2.PolylineData()
    if polyline._guid is not None:
        proto_data.guid = str(polyline._guid)
    if polyline._name is not None:
        proto_data.name = polyline.name

    _extend_flat_points(proto_data.points, polyline.points)

    return proto_data


@pb_deserializer(geometry_pb2.PolylineData)
def polyline_from_pb(proto_data: geometry_pb2.PolylineData) -> Polyline:
    """
    Convert a protobuf message to COMPAS Polyline.

    Parameters
    ----------
    proto_data : geometry_pb2.PolylineData
        The protobuf message representing a Polyline.

    Returns
    -------
    Polyline
        The deserialized COMPAS Polyline object.
    """
    points = _flat_points_to_lists(proto_data.points)
    result = Polyline(points=points, name=(proto_data.name or None))
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Pointcloud
# =============================================================================


@pb_serializer(Pointcloud)
def pointcloud_to_pb(pointcloud: Pointcloud) -> geometry_pb2.PointcloudData:
    """
    Convert a COMPAS Pointcloud to protobuf message.

    Parameters
    ----------
    pointcloud : Pointcloud
        The COMPAS Pointcloud object to serialize.

    Returns
    -------
    geometry_pb2.PointcloudData
        The protobuf message representing the Pointcloud.
    """
    proto_data = geometry_pb2.PointcloudData()
    if pointcloud._guid is not None:
        proto_data.guid = str(pointcloud._guid)
    if pointcloud._name is not None:
        proto_data.name = pointcloud.name

    _extend_flat_points(proto_data.points, pointcloud.points)

    return proto_data


@pb_deserializer(geometry_pb2.PointcloudData)
def pointcloud_from_pb(proto_data: geometry_pb2.PointcloudData) -> Pointcloud:
    """
    Convert a protobuf message to COMPAS Pointcloud.

    Parameters
    ----------
    proto_data : geometry_pb2.PointcloudData
        The protobuf message representing a Pointcloud.

    Returns
    -------
    Pointcloud
        The deserialized COMPAS Pointcloud object.
    """
    points = _flat_points_to_lists(proto_data.points)
    result = Pointcloud(points=points, name=(proto_data.name or None))
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Gaussian splats
# =============================================================================


@pb_serializer(GaussianSplats)
def gaussian_splats_to_pb(splats: GaussianSplats) -> geometry_pb2.GaussianSplatsData:
    """
    Convert COMPAS Gaussian splats to protobuf message.

    Parameters
    ----------
    splats : GaussianSplats
        The COMPAS Gaussian splats to serialize.

    Returns
    -------
    geometry_pb2.GaussianSplatsData
        The protobuf message, with the attributes of the splats as flat arrays.

    Notes
    -----
    Positions are stored as doubles and the other attributes as single-precision floats,
    the precision in which splats read from PLY and SPZ files hold them. To send the
    compact, lossy SPZ form instead, serialize [`SpzSplats`][compas_pb.spz.SpzSplats].
    """
    import numpy as np

    proto_data = geometry_pb2.GaussianSplatsData(degree=splats.degree, antialiased=splats.antialiased)
    if splats._guid is not None:
        proto_data.guid = str(splats._guid)
    if splats._name is not None:
        proto_data.name = splats.name
    proto_data.positions.extend(np.asarray(splats.positions, dtype=np.float64).ravel())
    proto_data.scales.extend(np.asarray(splats.scales, dtype=np.float32).ravel())
    proto_data.rotations.extend(np.asarray(splats.rotations, dtype=np.float32).ravel())
    proto_data.opacities.extend(np.asarray(splats.opacities, dtype=np.float32).ravel())
    proto_data.sh.extend(np.asarray(splats.sh, dtype=np.float32).ravel())
    return proto_data


@pb_deserializer(geometry_pb2.GaussianSplatsData)
def gaussian_splats_from_pb(proto_data: geometry_pb2.GaussianSplatsData) -> GaussianSplats:
    """
    Convert a protobuf message to COMPAS Gaussian splats.

    Parameters
    ----------
    proto_data : geometry_pb2.GaussianSplatsData
        The protobuf message representing Gaussian splats.

    Returns
    -------
    GaussianSplats
        The deserialized COMPAS Gaussian splats.
    """
    import numpy as np

    count = len(proto_data.positions) // 3
    coefficients = (proto_data.degree + 1) ** 2
    result = GaussianSplats(
        positions=np.array(proto_data.positions, dtype=np.float64).reshape(count, 3),
        scales=np.array(proto_data.scales, dtype=np.float32).reshape(count, 3),
        rotations=np.array(proto_data.rotations, dtype=np.float32).reshape(count, 4),
        opacities=np.array(proto_data.opacities, dtype=np.float32).reshape(count),
        sh=np.array(proto_data.sh, dtype=np.float32).reshape(count, coefficients, 3),
        antialiased=proto_data.antialiased,
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


@pb_serializer(SpzSplats)
def spz_splats_to_pb(splats: SpzSplats) -> geometry_pb2.SpzData:
    """
    Convert SPZ splats to protobuf message, carrying the SPZ bytes unchanged.

    Parameters
    ----------
    splats : SpzSplats
        The SPZ splats to serialize.

    Returns
    -------
    geometry_pb2.SpzData
        The protobuf message.
    """
    proto_data = geometry_pb2.SpzData(data=splats.data)
    if splats.guid is not None:
        proto_data.guid = str(splats.guid)
    if splats.name is not None:
        proto_data.name = splats.name
    return proto_data


@pb_deserializer(geometry_pb2.SpzData)
def spz_splats_from_pb(proto_data: geometry_pb2.SpzData) -> SpzSplats:
    """
    Convert a protobuf message to SPZ splats, without decoding the SPZ bytes.

    Parameters
    ----------
    proto_data : geometry_pb2.SpzData
        The protobuf message representing SPZ splats.

    Returns
    -------
    SpzSplats
        The SPZ splats. Decode them with [`SpzSplats.to_splats`][compas_pb.spz.SpzSplats.to_splats].
    """
    return SpzSplats(proto_data.data, name=(proto_data.name or None), guid=(UUID(proto_data.guid) if proto_data.guid else None))


# =============================================================================
# Transformation
# =============================================================================


@pb_serializer(Transformation)
def transformation_to_pb(transformation: Transformation) -> geometry_pb2.TransformationData:
    """
    Convert a COMPAS Transformation to protobuf message.

    Parameters
    ----------
    transformation : Transformation
        The COMPAS Transformation object to serialize.

    Returns
    -------
    geometry_pb2.TransformationData
        The protobuf message representing the Transformation.
    """
    proto_data = geometry_pb2.TransformationData()
    if transformation._guid is not None:
        proto_data.guid = str(transformation._guid)
    if transformation._name is not None:
        proto_data.name = transformation.name

    _extend_matrix(proto_data.matrix, transformation.matrix)

    return proto_data


@pb_deserializer(geometry_pb2.TransformationData)
def transformation_from_pb(proto_data: geometry_pb2.TransformationData) -> Transformation:
    """
    Convert a protobuf message to COMPAS Transformation.

    Parameters
    ----------
    proto_data : geometry_pb2.TransformationData
        The protobuf message representing a Transformation.

    Returns
    -------
    Transformation
        The deserialized COMPAS Transformation object.
    """
    result = Transformation.from_matrix(_matrix_from_pb(proto_data.matrix))
    result.name = proto_data.name
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Translation
# =============================================================================


@pb_serializer(Translation)
def translation_to_pb(translation: Translation) -> geometry_pb2.TranslationData:
    """
    Convert a COMPAS Translation to protobuf message.

    Parameters
    ----------
    translation : Translation
        The COMPAS Translation object to serialize.

    Returns
    -------
    geometry_pb2.TranslationData
        The protobuf message representing the Translation.
    """
    proto_data = geometry_pb2.TranslationData()
    if translation._guid is not None:
        proto_data.guid = str(translation._guid)
    if translation._name is not None:
        proto_data.name = translation.name

    matrix = translation.matrix
    proto_data.translation_vector.x = matrix[0][3]
    proto_data.translation_vector.y = matrix[1][3]
    proto_data.translation_vector.z = matrix[2][3]

    return proto_data


@pb_deserializer(geometry_pb2.TranslationData)
def translation_from_pb(proto_data: geometry_pb2.TranslationData) -> Translation:
    """
    Convert a protobuf message to COMPAS Translation.

    Parameters
    ----------
    proto_data : geometry_pb2.TranslationData
        The protobuf message representing a Translation.

    Returns
    -------
    Translation
        The deserialized COMPAS Translation object.
    """
    vector = proto_data.translation_vector
    result = Translation.from_vector((vector.x, vector.y, vector.z))
    result.name = proto_data.name
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Rotation
# =============================================================================


@pb_serializer(Rotation)
def rotation_to_pb(rotation: Rotation) -> geometry_pb2.RotationData:
    """
    Convert a COMPAS Rotation to protobuf message.

    Parameters
    ----------
    rotation : Rotation
        The COMPAS Rotation object to serialize.

    Returns
    -------
    geometry_pb2.RotationData
        The protobuf message representing the Rotation.
    """
    proto_data = geometry_pb2.RotationData()
    if rotation._guid is not None:
        proto_data.guid = str(rotation._guid)
    if rotation._name is not None:
        proto_data.name = rotation.name

    # Store the 4x4 matrix directly (flattened) for an exact round-trip. Encoding axis+angle
    # instead would recompute the matrix on load and lose ~1e-16.
    _extend_matrix(proto_data.matrix, rotation.matrix)

    return proto_data


@pb_deserializer(geometry_pb2.RotationData)
def rotation_from_pb(proto_data: geometry_pb2.RotationData) -> Rotation:
    """
    Convert a protobuf message to COMPAS Rotation.

    Parameters
    ----------
    proto_data : geometry_pb2.RotationData
        The protobuf message representing a Rotation.

    Returns
    -------
    Rotation
        The deserialized COMPAS Rotation object.
    """
    result = Rotation.from_matrix(_matrix_from_pb(proto_data.matrix))
    if proto_data.name:
        result.name = proto_data.name
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Capsule
# =============================================================================


@pb_serializer(Capsule)
def capsule_to_pb(capsule: Capsule) -> geometry_pb2.CapsuleData:
    """
    Convert a COMPAS Capsule to protobuf message.

    Parameters
    ----------
    capsule : Capsule
        The COMPAS Capsule object to serialize.

    Returns
    -------
    geometry_pb2.CapsuleData
        The protobuf message representing the Capsule.
    """
    proto_data = geometry_pb2.CapsuleData()
    if capsule._guid is not None:
        proto_data.guid = str(capsule._guid)
    if capsule._name is not None:
        proto_data.name = capsule.name
    proto_data.radius = capsule.radius
    proto_data.height = capsule.height

    _fill_frame_data(proto_data.frame, capsule.frame)

    return proto_data


@pb_deserializer(geometry_pb2.CapsuleData)
def capsule_from_pb(proto_data: geometry_pb2.CapsuleData) -> Capsule:
    """
    Convert a protobuf message to COMPAS Capsule.

    Parameters
    ----------
    proto_data : geometry_pb2.CapsuleData
        The protobuf message representing a Capsule.

    Returns
    -------
    Capsule
        The deserialized COMPAS Capsule object.
    """
    result = Capsule(
        radius=proto_data.radius,
        height=proto_data.height,
        frame=frame_from_pb(proto_data.frame),
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Quaternion
# =============================================================================


@pb_serializer(Quaternion)
def quaternion_to_pb(quaternion: Quaternion) -> geometry_pb2.QuaternionData:
    """
    Convert a COMPAS Quaternion to protobuf message.

    Parameters
    ----------
    quaternion : Quaternion
        The COMPAS Quaternion object to serialize.

    Returns
    -------
    geometry_pb2.QuaternionData
        The protobuf message representing the Quaternion.
    """
    proto_data = geometry_pb2.QuaternionData()
    if quaternion._guid is not None:
        proto_data.guid = str(quaternion._guid)
    if quaternion._name is not None:
        proto_data.name = quaternion.name
    proto_data.w = quaternion.w
    proto_data.x = quaternion.x
    proto_data.y = quaternion.y
    proto_data.z = quaternion.z

    return proto_data


@pb_deserializer(geometry_pb2.QuaternionData)
def quaternion_from_pb(proto_data: geometry_pb2.QuaternionData) -> Quaternion:
    """
    Convert a protobuf message to COMPAS Quaternion.

    Parameters
    ----------
    proto_data : geometry_pb2.QuaternionData
        The protobuf message representing a Quaternion.

    Returns
    -------
    Quaternion
        The deserialized COMPAS Quaternion object.
    """
    result = Quaternion(w=proto_data.w, x=proto_data.x, y=proto_data.y, z=proto_data.z, name=(proto_data.name or None))
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Scale
# =============================================================================


@pb_serializer(Scale)
def scale_to_pb(scale: Scale) -> geometry_pb2.ScaleData:
    """
    Convert a COMPAS Scale to protobuf message.

    Parameters
    ----------
    scale : Scale
        The COMPAS Scale object to serialize.

    Returns
    -------
    geometry_pb2.ScaleData
        The protobuf message representing the Scale.
    """
    proto_data = geometry_pb2.ScaleData()
    if scale._guid is not None:
        proto_data.guid = str(scale._guid)
    if scale._name is not None:
        proto_data.name = scale.name

    _extend_matrix(proto_data.matrix, scale.matrix)

    return proto_data


@pb_deserializer(geometry_pb2.ScaleData)
def scale_from_pb(proto_data: geometry_pb2.ScaleData) -> Scale:
    """
    Convert a protobuf message to COMPAS Scale.

    Parameters
    ----------
    proto_data : geometry_pb2.ScaleData
        The protobuf message representing a Scale.

    Returns
    -------
    Scale
        The deserialized COMPAS Scale object.
    """
    result = Scale.from_matrix(_matrix_from_pb(proto_data.matrix))
    result.name = proto_data.name
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Reflection
# =============================================================================


@pb_serializer(Reflection)
def reflection_to_pb(reflection: Reflection) -> geometry_pb2.ReflectionData:
    """
    Convert a COMPAS Reflection to protobuf message.

    Parameters
    ----------
    reflection : Reflection
        The COMPAS Reflection object to serialize.

    Returns
    -------
    geometry_pb2.ReflectionData
        The protobuf message representing the Reflection.
    """
    proto_data = geometry_pb2.ReflectionData()
    if reflection._guid is not None:
        proto_data.guid = str(reflection._guid)
    if reflection._name is not None:
        proto_data.name = reflection.name

    _extend_matrix(proto_data.matrix, reflection.matrix)

    return proto_data


@pb_deserializer(geometry_pb2.ReflectionData)
def reflection_from_pb(proto_data: geometry_pb2.ReflectionData) -> Reflection:
    """
    Convert a protobuf message to COMPAS Reflection.

    Parameters
    ----------
    proto_data : geometry_pb2.ReflectionData
        The protobuf message representing a Reflection.

    Returns
    -------
    Reflection
        The deserialized COMPAS Reflection object.
    """
    result = Reflection.from_matrix(_matrix_from_pb(proto_data.matrix))
    result.name = proto_data.name
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Shear
# =============================================================================


@pb_serializer(Shear)
def shear_to_pb(shear: Shear) -> geometry_pb2.ShearData:
    """
    Convert a COMPAS Shear to protobuf message.

    Parameters
    ----------
    shear : Shear
        The COMPAS Shear object to serialize.

    Returns
    -------
    geometry_pb2.ShearData
        The protobuf message representing the Shear.
    """
    proto_data = geometry_pb2.ShearData()
    if shear._guid is not None:
        proto_data.guid = str(shear._guid)
    if shear._name is not None:
        proto_data.name = shear.name

    _extend_matrix(proto_data.matrix, shear.matrix)

    return proto_data


@pb_deserializer(geometry_pb2.ShearData)
def shear_from_pb(proto_data: geometry_pb2.ShearData) -> Shear:
    """
    Convert a protobuf message to COMPAS Shear.

    Parameters
    ----------
    proto_data : geometry_pb2.ShearData
        The protobuf message representing a Shear.

    Returns
    -------
    Shear
        The deserialized COMPAS Shear object.
    """
    result = Shear.from_matrix(_matrix_from_pb(proto_data.matrix))
    result.name = proto_data.name
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Projection
# =============================================================================


@pb_serializer(Projection)
def projection_to_pb(projection: Projection) -> geometry_pb2.ProjectionData:
    """
    Convert a COMPAS Projection to protobuf message.

    Parameters
    ----------
    projection : Projection
        The COMPAS Projection object to serialize.

    Returns
    -------
    geometry_pb2.ProjectionData
        The protobuf message representing the Projection.
    """
    proto_data = geometry_pb2.ProjectionData()
    if projection._guid is not None:
        proto_data.guid = str(projection._guid)
    if projection._name is not None:
        proto_data.name = projection.name

    _extend_matrix(proto_data.matrix, projection.matrix)

    return proto_data


@pb_deserializer(geometry_pb2.ProjectionData)
def projection_from_pb(proto_data: geometry_pb2.ProjectionData) -> Projection:
    """
    Convert a protobuf message to COMPAS Projection.

    Parameters
    ----------
    proto_data : geometry_pb2.ProjectionData
        The protobuf message representing a Projection.

    Returns
    -------
    Projection
        The deserialized COMPAS Projection object.
    """
    result = Projection.from_matrix(_matrix_from_pb(proto_data.matrix))
    result.name = proto_data.name
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Bezier
# =============================================================================


@pb_serializer(Bezier)
def bezier_to_pb(bezier: Bezier) -> geometry_pb2.BezierData:
    """
    Convert a COMPAS Bezier to protobuf message.

    Parameters
    ----------
    bezier : Bezier
        The COMPAS Bezier object to serialize.

    Returns
    -------
    geometry_pb2.BezierData
        The protobuf message representing the Bezier.
    """
    proto_data = geometry_pb2.BezierData()
    if bezier._guid is not None:
        proto_data.guid = str(bezier._guid)
    if bezier._name is not None:
        proto_data.name = bezier.name
    proto_data.degree = bezier.degree

    _extend_flat_points(proto_data.points, bezier.points)

    return proto_data


@pb_deserializer(geometry_pb2.BezierData)
def bezier_from_pb(proto_data: geometry_pb2.BezierData) -> Bezier:
    """
    Convert a protobuf message to COMPAS Bezier.

    Parameters
    ----------
    proto_data : geometry_pb2.BezierData
        The protobuf message representing a Bezier.

    Returns
    -------
    Bezier
        The deserialized COMPAS Bezier object.
    """
    points = _flat_points_to_lists(proto_data.points)
    result = Bezier(points=points, name=(proto_data.name or None))
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Hyperbola
# =============================================================================


@pb_serializer(Hyperbola)
def hyperbola_to_pb(hyperbola: Hyperbola) -> geometry_pb2.HyperbolaData:
    """
    Convert a COMPAS Hyperbola to protobuf message.

    Parameters
    ----------
    hyperbola : Hyperbola
        The COMPAS Hyperbola object to serialize.

    Returns
    -------
    geometry_pb2.HyperbolaData
        The protobuf message representing the Hyperbola.
    """
    proto_data = geometry_pb2.HyperbolaData()
    if hyperbola._guid is not None:
        proto_data.guid = str(hyperbola._guid)
    if hyperbola._name is not None:
        proto_data.name = hyperbola.name
    proto_data.major = hyperbola.major
    proto_data.minor = hyperbola.minor

    _fill_frame_data(proto_data.frame, hyperbola.frame)

    return proto_data


@pb_deserializer(geometry_pb2.HyperbolaData)
def hyperbola_from_pb(proto_data: geometry_pb2.HyperbolaData) -> Hyperbola:
    """
    Convert a protobuf message to COMPAS Hyperbola.

    Parameters
    ----------
    proto_data : geometry_pb2.HyperbolaData
        The protobuf message representing a Hyperbola.

    Returns
    -------
    Hyperbola
        The deserialized COMPAS Hyperbola object.
    """
    result = Hyperbola(
        major=proto_data.major,
        minor=proto_data.minor,
        frame=frame_from_pb(proto_data.frame),
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Parabola
# =============================================================================


@pb_serializer(Parabola)
def parabola_to_pb(parabola: Parabola) -> geometry_pb2.ParabolaData:
    """
    Convert a COMPAS Parabola to protobuf message.

    Parameters
    ----------
    parabola : Parabola
        The COMPAS Parabola object to serialize.

    Returns
    -------
    geometry_pb2.ParabolaData
        The protobuf message representing the Parabola.
    """
    proto_data = geometry_pb2.ParabolaData()
    if parabola._guid is not None:
        proto_data.guid = str(parabola._guid)
    if parabola._name is not None:
        proto_data.name = parabola.name
    proto_data.focal = parabola.focal

    _fill_frame_data(proto_data.frame, parabola.frame)

    return proto_data


@pb_deserializer(geometry_pb2.ParabolaData)
def parabola_from_pb(proto_data: geometry_pb2.ParabolaData) -> Parabola:
    """
    Convert a protobuf message to COMPAS Parabola.

    Parameters
    ----------
    proto_data : geometry_pb2.ParabolaData
        The protobuf message representing a Parabola.

    Returns
    -------
    Parabola
        The deserialized COMPAS Parabola object.
    """
    result = Parabola(focal=proto_data.focal, frame=frame_from_pb(proto_data.frame), name=(proto_data.name or None))
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Polyhedron
# =============================================================================


@pb_serializer(Polyhedron)
def polyhedron_to_pb(polyhedron: Polyhedron) -> datastructures_pb2.PolyhedronData:
    """
    Convert a COMPAS Polyhedron to protobuf message.

    Parameters
    ----------
    polyhedron : Polyhedron
        The COMPAS Polyhedron object to serialize.

    Returns
    -------
    datastructures_pb2.PolyhedronData
        The protobuf message representing the Polyhedron.
    """
    proto_data = datastructures_pb2.PolyhedronData()
    if polyhedron._guid is not None:
        proto_data.guid = str(polyhedron._guid)
    if polyhedron._name is not None:
        proto_data.name = polyhedron.name

    # Add vertices as a flat coordinate array (3 doubles per vertex)
    _extend_flat_points(proto_data.vertices, polyhedron.vertices)

    # Add faces
    for face in polyhedron.faces:
        proto_data.faces.add().vertex_indices.extend(face)

    return proto_data


@pb_deserializer(datastructures_pb2.PolyhedronData)
def polyhedron_from_pb(proto_data: datastructures_pb2.PolyhedronData) -> Polyhedron:
    """
    Convert a protobuf message to COMPAS Polyhedron.

    Parameters
    ----------
    proto_data : datastructures_pb2.PolyhedronData
        The protobuf message representing a Polyhedron.

    Returns
    -------
    Polyhedron
        The deserialized COMPAS Polyhedron object.
    """
    vertices = _flat_points_to_lists(proto_data.vertices)
    faces = []
    for proto_face in proto_data.faces:
        face = list(proto_face.vertex_indices)
        faces.append(face)

    result = Polyhedron(vertices=vertices, faces=faces, name=(proto_data.name or None))
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Graph
# =============================================================================


@pb_serializer(Graph)
def graph_to_pb(graph: Graph) -> datastructures_pb2.GraphData:
    """
    Convert a COMPAS Graph to protobuf message.

    Parameters
    ----------
    graph : Graph
        The COMPAS Graph object to serialize.

    Returns
    -------
    datastructures_pb2.GraphData
        The protobuf message representing the Graph.
    """
    proto_data = datastructures_pb2.GraphData()
    if graph._guid is not None:
        proto_data.guid = str(graph._guid)
    if graph._name is not None:
        proto_data.name = graph.name or "Graph"

    # Nodes: keys stored once, attributes (incl. x/y/z) stored column-wise.
    node_keys = list(graph.nodes())
    node_index = {key: i for i, key in enumerate(node_keys)}
    for key in node_keys:
        if type(key) is int:
            # Integer keys are the common Graph case. Fill the AnyData slot directly
            # instead of allocating a temporary message and running registry dispatch.
            proto_data.node_keys.add().int_value = key
        else:
            proto_data.node_keys.append(_serializer_any(key))
    _fill_attribute_columns(proto_data.node_attributes, [graph.node[k] for k in node_keys])

    # Edges: index pairs into node_keys + columnar edge attributes.
    edge_u = []
    edge_v = []
    edge_attrs = []
    for u, v in graph.edges():
        edge_u.append(node_index[u])
        edge_v.append(node_index[v])
        edge_attrs.append(graph.edge[u][v])
    proto_data.edge_u.extend(edge_u)
    proto_data.edge_v.extend(edge_v)
    _fill_attribute_columns(proto_data.edge_attributes, edge_attrs)

    _fill_attr_map(proto_data.attributes, graph.attributes)
    _fill_attr_map(proto_data.default_node_attributes, graph.default_node_attributes)
    _fill_attr_map(proto_data.default_edge_attributes, graph.default_edge_attributes)

    return proto_data


@pb_deserializer(datastructures_pb2.GraphData)
def graph_from_pb(proto_data: datastructures_pb2.GraphData) -> Graph:
    """
    Convert a protobuf message to COMPAS Graph.

    Parameters
    ----------
    proto_data : datastructures_pb2.GraphData
        The protobuf message representing a Graph.

    Returns
    -------
    Graph
        The deserialized COMPAS Graph object.
    """
    graph = Graph(
        default_node_attributes=_read_attr_map(proto_data.default_node_attributes),
        default_edge_attributes=_read_attr_map(proto_data.default_edge_attributes),
        name=(proto_data.name or None),
    )
    graph.attributes.update(_read_attr_map(proto_data.attributes))

    node_keys = [_deserialize_any(k) for k in proto_data.node_keys]
    for key in node_keys:
        graph.add_node(key=key)
    _read_attribute_columns(proto_data.node_attributes, node_keys, graph.node)

    edge_dicts = []
    for ui, vi in zip(proto_data.edge_u, proto_data.edge_v):
        u, v = node_keys[ui], node_keys[vi]
        graph.add_edge(u, v)
        edge_dicts.append(graph.edge[u][v])
    _read_attribute_columns(proto_data.edge_attributes, list(range(len(edge_dicts))), edge_dicts)

    if proto_data.guid:
        graph._guid = UUID(proto_data.guid)
    return graph


# =============================================================================
# Analytic surfaces
# =============================================================================


@pb_serializer(PlanarSurface)
def planar_surface_to_pb(surface: PlanarSurface) -> geometry_pb2.PlanarSurfaceData:
    """
    Convert a COMPAS PlanarSurface to protobuf message.

    Parameters
    ----------
    surface : PlanarSurface
        The COMPAS PlanarSurface object to serialize.

    Returns
    -------
    geometry_pb2.PlanarSurfaceData
        The protobuf message representing the PlanarSurface.
    """
    proto_data = geometry_pb2.PlanarSurfaceData()
    if surface._guid is not None:
        proto_data.guid = str(surface._guid)
    if surface._name is not None:
        proto_data.name = surface.name
    proto_data.xsize = surface.xsize
    proto_data.ysize = surface.ysize
    _fill_frame_data(proto_data.frame, surface.frame)
    return proto_data


@pb_deserializer(geometry_pb2.PlanarSurfaceData)
def planar_surface_from_pb(proto_data: geometry_pb2.PlanarSurfaceData) -> PlanarSurface:
    """
    Convert a protobuf message to COMPAS PlanarSurface.

    Parameters
    ----------
    proto_data : geometry_pb2.PlanarSurfaceData
        The protobuf message representing a PlanarSurface.

    Returns
    -------
    PlanarSurface
        The deserialized COMPAS PlanarSurface object.
    """
    result = PlanarSurface(
        xsize=proto_data.xsize,
        ysize=proto_data.ysize,
        frame=frame_from_pb(proto_data.frame),
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


@pb_serializer(CylindricalSurface)
def cylindrical_surface_to_pb(surface: CylindricalSurface) -> geometry_pb2.CylindricalSurfaceData:
    """
    Convert a COMPAS CylindricalSurface to protobuf message.

    Parameters
    ----------
    surface : CylindricalSurface
        The COMPAS CylindricalSurface object to serialize.

    Returns
    -------
    geometry_pb2.CylindricalSurfaceData
        The protobuf message representing the CylindricalSurface.
    """
    proto_data = geometry_pb2.CylindricalSurfaceData()
    if surface._guid is not None:
        proto_data.guid = str(surface._guid)
    if surface._name is not None:
        proto_data.name = surface.name
    proto_data.radius = surface.radius
    _fill_frame_data(proto_data.frame, surface.frame)
    return proto_data


@pb_deserializer(geometry_pb2.CylindricalSurfaceData)
def cylindrical_surface_from_pb(proto_data: geometry_pb2.CylindricalSurfaceData) -> CylindricalSurface:
    """
    Convert a protobuf message to COMPAS CylindricalSurface.

    Parameters
    ----------
    proto_data : geometry_pb2.CylindricalSurfaceData
        The protobuf message representing a CylindricalSurface.

    Returns
    -------
    CylindricalSurface
        The deserialized COMPAS CylindricalSurface object.
    """
    result = CylindricalSurface(
        radius=proto_data.radius,
        frame=frame_from_pb(proto_data.frame),
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


@pb_serializer(ConicalSurface)
def conical_surface_to_pb(surface: ConicalSurface) -> geometry_pb2.ConicalSurfaceData:
    """
    Convert a COMPAS ConicalSurface to protobuf message.

    Parameters
    ----------
    surface : ConicalSurface
        The COMPAS ConicalSurface object to serialize.

    Returns
    -------
    geometry_pb2.ConicalSurfaceData
        The protobuf message representing the ConicalSurface.
    """
    proto_data = geometry_pb2.ConicalSurfaceData()
    if surface._guid is not None:
        proto_data.guid = str(surface._guid)
    if surface._name is not None:
        proto_data.name = surface.name
    proto_data.radius = surface.radius
    proto_data.height = surface.height
    _fill_frame_data(proto_data.frame, surface.frame)
    return proto_data


@pb_deserializer(geometry_pb2.ConicalSurfaceData)
def conical_surface_from_pb(proto_data: geometry_pb2.ConicalSurfaceData) -> ConicalSurface:
    """
    Convert a protobuf message to COMPAS ConicalSurface.

    Parameters
    ----------
    proto_data : geometry_pb2.ConicalSurfaceData
        The protobuf message representing a ConicalSurface.

    Returns
    -------
    ConicalSurface
        The deserialized COMPAS ConicalSurface object.
    """
    result = ConicalSurface(
        radius=proto_data.radius,
        height=proto_data.height,
        frame=frame_from_pb(proto_data.frame),
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


@pb_serializer(SphericalSurface)
def spherical_surface_to_pb(surface: SphericalSurface) -> geometry_pb2.SphericalSurfaceData:
    """
    Convert a COMPAS SphericalSurface to protobuf message.

    Parameters
    ----------
    surface : SphericalSurface
        The COMPAS SphericalSurface object to serialize.

    Returns
    -------
    geometry_pb2.SphericalSurfaceData
        The protobuf message representing the SphericalSurface.
    """
    proto_data = geometry_pb2.SphericalSurfaceData()
    if surface._guid is not None:
        proto_data.guid = str(surface._guid)
    if surface._name is not None:
        proto_data.name = surface.name
    proto_data.radius = surface.radius
    _fill_frame_data(proto_data.frame, surface.frame)
    return proto_data


@pb_deserializer(geometry_pb2.SphericalSurfaceData)
def spherical_surface_from_pb(proto_data: geometry_pb2.SphericalSurfaceData) -> SphericalSurface:
    """
    Convert a protobuf message to COMPAS SphericalSurface.

    Parameters
    ----------
    proto_data : geometry_pb2.SphericalSurfaceData
        The protobuf message representing a SphericalSurface.

    Returns
    -------
    SphericalSurface
        The deserialized COMPAS SphericalSurface object.
    """
    result = SphericalSurface(
        radius=proto_data.radius,
        frame=frame_from_pb(proto_data.frame),
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


@pb_serializer(ToroidalSurface)
def toroidal_surface_to_pb(surface: ToroidalSurface) -> geometry_pb2.ToroidalSurfaceData:
    """
    Convert a COMPAS ToroidalSurface to protobuf message.

    Parameters
    ----------
    surface : ToroidalSurface
        The COMPAS ToroidalSurface object to serialize.

    Returns
    -------
    geometry_pb2.ToroidalSurfaceData
        The protobuf message representing the ToroidalSurface.
    """
    proto_data = geometry_pb2.ToroidalSurfaceData()
    if surface._guid is not None:
        proto_data.guid = str(surface._guid)
    if surface._name is not None:
        proto_data.name = surface.name
    proto_data.radius_axis = surface.radius_axis
    proto_data.radius_pipe = surface.radius_pipe
    _fill_frame_data(proto_data.frame, surface.frame)
    return proto_data


@pb_deserializer(geometry_pb2.ToroidalSurfaceData)
def toroidal_surface_from_pb(proto_data: geometry_pb2.ToroidalSurfaceData) -> ToroidalSurface:
    """
    Convert a protobuf message to COMPAS ToroidalSurface.

    Parameters
    ----------
    proto_data : geometry_pb2.ToroidalSurfaceData
        The protobuf message representing a ToroidalSurface.

    Returns
    -------
    ToroidalSurface
        The deserialized COMPAS ToroidalSurface object.
    """
    result = ToroidalSurface(
        radius_axis=proto_data.radius_axis,
        radius_pipe=proto_data.radius_pipe,
        frame=frame_from_pb(proto_data.frame),
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Polygonal surface
# =============================================================================


@pb_serializer(PolygonalSurface)
def polygonal_surface_to_pb(surface: PolygonalSurface) -> geometry_pb2.PolygonalSurfaceData:
    """
    Convert a COMPAS PolygonalSurface to protobuf message.

    Parameters
    ----------
    surface : PolygonalSurface
        The COMPAS PolygonalSurface object to serialize.

    Returns
    -------
    geometry_pb2.PolygonalSurfaceData
        The protobuf message representing the PolygonalSurface.
    """
    proto_data = geometry_pb2.PolygonalSurfaceData()
    if surface._guid is not None:
        proto_data.guid = str(surface._guid)
    if surface._name is not None:
        proto_data.name = surface.name
    _extend_flat_points(proto_data.vertices, surface.vertices)
    for face in surface.faces:
        proto_data.face_vertices.extend(face)
        proto_data.face_sizes.append(len(face))
    return proto_data


@pb_deserializer(geometry_pb2.PolygonalSurfaceData)
def polygonal_surface_from_pb(proto_data: geometry_pb2.PolygonalSurfaceData) -> PolygonalSurface:
    """
    Convert a protobuf message to COMPAS PolygonalSurface.

    Parameters
    ----------
    proto_data : geometry_pb2.PolygonalSurfaceData
        The protobuf message representing a PolygonalSurface.

    Returns
    -------
    PolygonalSurface
        The deserialized COMPAS PolygonalSurface object.
    """
    faces = []
    offset = 0
    for size in proto_data.face_sizes:
        faces.append(list(proto_data.face_vertices[offset : offset + size]))
        offset += size
    result = PolygonalSurface(
        vertices=_flat_points_to_lists(proto_data.vertices),
        faces=faces,
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# NURBS
# =============================================================================


@pb_serializer(NurbsCurve)
def nurbs_curve_to_pb(curve: NurbsCurve) -> geometry_pb2.NurbsCurveData:
    """
    Convert a COMPAS NurbsCurve to protobuf message.

    Parameters
    ----------
    curve : NurbsCurve
        The COMPAS NurbsCurve object to serialize.

    Returns
    -------
    geometry_pb2.NurbsCurveData
        The protobuf message representing the NurbsCurve.
    """
    proto_data = geometry_pb2.NurbsCurveData()
    if curve._guid is not None:
        proto_data.guid = str(curve._guid)
    if curve._name is not None:
        proto_data.name = curve.name
    _extend_flat_points(proto_data.points, curve.points)
    proto_data.weights.extend(curve.weights)
    proto_data.knots.extend(curve.knots)
    proto_data.multiplicities.extend(curve.multiplicities)
    proto_data.degree = curve.degree
    proto_data.is_periodic = curve.is_periodic
    return proto_data


@pb_deserializer(geometry_pb2.NurbsCurveData)
def nurbs_curve_from_pb(proto_data: geometry_pb2.NurbsCurveData) -> NurbsCurve:
    """
    Convert a protobuf message to COMPAS NurbsCurve.

    The curve is constructed by the installed NURBS backend.

    Parameters
    ----------
    proto_data : geometry_pb2.NurbsCurveData
        The protobuf message representing a NurbsCurve.

    Returns
    -------
    NurbsCurve
        The deserialized COMPAS NurbsCurve object.
    """
    result = NurbsCurve.from_parameters(
        points=_flat_points_to_lists(proto_data.points),
        weights=list(proto_data.weights),
        knots=list(proto_data.knots),
        multiplicities=list(proto_data.multiplicities),
        degree=proto_data.degree,
        is_periodic=proto_data.is_periodic,
    )
    if proto_data.name:
        result.name = proto_data.name
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


@pb_serializer(NurbsSurface)
def nurbs_surface_to_pb(surface: NurbsSurface) -> geometry_pb2.NurbsSurfaceData:
    """
    Convert a COMPAS NurbsSurface to protobuf message.

    Parameters
    ----------
    surface : NurbsSurface
        The COMPAS NurbsSurface object to serialize.

    Returns
    -------
    geometry_pb2.NurbsSurfaceData
        The protobuf message representing the NurbsSurface.
    """
    proto_data = geometry_pb2.NurbsSurfaceData()
    if surface._guid is not None:
        proto_data.guid = str(surface._guid)
    if surface._name is not None:
        proto_data.name = surface.name
    rows = surface.control_points
    proto_data.count_u = len(rows[0]) if rows else 0
    for row in rows:
        _extend_flat_points(proto_data.control_points, row)
    for row in surface.weights:
        proto_data.weights.extend(row)
    proto_data.knots_u.extend(surface.knots_u)
    proto_data.knots_v.extend(surface.knots_v)
    proto_data.mults_u.extend(surface.mults_u)
    proto_data.mults_v.extend(surface.mults_v)
    proto_data.degree_u = surface.degree_u
    proto_data.degree_v = surface.degree_v
    proto_data.is_periodic_u = surface.is_periodic_u
    proto_data.is_periodic_v = surface.is_periodic_v
    return proto_data


def _nurbs_surface_rows(proto_data):
    """Split the flat control points and weights of a NurbsSurfaceData into V rows."""
    count_u = proto_data.count_u
    points = _flat_points_to_lists(proto_data.control_points)
    weights = list(proto_data.weights)
    if count_u < 1 or len(points) % count_u:
        raise ValueError(f"NurbsSurfaceData.count_u ({count_u}) does not divide its {len(points)} control points into rows")
    if len(weights) != len(points):
        raise ValueError(f"NurbsSurfaceData has {len(weights)} weights for {len(points)} control points")
    rows = range(0, len(points), count_u)
    return [points[i : i + count_u] for i in rows], [weights[i : i + count_u] for i in rows]


@pb_deserializer(geometry_pb2.NurbsSurfaceData)
def nurbs_surface_from_pb(proto_data: geometry_pb2.NurbsSurfaceData) -> NurbsSurface:
    """
    Convert a protobuf message to COMPAS NurbsSurface.

    The surface is constructed by the installed NURBS backend.

    Parameters
    ----------
    proto_data : geometry_pb2.NurbsSurfaceData
        The protobuf message representing a NurbsSurface.

    Returns
    -------
    NurbsSurface
        The deserialized COMPAS NurbsSurface object.
    """
    points, weights = _nurbs_surface_rows(proto_data)
    result = NurbsSurface.from_parameters(
        points=points,
        weights=weights,
        knots_u=list(proto_data.knots_u),
        knots_v=list(proto_data.knots_v),
        mults_u=list(proto_data.mults_u),
        mults_v=list(proto_data.mults_v),
        degree_u=proto_data.degree_u,
        degree_v=proto_data.degree_v,
        is_periodic_u=proto_data.is_periodic_u,
        is_periodic_v=proto_data.is_periodic_v,
    )
    if proto_data.name:
        result.name = proto_data.name
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Color
# =============================================================================


@pb_serializer(Color)
def color_to_pb(color: Color) -> geometry_pb2.ColorData:
    """
    Convert a COMPAS Color to protobuf message.

    Parameters
    ----------
    color : Color
        The COMPAS Color object to serialize.

    Returns
    -------
    geometry_pb2.ColorData
        The protobuf message representing the Color.
    """
    proto_data = geometry_pb2.ColorData()
    if color._guid is not None:
        proto_data.guid = str(color._guid)
    if color._name is not None:
        proto_data.name = color.name
    proto_data.red = color.r
    proto_data.green = color.g
    proto_data.blue = color.b
    proto_data.alpha = color.a
    return proto_data


@pb_deserializer(geometry_pb2.ColorData)
def color_from_pb(proto_data: geometry_pb2.ColorData) -> Color:
    """
    Convert a protobuf message to COMPAS Color.

    Parameters
    ----------
    proto_data : geometry_pb2.ColorData
        The protobuf message representing a Color.

    Returns
    -------
    Color
        The deserialized COMPAS Color object.
    """
    result = Color(
        proto_data.red,
        proto_data.green,
        proto_data.blue,
        proto_data.alpha,
        name=(proto_data.name or None),
    )
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Brep
# =============================================================================
# The messages mirror the COMPAS BRep interchange document. Brep writes and
# reads that document through its backend, so these helpers only translate
# between the document and its typed protobuf form.

_BREP_INTERCHANGE_VERSION = 1

_BREP_SURFACES = {
    "plane": ("xsize", "ysize"),
    "cylinder": ("radius",),
    "cone": ("radius", "height"),
    "sphere": ("radius",),
    "torus": ("radius_axis", "radius_pipe"),
}


def _brep_oneof(message, group):
    kind = message.WhichOneof(group)
    if kind is None:
        raise ValueError(f"{message.DESCRIPTOR.name} has no {group}")
    return kind


def _brep_enum_to_pb(enum, prefix, name):
    return enum.Value(prefix + name.upper())


def _brep_enum_from_pb(enum, prefix, value):
    if value == 0:
        raise ValueError(f"{enum.DESCRIPTOR.name} is unspecified")
    return enum.Name(value).removeprefix(prefix).lower()


def _brep_kind_to_pb(kind):
    return _brep_enum_to_pb(geometry_pb2.BrepKind, "BREP_KIND_", kind)


def _brep_kind_from_pb(kind):
    return _brep_enum_from_pb(geometry_pb2.BrepKind, "BREP_KIND_", kind)


def _brep_role_to_pb(role):
    return _brep_enum_to_pb(geometry_pb2.BrepBoundaryRole, "BREP_BOUNDARY_ROLE_", role)


def _brep_role_from_pb(role):
    return _brep_enum_from_pb(geometry_pb2.BrepBoundaryRole, "BREP_BOUNDARY_ROLE_", role)


def _brep_frame_to_pb(dest, frame):
    dest.point.x, dest.point.y, dest.point.z = frame["point"]
    dest.xaxis.x, dest.xaxis.y, dest.xaxis.z = frame["xaxis"]
    dest.yaxis.x, dest.yaxis.y, dest.yaxis.z = frame["yaxis"]


def _brep_frame_from_pb(frame):
    point, xaxis, yaxis = _frame_components(frame)
    return {"point": list(point), "xaxis": list(xaxis), "yaxis": list(yaxis)}


def _brep_circular_curve_to_pb(proto_curve, curve):
    kind = curve["type"]
    data = curve["data"]
    if kind == "arc":
        proto_curve.arc.start_angle = data["start_angle"]
        proto_curve.arc.end_angle = data["end_angle"]
        circle = proto_curve.arc.circle
    elif kind == "circle":
        circle = proto_curve.circle
    else:
        raise ValueError(f"Unsupported BRep curve type: {kind!r}")
    circle.radius = data["radius"]
    _brep_frame_to_pb(circle.frame, data["frame"])


def _brep_circular_curve_from_pb(proto_curve, kind):
    if kind == "arc":
        arc = proto_curve.arc
        data = {"radius": arc.circle.radius, "frame": _brep_frame_from_pb(arc.circle.frame)}
        data["start_angle"] = arc.start_angle
        data["end_angle"] = arc.end_angle
        return {"type": "arc", "data": data}
    if kind != "circle":
        raise ValueError(f"Unsupported BRep curve type: {kind!r}")
    circle = proto_curve.circle
    return {"type": "circle", "data": {"radius": circle.radius, "frame": _brep_frame_from_pb(circle.frame)}}


def _brep_edge_to_pb(dest, edge):
    dest.start_vertex, dest.end_vertex = edge["vertices"]
    dest.domain_start, dest.domain_end = edge["domain"]
    curve = edge["curve"]
    kind = curve["type"]
    data = curve["data"]
    if kind == "line":
        dest.line.start.x, dest.line.start.y, dest.line.start.z = data["start"]
        dest.line.end.x, dest.line.end.y, dest.line.end.z = data["end"]
    elif kind == "nurbs":
        _extend_flat_points(dest.nurbs.points, data["points"])
        dest.nurbs.weights.extend(data["weights"])
        dest.nurbs.knots.extend(data["knots"])
        dest.nurbs.multiplicities.extend(data["multiplicities"])
        dest.nurbs.degree = data["degree"]
        dest.nurbs.is_periodic = data["is_periodic"]
    else:
        _brep_circular_curve_to_pb(dest, curve)


def _brep_edge_from_pb(proto_edge):
    kind = _brep_oneof(proto_edge, "curve")
    if kind == "line":
        start, end = proto_edge.line.start, proto_edge.line.end
        curve = {"type": "line", "data": {"start": [start.x, start.y, start.z], "end": [end.x, end.y, end.z]}}
    elif kind == "nurbs":
        nurbs = proto_edge.nurbs
        data = {
            "degree": nurbs.degree,
            "knots": list(nurbs.knots),
            "multiplicities": list(nurbs.multiplicities),
            "points": _flat_points_to_lists(nurbs.points),
            "weights": list(nurbs.weights),
            "is_periodic": nurbs.is_periodic,
        }
        curve = {"type": "nurbs", "data": data}
    else:
        curve = _brep_circular_curve_from_pb(proto_edge, kind)
    return {
        "vertices": [proto_edge.start_vertex, proto_edge.end_vertex],
        "domain": [proto_edge.domain_start, proto_edge.domain_end],
        "curve": curve,
    }


def _brep_trim_to_pb(dest, trim):
    if trim["edge"] is None:
        dest.vertex = trim["vertex"]
    else:
        dest.edge = trim["edge"]
        dest.reversed = trim["reversed"]
    dest.domain_start, dest.domain_end = trim["domain"]
    curve = trim["curve"]
    kind = curve["type"]
    if kind == "line":
        for u, v in curve["points"]:
            dest.line.points.extend((u, v))
    elif kind == "nurbs":
        dest.nurbs.degree = curve["degree"]
        dest.nurbs.knots.extend(curve["knots"])
        for u, v in curve["points"]:
            dest.nurbs.points.extend((u, v))
        dest.nurbs.weights.extend(curve["weights"])
    else:
        _brep_circular_curve_to_pb(dest, curve)


def _brep_trim_from_pb(proto_trim):
    kind = _brep_oneof(proto_trim, "curve")
    if kind == "line":
        points = proto_trim.line.points
        curve = {"type": "line", "points": [[points[i], points[i + 1]] for i in range(0, len(points), 2)]}
    elif kind == "nurbs":
        nurbs = proto_trim.nurbs
        points = [[nurbs.points[i], nurbs.points[i + 1]] for i in range(0, len(nurbs.points), 2)]
        curve = {"type": "nurbs", "degree": nurbs.degree, "knots": list(nurbs.knots), "points": points, "weights": list(nurbs.weights)}
    else:
        curve = _brep_circular_curve_from_pb(proto_trim, kind)
    if _brep_oneof(proto_trim, "owner") == "vertex":
        trim = {"edge": None, "vertex": proto_trim.vertex}
    else:
        trim = {"edge": proto_trim.edge, "reversed": proto_trim.reversed}
    trim["curve"] = curve
    trim["domain"] = [proto_trim.domain_start, proto_trim.domain_end]
    return trim


def _brep_face_to_pb(dest, face):
    surface = face["surface"]
    kind = surface["type"]
    data = surface["data"]
    if kind != "nurbs" and kind not in _BREP_SURFACES:
        raise ValueError(f"Unsupported BRep surface type: {kind!r}")
    proto_surface = getattr(dest, kind)
    if kind == "nurbs":
        rows = data["control_points"]
        proto_surface.count_u = len(rows[0]) if rows else 0
        for row in rows:
            _extend_flat_points(proto_surface.control_points, row)
        for row in data["weights"]:
            proto_surface.weights.extend(row)
        for key in ("knots_u", "knots_v", "mults_u", "mults_v"):
            getattr(proto_surface, key).extend(data[key])
        for key in ("degree_u", "degree_v", "is_periodic_u", "is_periodic_v"):
            setattr(proto_surface, key, data[key])
    else:
        for key in _BREP_SURFACES[kind]:
            setattr(proto_surface, key, data[key])
        _brep_frame_to_pb(proto_surface.frame, data["frame"])
    (dest.u_min, dest.u_max), (dest.v_min, dest.v_max) = face["uv_bounds"]
    dest.reversed = face["reversed"]
    for loop in face["loops"]:
        proto_loop = dest.loops.add()
        proto_loop.role = _brep_role_to_pb(loop["role"])
        for trim in loop["trims"]:
            _brep_trim_to_pb(proto_loop.trims.add(), trim)


def _brep_face_from_pb(proto_face):
    kind = _brep_oneof(proto_face, "surface")
    proto_surface = getattr(proto_face, kind)
    if kind == "nurbs":
        points, weights = _nurbs_surface_rows(proto_surface)
        data = {
            "degree_u": proto_surface.degree_u,
            "degree_v": proto_surface.degree_v,
            "knots_u": list(proto_surface.knots_u),
            "knots_v": list(proto_surface.knots_v),
            "mults_u": list(proto_surface.mults_u),
            "mults_v": list(proto_surface.mults_v),
            "control_points": points,
            "weights": weights,
            "is_periodic_u": proto_surface.is_periodic_u,
            "is_periodic_v": proto_surface.is_periodic_v,
        }
    else:
        data = {key: getattr(proto_surface, key) for key in _BREP_SURFACES[kind]}
        data["frame"] = _brep_frame_from_pb(proto_surface.frame)
    loops = []
    for proto_loop in proto_face.loops:
        loops.append({"role": _brep_role_from_pb(proto_loop.role), "trims": [_brep_trim_from_pb(trim) for trim in proto_loop.trims]})
    return {
        "surface": {"type": kind, "data": data},
        "uv_bounds": [[proto_face.u_min, proto_face.u_max], [proto_face.v_min, proto_face.v_max]],
        "reversed": proto_face.reversed,
        "loops": loops,
    }


def _brep_document_to_pb(dest, document):
    """Fill a BrepData message from a BRep interchange document."""
    dest.interchange_version = document["version"]
    dest.kind = _brep_kind_to_pb(document["kind"])
    dest.units = document["units"]
    dest.model_tolerance = document["tolerances"]["model"]
    dest.uv_tolerance = document["tolerances"]["uv"]
    for component in document["components"]:
        proto_component = dest.components.add()
        proto_component.kind = _brep_kind_to_pb(component["kind"])
        _extend_flat_points(proto_component.vertices, component["vertices"])
        for edge in component["edges"]:
            _brep_edge_to_pb(proto_component.edges.add(), edge)
        for face in component["faces"]:
            _brep_face_to_pb(proto_component.faces.add(), face)
        for shell in component.get("shells", ()):
            proto_shell = proto_component.shells.add()
            proto_shell.role = _brep_role_to_pb(shell["role"])
            proto_shell.faces.extend(shell["faces"])
        if "element_data" in component:
            tables = proto_component.element_data
            tables.SetInParent()
            for domain, records in component["element_data"].items():
                for record in records:
                    proto_record = getattr(tables, domain).add(index=record["index"], id=record["id"])
                    if "attributes_json" in record:
                        proto_record.attributes_json = record["attributes_json"]


def _brep_document_from_pb(proto_data):
    """Rebuild the BRep interchange document carried by a BrepData message."""
    if proto_data.interchange_version != _BREP_INTERCHANGE_VERSION:
        raise ValueError(f"Unsupported BRep interchange version: {proto_data.interchange_version} (expected {_BREP_INTERCHANGE_VERSION})")
    components = []
    for proto_component in proto_data.components:
        kind = _brep_kind_from_pb(proto_component.kind)
        component = {
            "kind": kind,
            "vertices": _flat_points_to_lists(proto_component.vertices),
            "edges": [_brep_edge_from_pb(edge) for edge in proto_component.edges],
            "faces": [_brep_face_from_pb(face) for face in proto_component.faces],
        }
        if kind == "solid":
            component["shells"] = [{"role": _brep_role_from_pb(shell.role), "faces": list(shell.faces)} for shell in proto_component.shells]
        if proto_component.HasField("element_data"):
            tables = {}
            for domain in ("vertices", "edges", "faces"):
                records = []
                for proto_record in getattr(proto_component.element_data, domain):
                    record = {"index": proto_record.index, "id": proto_record.id}
                    if proto_record.HasField("attributes_json"):
                        record["attributes_json"] = proto_record.attributes_json
                    records.append(record)
                if records:
                    tables[domain] = records
            component["element_data"] = tables
        components.append(component)
    return {
        "schema": "compas.brep.interchange",
        "version": proto_data.interchange_version,
        "kind": _brep_kind_from_pb(proto_data.kind),
        "units": proto_data.units,
        "tolerances": {"model": proto_data.model_tolerance, "uv": proto_data.uv_tolerance},
        "components": components,
    }


@pb_serializer(Brep)
def brep_to_pb(brep: Brep) -> geometry_pb2.BrepData:
    """
    Convert a COMPAS Brep to protobuf message.

    The message carries the topology and exact geometry of the COMPAS BRep interchange
    document, so writing it needs declared model units, from `Brep.units` or
    `compas.geometry.brep_json_context`.

    Parameters
    ----------
    brep : Brep
        The COMPAS Brep object to serialize.

    Returns
    -------
    geometry_pb2.BrepData
        The protobuf message representing the Brep.
    """
    proto_data = geometry_pb2.BrepData()
    if brep._guid is not None:
        proto_data.guid = str(brep._guid)
    if brep._name is not None:
        proto_data.name = brep.name
    _brep_document_to_pb(proto_data, brep.__data__)
    return proto_data


@pb_deserializer(geometry_pb2.BrepData)
def brep_from_pb(proto_data: geometry_pb2.BrepData) -> Brep:
    """
    Convert a protobuf message to COMPAS Brep.

    The receiving backend is selected with `compas.geometry.brep_json_context`.

    Parameters
    ----------
    proto_data : geometry_pb2.BrepData
        The protobuf message representing a Brep.

    Returns
    -------
    Brep
        The deserialized COMPAS Brep object.
    """
    result = Brep.__from_data__(_brep_document_from_pb(proto_data))
    if proto_data.name:
        result.name = proto_data.name
    if proto_data.guid:
        result._guid = UUID(proto_data.guid)
    return result


# =============================================================================
# Identity
# =============================================================================


def _fill_identity(proto_data, obj):
    """Copy the guid and name of a Data object, if they were set, into its message."""
    if obj._guid is not None:
        proto_data.guid = str(obj._guid)
    if obj._name is not None:
        proto_data.name = obj.name


def _restore_identity(obj, proto_data):
    """Restore the guid and name of a Data object from its message, and return the object."""
    if proto_data.name:
        obj.name = proto_data.name
    if proto_data.guid:
        obj._guid = UUID(proto_data.guid)
    return obj


def _read_column_dicts(columns, keys):
    """Read attribute columns into a dict of attribute dicts, one per key, in key order."""
    result = {key: {} for key in keys}
    _read_attribute_columns(columns, keys, result)
    return result


# =============================================================================
# LineCurve
# =============================================================================


@pb_serializer(LineCurve)
def line_curve_to_pb(curve: LineCurve) -> geometry_pb2.LineCurveData:
    """Convert a COMPAS LineCurve to protobuf message."""
    proto_data = geometry_pb2.LineCurveData()
    _fill_identity(proto_data, curve)
    _fill_point_data(proto_data.start, Point(*curve.start))
    _fill_point_data(proto_data.end, Point(*curve.end))
    return proto_data


@pb_deserializer(geometry_pb2.LineCurveData)
def line_curve_from_pb(proto_data: geometry_pb2.LineCurveData) -> LineCurve:
    """Convert a protobuf message to COMPAS LineCurve."""
    start = proto_data.start
    end = proto_data.end
    curve = LineCurve([start.x, start.y, start.z], [end.x, end.y, end.z])
    return _restore_identity(curve, proto_data)


# =============================================================================
# PlanarRegion
# =============================================================================


@pb_serializer(PlanarRegion)
def planar_region_to_pb(region: PlanarRegion) -> geometry_pb2.PlanarRegionData:
    """Convert a COMPAS PlanarRegion to protobuf message."""
    proto_data = geometry_pb2.PlanarRegionData()
    _fill_identity(proto_data, region)
    data = region.__data__
    _extend_flat_points(proto_data.outer, data["outer"])
    for hole in data["holes"]:
        _extend_flat_points(proto_data.hole_points, hole)
        proto_data.hole_sizes.append(len(hole))
    return proto_data


@pb_deserializer(geometry_pb2.PlanarRegionData)
def planar_region_from_pb(proto_data: geometry_pb2.PlanarRegionData) -> PlanarRegion:
    """Convert a protobuf message to COMPAS PlanarRegion."""
    points = _flat_points_to_lists(proto_data.hole_points)
    holes = []
    offset = 0
    for size in proto_data.hole_sizes:
        holes.append(points[offset : offset + size])
        offset += size
    region = PlanarRegion.__from_data__({"outer": _flat_points_to_lists(proto_data.outer), "holes": holes})
    return _restore_identity(region, proto_data)


# =============================================================================
# Colors
# =============================================================================


def _fill_color_data(dest, color):
    _fill_identity(dest, color)
    dest.red = color.r
    dest.green = color.g
    dest.blue = color.b
    dest.alpha = color.a


@pb_serializer(ColorMap)
def colormap_to_pb(colormap: ColorMap) -> geometry_pb2.ColorMapData:
    """Convert a COMPAS ColorMap to protobuf message."""
    proto_data = geometry_pb2.ColorMapData()
    _fill_identity(proto_data, colormap)
    proto_data.rgba.extend([value for color in colormap.colors for value in (color.r, color.g, color.b, color.a)])
    return proto_data


@pb_deserializer(geometry_pb2.ColorMapData)
def colormap_from_pb(proto_data: geometry_pb2.ColorMapData) -> ColorMap:
    """Convert a protobuf message to COMPAS ColorMap."""
    rgba = proto_data.rgba
    colors = [Color(rgba[i], rgba[i + 1], rgba[i + 2], rgba[i + 3]) for i in range(0, len(rgba), 4)]
    return _restore_identity(ColorMap(colors), proto_data)


@pb_serializer(ColorDict)
def colordict_to_pb(colordict: ColorDict) -> geometry_pb2.ColorDictData:
    """Convert a COMPAS ColorDict to protobuf message."""
    proto_data = geometry_pb2.ColorDictData()
    _fill_identity(proto_data, colordict)
    data = colordict.__data__
    _fill_color_data(proto_data.default, data["default"])
    for key, color in data["items"]:
        proto_data.keys.append(_serializer_any(key))
        _fill_color_data(proto_data.colors.add(), color)
    return proto_data


@pb_deserializer(geometry_pb2.ColorDictData)
def colordict_from_pb(proto_data: geometry_pb2.ColorDictData) -> ColorDict:
    """Convert a protobuf message to COMPAS ColorDict."""
    items = [(_deserialize_any(key), color_from_pb(color)) for key, color in zip(proto_data.keys, proto_data.colors)]
    colordict = ColorDict.__from_data__({"default": color_from_pb(proto_data.default), "items": items})
    return _restore_identity(colordict, proto_data)


# =============================================================================
# VolMesh
# =============================================================================


def _fill_default_attribute_maps(proto_data, data, kinds):
    _fill_attr_map(proto_data.attributes, data["attributes"])
    for kind in kinds:
        _fill_attr_map(getattr(proto_data, f"default_{kind}_attributes"), data[f"default_{kind}_attributes"])


def _read_default_attribute_maps(proto_data, data, kinds):
    data["attributes"] = _read_attr_map(proto_data.attributes)
    for kind in kinds:
        data[f"default_{kind}_attributes"] = _read_attr_map(getattr(proto_data, f"default_{kind}_attributes"))


_CELL_KINDS = ("vertex", "edge", "face", "cell")


@pb_serializer(VolMesh)
def volmesh_to_pb(volmesh: VolMesh) -> datastructures_pb2.VolMeshData:
    """Convert a COMPAS VolMesh to protobuf message."""
    proto_data = datastructures_pb2.VolMeshData()
    _fill_identity(proto_data, volmesh)
    data = volmesh.__data__
    _fill_default_attribute_maps(proto_data, data, _CELL_KINDS)

    index = {int(key): i for i, key in enumerate(data["vertex"])}
    proto_data.vertex_keys.extend(index)
    _fill_attribute_columns(proto_data.vertex_attributes, list(data["vertex"].values()))

    for ckey, faces in data["cell"].items():
        proto_data.cell_keys.append(int(ckey))
        proto_data.cell_sizes.append(len(faces))
        for face in faces:
            proto_data.face_sizes.append(len(face))
            proto_data.face_vertices.extend(index[int(vertex)] for vertex in face)

    proto_data.edge_data_keys.extend(data["edge_data"])
    _fill_attribute_columns(proto_data.edge_attributes, list(data["edge_data"].values()))
    proto_data.face_data_keys.extend(data["face_data"])
    _fill_attribute_columns(proto_data.face_attributes, list(data["face_data"].values()))
    proto_data.cell_data_keys.extend(int(key) for key in data["cell_data"])
    _fill_attribute_columns(proto_data.cell_attributes, list(data["cell_data"].values()))

    proto_data.max_vertex = data["max_vertex"]
    proto_data.max_face = data["max_face"]
    proto_data.max_cell = data["max_cell"]
    return proto_data


@pb_deserializer(datastructures_pb2.VolMeshData)
def volmesh_from_pb(proto_data: datastructures_pb2.VolMeshData) -> VolMesh:
    """Convert a protobuf message to COMPAS VolMesh."""
    # VolMesh data is keyed by strings, as JSON writes it.
    data = {}
    _read_default_attribute_maps(proto_data, data, _CELL_KINDS)
    vertex_keys = [str(key) for key in proto_data.vertex_keys]
    data["vertex"] = _read_column_dicts(proto_data.vertex_attributes, vertex_keys)

    cell = {}
    face = 0
    offset = 0
    for ckey, size in zip(proto_data.cell_keys, proto_data.cell_sizes):
        faces = []
        for face_size in proto_data.face_sizes[face : face + size]:
            faces.append([int(vertex_keys[i]) for i in proto_data.face_vertices[offset : offset + face_size]])
            offset += face_size
        face += size
        cell[str(ckey)] = faces
    data["cell"] = cell

    data["edge_data"] = _read_column_dicts(proto_data.edge_attributes, list(proto_data.edge_data_keys))
    data["face_data"] = _read_column_dicts(proto_data.face_attributes, list(proto_data.face_data_keys))
    data["cell_data"] = _read_column_dicts(proto_data.cell_attributes, [str(key) for key in proto_data.cell_data_keys])
    data["max_vertex"] = proto_data.max_vertex
    data["max_face"] = proto_data.max_face
    data["max_cell"] = proto_data.max_cell
    return _restore_identity(VolMesh.__from_data__(data), proto_data)


# =============================================================================
# CellNetwork
# =============================================================================


@pb_serializer(CellNetwork)
def cell_network_to_pb(network: CellNetwork) -> datastructures_pb2.CellNetworkData:
    """Convert a COMPAS CellNetwork to protobuf message."""
    proto_data = datastructures_pb2.CellNetworkData()
    _fill_identity(proto_data, network)
    data = network.__data__
    _fill_default_attribute_maps(proto_data, data, _CELL_KINDS)

    index = {key: i for i, key in enumerate(data["vertex"])}
    proto_data.vertex_keys.extend(index)
    _fill_attribute_columns(proto_data.vertex_attributes, list(data["vertex"].values()))

    for u, neighbors in data["edge"].items():
        for v in neighbors:
            proto_data.edge_u.append(index[u])
            proto_data.edge_v.append(index[v])
    proto_data.edge_data_keys.extend(data["edge_data"])
    _fill_attribute_columns(proto_data.edge_attributes, list(data["edge_data"].values()))

    face_index = {key: i for i, key in enumerate(data["face"])}
    for vertices in data["face"].values():
        proto_data.face_sizes.append(len(vertices))
        proto_data.face_vertices.extend(index[vertex] for vertex in vertices)
    proto_data.face_keys.extend(face_index)
    proto_data.face_data_keys.extend(data["face_data"])
    _fill_attribute_columns(proto_data.face_attributes, list(data["face_data"].values()))

    for ckey, faces in data["cell"].items():
        proto_data.cell_keys.append(ckey)
        proto_data.cell_sizes.append(len(faces))
        proto_data.cell_faces.extend(face_index[face] for face in faces)
    proto_data.cell_data_keys.extend(data["cell_data"])
    _fill_attribute_columns(proto_data.cell_attributes, list(data["cell_data"].values()))

    proto_data.max_vertex = data["max_vertex"]
    proto_data.max_face = data["max_face"]
    proto_data.max_cell = data["max_cell"]
    return proto_data


@pb_deserializer(datastructures_pb2.CellNetworkData)
def cell_network_from_pb(proto_data: datastructures_pb2.CellNetworkData) -> CellNetwork:
    """Convert a protobuf message to COMPAS CellNetwork."""
    data = {}
    _read_default_attribute_maps(proto_data, data, _CELL_KINDS)
    vertex_keys = list(proto_data.vertex_keys)
    data["vertex"] = _read_column_dicts(proto_data.vertex_attributes, vertex_keys)

    edge = {key: {} for key in vertex_keys}
    for u, v in zip(proto_data.edge_u, proto_data.edge_v):
        edge[vertex_keys[u]][vertex_keys[v]] = {}
    data["edge"] = edge
    data["edge_data"] = _read_column_dicts(proto_data.edge_attributes, list(proto_data.edge_data_keys))

    face_keys = list(proto_data.face_keys)
    face = {}
    offset = 0
    for fkey, size in zip(face_keys, proto_data.face_sizes):
        face[fkey] = [vertex_keys[i] for i in proto_data.face_vertices[offset : offset + size]]
        offset += size
    data["face"] = face
    data["face_data"] = _read_column_dicts(proto_data.face_attributes, list(proto_data.face_data_keys))

    cell = {}
    offset = 0
    for ckey, size in zip(proto_data.cell_keys, proto_data.cell_sizes):
        cell[ckey] = [face_keys[i] for i in proto_data.cell_faces[offset : offset + size]]
        offset += size
    data["cell"] = cell
    data["cell_data"] = _read_column_dicts(proto_data.cell_attributes, list(proto_data.cell_data_keys))
    data["max_vertex"] = proto_data.max_vertex
    data["max_face"] = proto_data.max_face
    data["max_cell"] = proto_data.max_cell
    return _restore_identity(CellNetwork.__from_data__(data), proto_data)


# =============================================================================
# Tree and HashTree
# =============================================================================


# Trees are flattened: nodes in preorder, node 0 the root, each later node with the index of
# its parent. Messages then stay flat however deep the tree is (protobuf refuses to parse
# messages nested more than 100 levels deep), and node attributes are written column-wise.


def _flatten_nodes(root):
    """List the node data of a tree in preorder, with the parent index of each node after the root."""
    nodes, parents = [], []
    stack = [(root, -1)]
    while stack:
        node, parent = stack.pop()
        index = len(nodes)
        nodes.append(node)
        if parent >= 0:
            parents.append(parent)
        stack.extend((child, index) for child in reversed(node.get("children", ())))
    return nodes, parents


def _nest_nodes(nodes, parents):
    """Attach preorder node data to their parents, and return the root."""
    for node, parent in zip(nodes[1:], parents):
        nodes[parent]["children"].append(node)
    return nodes[0]


def _fill_flat_tree(proto_data, root):
    nodes, parents = _flatten_nodes(root)
    proto_data.node_count = len(nodes)
    proto_data.parents.extend(parents)
    _fill_attribute_columns(proto_data.node_attributes, [node.get("attributes") or {} for node in nodes])
    return nodes


def _read_flat_tree(proto_data, nodes):
    _read_attribute_columns(proto_data.node_attributes, range(len(nodes)), [node["attributes"] for node in nodes])
    return _nest_nodes(nodes, proto_data.parents)


@pb_serializer(Tree)
def tree_to_pb(tree: Tree) -> datastructures_pb2.TreeData:
    """Convert a COMPAS Tree to protobuf message."""
    proto_data = datastructures_pb2.TreeData()
    _fill_identity(proto_data, tree)
    data = tree.__data__
    _fill_attr_map(proto_data.attributes, data["attributes"])
    if data["root"] is not None:
        nodes = _fill_flat_tree(proto_data, data["root"])
        named = [index for index, node in enumerate(nodes) if node.get("name") is not None]
        if named:
            _fill_column(proto_data.node_names, "name", named, [nodes[index]["name"] for index in named], len(nodes))
    return proto_data


@pb_deserializer(datastructures_pb2.TreeData)
def tree_from_pb(proto_data: datastructures_pb2.TreeData) -> Tree:
    """Convert a protobuf message to COMPAS Tree."""
    root = None
    if proto_data.node_count:
        nodes = [{"name": None, "attributes": {}, "children": []} for _ in range(proto_data.node_count)]
        if proto_data.HasField("node_names"):
            for index, name in _read_column(proto_data.node_names):
                nodes[index]["name"] = name
        root = _read_flat_tree(proto_data, nodes)
    tree = Tree.__from_data__({"attributes": _read_attr_map(proto_data.attributes), "root": root})
    return _restore_identity(tree, proto_data)


@pb_serializer(HashTree)
def hashtree_to_pb(tree: HashTree) -> datastructures_pb2.HashTreeData:
    """Convert a COMPAS HashTree to protobuf message."""
    proto_data = datastructures_pb2.HashTreeData()
    _fill_identity(proto_data, tree)
    data = tree.__data__
    _fill_attr_map(proto_data.attributes, data["attributes"])
    if data["root"] is not None:
        nodes = _fill_flat_tree(proto_data, data["root"])
        proto_data.paths.extend(node["path"] for node in nodes)
        leaves = [index for index, node in enumerate(nodes) if node["is_value"]]
        if leaves:
            _fill_column(proto_data.values, "value", leaves, [nodes[index]["value"] for index in leaves], len(nodes))
    return proto_data


@pb_deserializer(datastructures_pb2.HashTreeData)
def hashtree_from_pb(proto_data: datastructures_pb2.HashTreeData) -> HashTree:
    """Convert a protobuf message to COMPAS HashTree."""
    root = None
    if proto_data.node_count:
        nodes = [{"path": path, "is_value": False, "attributes": {}, "children": []} for path in proto_data.paths]
        if proto_data.HasField("values"):
            for index, value in _read_column(proto_data.values):
                nodes[index].update(is_value=True, value=value)
        root = _read_flat_tree(proto_data, nodes)
    tree = HashTree.__from_data__({"attributes": _read_attr_map(proto_data.attributes), "root": root})
    return _restore_identity(tree, proto_data)
