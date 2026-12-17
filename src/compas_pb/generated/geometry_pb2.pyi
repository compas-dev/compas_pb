from compas_pb.generated import message_pb2 as _message_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class BrepKind(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    BREP_KIND_UNSPECIFIED: _ClassVar[BrepKind]
    BREP_KIND_FACE: _ClassVar[BrepKind]
    BREP_KIND_SOLID: _ClassVar[BrepKind]
    BREP_KIND_COMPOUND: _ClassVar[BrepKind]

class BrepBoundaryRole(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    BREP_BOUNDARY_ROLE_UNSPECIFIED: _ClassVar[BrepBoundaryRole]
    BREP_BOUNDARY_ROLE_OUTER: _ClassVar[BrepBoundaryRole]
    BREP_BOUNDARY_ROLE_INNER: _ClassVar[BrepBoundaryRole]
BREP_KIND_UNSPECIFIED: BrepKind
BREP_KIND_FACE: BrepKind
BREP_KIND_SOLID: BrepKind
BREP_KIND_COMPOUND: BrepKind
BREP_BOUNDARY_ROLE_UNSPECIFIED: BrepBoundaryRole
BREP_BOUNDARY_ROLE_OUTER: BrepBoundaryRole
BREP_BOUNDARY_ROLE_INNER: BrepBoundaryRole

class PointData(_message.Message):
    __slots__ = ("guid", "name", "x", "y", "z")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    X_FIELD_NUMBER: _ClassVar[int]
    Y_FIELD_NUMBER: _ClassVar[int]
    Z_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    x: float
    y: float
    z: float
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., x: _Optional[float] = ..., y: _Optional[float] = ..., z: _Optional[float] = ...) -> None: ...

class VectorData(_message.Message):
    __slots__ = ("guid", "name", "x", "y", "z")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    X_FIELD_NUMBER: _ClassVar[int]
    Y_FIELD_NUMBER: _ClassVar[int]
    Z_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    x: float
    y: float
    z: float
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., x: _Optional[float] = ..., y: _Optional[float] = ..., z: _Optional[float] = ...) -> None: ...

class FrameData(_message.Message):
    __slots__ = ("guid", "name", "point", "xaxis", "yaxis")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    POINT_FIELD_NUMBER: _ClassVar[int]
    XAXIS_FIELD_NUMBER: _ClassVar[int]
    YAXIS_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    point: PointData
    xaxis: VectorData
    yaxis: VectorData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., point: _Optional[_Union[PointData, _Mapping]] = ..., xaxis: _Optional[_Union[VectorData, _Mapping]] = ..., yaxis: _Optional[_Union[VectorData, _Mapping]] = ...) -> None: ...

class PlaneData(_message.Message):
    __slots__ = ("guid", "name", "point", "normal")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    POINT_FIELD_NUMBER: _ClassVar[int]
    NORMAL_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    point: PointData
    normal: VectorData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., point: _Optional[_Union[PointData, _Mapping]] = ..., normal: _Optional[_Union[VectorData, _Mapping]] = ...) -> None: ...

class QuaternionData(_message.Message):
    __slots__ = ("guid", "name", "w", "x", "y", "z")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    W_FIELD_NUMBER: _ClassVar[int]
    X_FIELD_NUMBER: _ClassVar[int]
    Y_FIELD_NUMBER: _ClassVar[int]
    Z_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    w: float
    x: float
    y: float
    z: float
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., w: _Optional[float] = ..., x: _Optional[float] = ..., y: _Optional[float] = ..., z: _Optional[float] = ...) -> None: ...

class LineData(_message.Message):
    __slots__ = ("guid", "name", "start", "end")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    START_FIELD_NUMBER: _ClassVar[int]
    END_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    start: PointData
    end: PointData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., start: _Optional[_Union[PointData, _Mapping]] = ..., end: _Optional[_Union[PointData, _Mapping]] = ...) -> None: ...

class CircleData(_message.Message):
    __slots__ = ("guid", "name", "radius", "frame")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    RADIUS_FIELD_NUMBER: _ClassVar[int]
    FRAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    radius: float
    frame: FrameData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., radius: _Optional[float] = ..., frame: _Optional[_Union[FrameData, _Mapping]] = ...) -> None: ...

class ArcData(_message.Message):
    __slots__ = ("guid", "name", "circle", "start_angle", "end_angle")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    CIRCLE_FIELD_NUMBER: _ClassVar[int]
    START_ANGLE_FIELD_NUMBER: _ClassVar[int]
    END_ANGLE_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    circle: CircleData
    start_angle: float
    end_angle: float
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., circle: _Optional[_Union[CircleData, _Mapping]] = ..., start_angle: _Optional[float] = ..., end_angle: _Optional[float] = ...) -> None: ...

class EllipseData(_message.Message):
    __slots__ = ("guid", "name", "major", "minor", "frame")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    MAJOR_FIELD_NUMBER: _ClassVar[int]
    MINOR_FIELD_NUMBER: _ClassVar[int]
    FRAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    major: float
    minor: float
    frame: FrameData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., major: _Optional[float] = ..., minor: _Optional[float] = ..., frame: _Optional[_Union[FrameData, _Mapping]] = ...) -> None: ...

class ParabolaData(_message.Message):
    __slots__ = ("guid", "name", "focal", "frame")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    FOCAL_FIELD_NUMBER: _ClassVar[int]
    FRAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    focal: float
    frame: FrameData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., focal: _Optional[float] = ..., frame: _Optional[_Union[FrameData, _Mapping]] = ...) -> None: ...

class HyperbolaData(_message.Message):
    __slots__ = ("guid", "name", "major", "minor", "frame")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    MAJOR_FIELD_NUMBER: _ClassVar[int]
    MINOR_FIELD_NUMBER: _ClassVar[int]
    FRAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    major: float
    minor: float
    frame: FrameData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., major: _Optional[float] = ..., minor: _Optional[float] = ..., frame: _Optional[_Union[FrameData, _Mapping]] = ...) -> None: ...

class BezierData(_message.Message):
    __slots__ = ("guid", "name", "points", "degree")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    POINTS_FIELD_NUMBER: _ClassVar[int]
    DEGREE_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    points: _containers.RepeatedScalarFieldContainer[float]
    degree: int
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., points: _Optional[_Iterable[float]] = ..., degree: _Optional[int] = ...) -> None: ...

class PolylineData(_message.Message):
    __slots__ = ("guid", "name", "points")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    POINTS_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    points: _containers.RepeatedScalarFieldContainer[float]
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., points: _Optional[_Iterable[float]] = ...) -> None: ...

class LineCurveData(_message.Message):
    __slots__ = ("guid", "name", "start", "end")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    START_FIELD_NUMBER: _ClassVar[int]
    END_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    start: PointData
    end: PointData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., start: _Optional[_Union[PointData, _Mapping]] = ..., end: _Optional[_Union[PointData, _Mapping]] = ...) -> None: ...

class PlanarRegionData(_message.Message):
    __slots__ = ("guid", "name", "outer", "hole_points", "hole_sizes")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    OUTER_FIELD_NUMBER: _ClassVar[int]
    HOLE_POINTS_FIELD_NUMBER: _ClassVar[int]
    HOLE_SIZES_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    outer: _containers.RepeatedScalarFieldContainer[float]
    hole_points: _containers.RepeatedScalarFieldContainer[float]
    hole_sizes: _containers.RepeatedScalarFieldContainer[int]
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., outer: _Optional[_Iterable[float]] = ..., hole_points: _Optional[_Iterable[float]] = ..., hole_sizes: _Optional[_Iterable[int]] = ...) -> None: ...

class PolygonData(_message.Message):
    __slots__ = ("guid", "name", "points")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    POINTS_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    points: _containers.RepeatedScalarFieldContainer[float]
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., points: _Optional[_Iterable[float]] = ...) -> None: ...

class NurbsCurveData(_message.Message):
    __slots__ = ("guid", "name", "points", "weights", "knots", "multiplicities", "degree", "is_periodic")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    POINTS_FIELD_NUMBER: _ClassVar[int]
    WEIGHTS_FIELD_NUMBER: _ClassVar[int]
    KNOTS_FIELD_NUMBER: _ClassVar[int]
    MULTIPLICITIES_FIELD_NUMBER: _ClassVar[int]
    DEGREE_FIELD_NUMBER: _ClassVar[int]
    IS_PERIODIC_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    points: _containers.RepeatedScalarFieldContainer[float]
    weights: _containers.RepeatedScalarFieldContainer[float]
    knots: _containers.RepeatedScalarFieldContainer[float]
    multiplicities: _containers.RepeatedScalarFieldContainer[int]
    degree: int
    is_periodic: bool
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., points: _Optional[_Iterable[float]] = ..., weights: _Optional[_Iterable[float]] = ..., knots: _Optional[_Iterable[float]] = ..., multiplicities: _Optional[_Iterable[int]] = ..., degree: _Optional[int] = ..., is_periodic: bool = ...) -> None: ...

class PlanarSurfaceData(_message.Message):
    __slots__ = ("guid", "name", "xsize", "ysize", "frame")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    XSIZE_FIELD_NUMBER: _ClassVar[int]
    YSIZE_FIELD_NUMBER: _ClassVar[int]
    FRAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    xsize: float
    ysize: float
    frame: FrameData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., xsize: _Optional[float] = ..., ysize: _Optional[float] = ..., frame: _Optional[_Union[FrameData, _Mapping]] = ...) -> None: ...

class CylindricalSurfaceData(_message.Message):
    __slots__ = ("guid", "name", "radius", "frame")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    RADIUS_FIELD_NUMBER: _ClassVar[int]
    FRAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    radius: float
    frame: FrameData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., radius: _Optional[float] = ..., frame: _Optional[_Union[FrameData, _Mapping]] = ...) -> None: ...

class ConicalSurfaceData(_message.Message):
    __slots__ = ("guid", "name", "radius", "height", "frame")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    RADIUS_FIELD_NUMBER: _ClassVar[int]
    HEIGHT_FIELD_NUMBER: _ClassVar[int]
    FRAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    radius: float
    height: float
    frame: FrameData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., radius: _Optional[float] = ..., height: _Optional[float] = ..., frame: _Optional[_Union[FrameData, _Mapping]] = ...) -> None: ...

class SphericalSurfaceData(_message.Message):
    __slots__ = ("guid", "name", "radius", "frame")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    RADIUS_FIELD_NUMBER: _ClassVar[int]
    FRAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    radius: float
    frame: FrameData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., radius: _Optional[float] = ..., frame: _Optional[_Union[FrameData, _Mapping]] = ...) -> None: ...

class ToroidalSurfaceData(_message.Message):
    __slots__ = ("guid", "name", "radius_axis", "radius_pipe", "frame")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    RADIUS_AXIS_FIELD_NUMBER: _ClassVar[int]
    RADIUS_PIPE_FIELD_NUMBER: _ClassVar[int]
    FRAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    radius_axis: float
    radius_pipe: float
    frame: FrameData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., radius_axis: _Optional[float] = ..., radius_pipe: _Optional[float] = ..., frame: _Optional[_Union[FrameData, _Mapping]] = ...) -> None: ...

class NurbsSurfaceData(_message.Message):
    __slots__ = ("guid", "name", "count_u", "control_points", "weights", "knots_u", "knots_v", "mults_u", "mults_v", "degree_u", "degree_v", "is_periodic_u", "is_periodic_v")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    COUNT_U_FIELD_NUMBER: _ClassVar[int]
    CONTROL_POINTS_FIELD_NUMBER: _ClassVar[int]
    WEIGHTS_FIELD_NUMBER: _ClassVar[int]
    KNOTS_U_FIELD_NUMBER: _ClassVar[int]
    KNOTS_V_FIELD_NUMBER: _ClassVar[int]
    MULTS_U_FIELD_NUMBER: _ClassVar[int]
    MULTS_V_FIELD_NUMBER: _ClassVar[int]
    DEGREE_U_FIELD_NUMBER: _ClassVar[int]
    DEGREE_V_FIELD_NUMBER: _ClassVar[int]
    IS_PERIODIC_U_FIELD_NUMBER: _ClassVar[int]
    IS_PERIODIC_V_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    count_u: int
    control_points: _containers.RepeatedScalarFieldContainer[float]
    weights: _containers.RepeatedScalarFieldContainer[float]
    knots_u: _containers.RepeatedScalarFieldContainer[float]
    knots_v: _containers.RepeatedScalarFieldContainer[float]
    mults_u: _containers.RepeatedScalarFieldContainer[int]
    mults_v: _containers.RepeatedScalarFieldContainer[int]
    degree_u: int
    degree_v: int
    is_periodic_u: bool
    is_periodic_v: bool
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., count_u: _Optional[int] = ..., control_points: _Optional[_Iterable[float]] = ..., weights: _Optional[_Iterable[float]] = ..., knots_u: _Optional[_Iterable[float]] = ..., knots_v: _Optional[_Iterable[float]] = ..., mults_u: _Optional[_Iterable[int]] = ..., mults_v: _Optional[_Iterable[int]] = ..., degree_u: _Optional[int] = ..., degree_v: _Optional[int] = ..., is_periodic_u: bool = ..., is_periodic_v: bool = ...) -> None: ...

class PolygonalSurfaceData(_message.Message):
    __slots__ = ("guid", "name", "vertices", "face_vertices", "face_sizes")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    VERTICES_FIELD_NUMBER: _ClassVar[int]
    FACE_VERTICES_FIELD_NUMBER: _ClassVar[int]
    FACE_SIZES_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    vertices: _containers.RepeatedScalarFieldContainer[float]
    face_vertices: _containers.RepeatedScalarFieldContainer[int]
    face_sizes: _containers.RepeatedScalarFieldContainer[int]
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., vertices: _Optional[_Iterable[float]] = ..., face_vertices: _Optional[_Iterable[int]] = ..., face_sizes: _Optional[_Iterable[int]] = ...) -> None: ...

class BoxData(_message.Message):
    __slots__ = ("guid", "name", "frame", "xsize", "ysize", "zsize")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    FRAME_FIELD_NUMBER: _ClassVar[int]
    XSIZE_FIELD_NUMBER: _ClassVar[int]
    YSIZE_FIELD_NUMBER: _ClassVar[int]
    ZSIZE_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    frame: FrameData
    xsize: float
    ysize: float
    zsize: float
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., frame: _Optional[_Union[FrameData, _Mapping]] = ..., xsize: _Optional[float] = ..., ysize: _Optional[float] = ..., zsize: _Optional[float] = ...) -> None: ...

class SphereData(_message.Message):
    __slots__ = ("guid", "name", "radius", "frame")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    RADIUS_FIELD_NUMBER: _ClassVar[int]
    FRAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    radius: float
    frame: FrameData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., radius: _Optional[float] = ..., frame: _Optional[_Union[FrameData, _Mapping]] = ...) -> None: ...

class CylinderData(_message.Message):
    __slots__ = ("guid", "name", "radius", "height", "frame")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    RADIUS_FIELD_NUMBER: _ClassVar[int]
    HEIGHT_FIELD_NUMBER: _ClassVar[int]
    FRAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    radius: float
    height: float
    frame: FrameData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., radius: _Optional[float] = ..., height: _Optional[float] = ..., frame: _Optional[_Union[FrameData, _Mapping]] = ...) -> None: ...

class ConeData(_message.Message):
    __slots__ = ("guid", "name", "radius", "height", "frame")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    RADIUS_FIELD_NUMBER: _ClassVar[int]
    HEIGHT_FIELD_NUMBER: _ClassVar[int]
    FRAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    radius: float
    height: float
    frame: FrameData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., radius: _Optional[float] = ..., height: _Optional[float] = ..., frame: _Optional[_Union[FrameData, _Mapping]] = ...) -> None: ...

class CapsuleData(_message.Message):
    __slots__ = ("guid", "name", "radius", "height", "frame")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    RADIUS_FIELD_NUMBER: _ClassVar[int]
    HEIGHT_FIELD_NUMBER: _ClassVar[int]
    FRAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    radius: float
    height: float
    frame: FrameData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., radius: _Optional[float] = ..., height: _Optional[float] = ..., frame: _Optional[_Union[FrameData, _Mapping]] = ...) -> None: ...

class TorusData(_message.Message):
    __slots__ = ("guid", "name", "radius_axis", "radius_pipe", "frame")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    RADIUS_AXIS_FIELD_NUMBER: _ClassVar[int]
    RADIUS_PIPE_FIELD_NUMBER: _ClassVar[int]
    FRAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    radius_axis: float
    radius_pipe: float
    frame: FrameData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., radius_axis: _Optional[float] = ..., radius_pipe: _Optional[float] = ..., frame: _Optional[_Union[FrameData, _Mapping]] = ...) -> None: ...

class PointcloudData(_message.Message):
    __slots__ = ("guid", "name", "points")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    POINTS_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    points: _containers.RepeatedScalarFieldContainer[float]
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., points: _Optional[_Iterable[float]] = ...) -> None: ...

class GaussianSplatsData(_message.Message):
    __slots__ = ("guid", "name", "degree", "antialiased", "positions", "scales", "rotations", "opacities", "sh")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    DEGREE_FIELD_NUMBER: _ClassVar[int]
    ANTIALIASED_FIELD_NUMBER: _ClassVar[int]
    POSITIONS_FIELD_NUMBER: _ClassVar[int]
    SCALES_FIELD_NUMBER: _ClassVar[int]
    ROTATIONS_FIELD_NUMBER: _ClassVar[int]
    OPACITIES_FIELD_NUMBER: _ClassVar[int]
    SH_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    degree: int
    antialiased: bool
    positions: _containers.RepeatedScalarFieldContainer[float]
    scales: _containers.RepeatedScalarFieldContainer[float]
    rotations: _containers.RepeatedScalarFieldContainer[float]
    opacities: _containers.RepeatedScalarFieldContainer[float]
    sh: _containers.RepeatedScalarFieldContainer[float]
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., degree: _Optional[int] = ..., antialiased: bool = ..., positions: _Optional[_Iterable[float]] = ..., scales: _Optional[_Iterable[float]] = ..., rotations: _Optional[_Iterable[float]] = ..., opacities: _Optional[_Iterable[float]] = ..., sh: _Optional[_Iterable[float]] = ...) -> None: ...

class SpzData(_message.Message):
    __slots__ = ("guid", "name", "data")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    DATA_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    data: bytes
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., data: _Optional[bytes] = ...) -> None: ...

class BrepData(_message.Message):
    __slots__ = ("guid", "name", "kind", "units", "model_tolerance", "uv_tolerance", "components", "interchange_version")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    KIND_FIELD_NUMBER: _ClassVar[int]
    UNITS_FIELD_NUMBER: _ClassVar[int]
    MODEL_TOLERANCE_FIELD_NUMBER: _ClassVar[int]
    UV_TOLERANCE_FIELD_NUMBER: _ClassVar[int]
    COMPONENTS_FIELD_NUMBER: _ClassVar[int]
    INTERCHANGE_VERSION_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    kind: BrepKind
    units: str
    model_tolerance: float
    uv_tolerance: float
    components: _containers.RepeatedCompositeFieldContainer[BrepComponentData]
    interchange_version: int
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., kind: _Optional[_Union[BrepKind, str]] = ..., units: _Optional[str] = ..., model_tolerance: _Optional[float] = ..., uv_tolerance: _Optional[float] = ..., components: _Optional[_Iterable[_Union[BrepComponentData, _Mapping]]] = ..., interchange_version: _Optional[int] = ...) -> None: ...

class BrepComponentData(_message.Message):
    __slots__ = ("kind", "vertices", "edges", "faces", "shells", "element_data")
    KIND_FIELD_NUMBER: _ClassVar[int]
    VERTICES_FIELD_NUMBER: _ClassVar[int]
    EDGES_FIELD_NUMBER: _ClassVar[int]
    FACES_FIELD_NUMBER: _ClassVar[int]
    SHELLS_FIELD_NUMBER: _ClassVar[int]
    ELEMENT_DATA_FIELD_NUMBER: _ClassVar[int]
    kind: BrepKind
    vertices: _containers.RepeatedScalarFieldContainer[float]
    edges: _containers.RepeatedCompositeFieldContainer[BrepEdgeData]
    faces: _containers.RepeatedCompositeFieldContainer[BrepFaceData]
    shells: _containers.RepeatedCompositeFieldContainer[BrepShellData]
    element_data: BrepElementTablesData
    def __init__(self, kind: _Optional[_Union[BrepKind, str]] = ..., vertices: _Optional[_Iterable[float]] = ..., edges: _Optional[_Iterable[_Union[BrepEdgeData, _Mapping]]] = ..., faces: _Optional[_Iterable[_Union[BrepFaceData, _Mapping]]] = ..., shells: _Optional[_Iterable[_Union[BrepShellData, _Mapping]]] = ..., element_data: _Optional[_Union[BrepElementTablesData, _Mapping]] = ...) -> None: ...

class BrepEdgeData(_message.Message):
    __slots__ = ("start_vertex", "end_vertex", "domain_start", "domain_end", "line", "circle", "arc", "nurbs")
    START_VERTEX_FIELD_NUMBER: _ClassVar[int]
    END_VERTEX_FIELD_NUMBER: _ClassVar[int]
    DOMAIN_START_FIELD_NUMBER: _ClassVar[int]
    DOMAIN_END_FIELD_NUMBER: _ClassVar[int]
    LINE_FIELD_NUMBER: _ClassVar[int]
    CIRCLE_FIELD_NUMBER: _ClassVar[int]
    ARC_FIELD_NUMBER: _ClassVar[int]
    NURBS_FIELD_NUMBER: _ClassVar[int]
    start_vertex: int
    end_vertex: int
    domain_start: float
    domain_end: float
    line: LineData
    circle: CircleData
    arc: ArcData
    nurbs: NurbsCurveData
    def __init__(self, start_vertex: _Optional[int] = ..., end_vertex: _Optional[int] = ..., domain_start: _Optional[float] = ..., domain_end: _Optional[float] = ..., line: _Optional[_Union[LineData, _Mapping]] = ..., circle: _Optional[_Union[CircleData, _Mapping]] = ..., arc: _Optional[_Union[ArcData, _Mapping]] = ..., nurbs: _Optional[_Union[NurbsCurveData, _Mapping]] = ...) -> None: ...

class BrepFaceData(_message.Message):
    __slots__ = ("plane", "cylinder", "cone", "sphere", "torus", "nurbs", "u_min", "u_max", "v_min", "v_max", "reversed", "loops")
    PLANE_FIELD_NUMBER: _ClassVar[int]
    CYLINDER_FIELD_NUMBER: _ClassVar[int]
    CONE_FIELD_NUMBER: _ClassVar[int]
    SPHERE_FIELD_NUMBER: _ClassVar[int]
    TORUS_FIELD_NUMBER: _ClassVar[int]
    NURBS_FIELD_NUMBER: _ClassVar[int]
    U_MIN_FIELD_NUMBER: _ClassVar[int]
    U_MAX_FIELD_NUMBER: _ClassVar[int]
    V_MIN_FIELD_NUMBER: _ClassVar[int]
    V_MAX_FIELD_NUMBER: _ClassVar[int]
    REVERSED_FIELD_NUMBER: _ClassVar[int]
    LOOPS_FIELD_NUMBER: _ClassVar[int]
    plane: PlanarSurfaceData
    cylinder: CylindricalSurfaceData
    cone: ConicalSurfaceData
    sphere: SphericalSurfaceData
    torus: ToroidalSurfaceData
    nurbs: NurbsSurfaceData
    u_min: float
    u_max: float
    v_min: float
    v_max: float
    reversed: bool
    loops: _containers.RepeatedCompositeFieldContainer[BrepLoopData]
    def __init__(self, plane: _Optional[_Union[PlanarSurfaceData, _Mapping]] = ..., cylinder: _Optional[_Union[CylindricalSurfaceData, _Mapping]] = ..., cone: _Optional[_Union[ConicalSurfaceData, _Mapping]] = ..., sphere: _Optional[_Union[SphericalSurfaceData, _Mapping]] = ..., torus: _Optional[_Union[ToroidalSurfaceData, _Mapping]] = ..., nurbs: _Optional[_Union[NurbsSurfaceData, _Mapping]] = ..., u_min: _Optional[float] = ..., u_max: _Optional[float] = ..., v_min: _Optional[float] = ..., v_max: _Optional[float] = ..., reversed: bool = ..., loops: _Optional[_Iterable[_Union[BrepLoopData, _Mapping]]] = ...) -> None: ...

class BrepLoopData(_message.Message):
    __slots__ = ("role", "trims")
    ROLE_FIELD_NUMBER: _ClassVar[int]
    TRIMS_FIELD_NUMBER: _ClassVar[int]
    role: BrepBoundaryRole
    trims: _containers.RepeatedCompositeFieldContainer[BrepTrimData]
    def __init__(self, role: _Optional[_Union[BrepBoundaryRole, str]] = ..., trims: _Optional[_Iterable[_Union[BrepTrimData, _Mapping]]] = ...) -> None: ...

class BrepTrimData(_message.Message):
    __slots__ = ("edge", "vertex", "reversed", "domain_start", "domain_end", "line", "nurbs", "circle", "arc")
    EDGE_FIELD_NUMBER: _ClassVar[int]
    VERTEX_FIELD_NUMBER: _ClassVar[int]
    REVERSED_FIELD_NUMBER: _ClassVar[int]
    DOMAIN_START_FIELD_NUMBER: _ClassVar[int]
    DOMAIN_END_FIELD_NUMBER: _ClassVar[int]
    LINE_FIELD_NUMBER: _ClassVar[int]
    NURBS_FIELD_NUMBER: _ClassVar[int]
    CIRCLE_FIELD_NUMBER: _ClassVar[int]
    ARC_FIELD_NUMBER: _ClassVar[int]
    edge: int
    vertex: int
    reversed: bool
    domain_start: float
    domain_end: float
    line: BrepUVLineData
    nurbs: BrepUVNurbsCurveData
    circle: CircleData
    arc: ArcData
    def __init__(self, edge: _Optional[int] = ..., vertex: _Optional[int] = ..., reversed: bool = ..., domain_start: _Optional[float] = ..., domain_end: _Optional[float] = ..., line: _Optional[_Union[BrepUVLineData, _Mapping]] = ..., nurbs: _Optional[_Union[BrepUVNurbsCurveData, _Mapping]] = ..., circle: _Optional[_Union[CircleData, _Mapping]] = ..., arc: _Optional[_Union[ArcData, _Mapping]] = ...) -> None: ...

class BrepUVLineData(_message.Message):
    __slots__ = ("points",)
    POINTS_FIELD_NUMBER: _ClassVar[int]
    points: _containers.RepeatedScalarFieldContainer[float]
    def __init__(self, points: _Optional[_Iterable[float]] = ...) -> None: ...

class BrepUVNurbsCurveData(_message.Message):
    __slots__ = ("degree", "knots", "points", "weights")
    DEGREE_FIELD_NUMBER: _ClassVar[int]
    KNOTS_FIELD_NUMBER: _ClassVar[int]
    POINTS_FIELD_NUMBER: _ClassVar[int]
    WEIGHTS_FIELD_NUMBER: _ClassVar[int]
    degree: int
    knots: _containers.RepeatedScalarFieldContainer[float]
    points: _containers.RepeatedScalarFieldContainer[float]
    weights: _containers.RepeatedScalarFieldContainer[float]
    def __init__(self, degree: _Optional[int] = ..., knots: _Optional[_Iterable[float]] = ..., points: _Optional[_Iterable[float]] = ..., weights: _Optional[_Iterable[float]] = ...) -> None: ...

class BrepShellData(_message.Message):
    __slots__ = ("role", "faces")
    ROLE_FIELD_NUMBER: _ClassVar[int]
    FACES_FIELD_NUMBER: _ClassVar[int]
    role: BrepBoundaryRole
    faces: _containers.RepeatedScalarFieldContainer[int]
    def __init__(self, role: _Optional[_Union[BrepBoundaryRole, str]] = ..., faces: _Optional[_Iterable[int]] = ...) -> None: ...

class BrepElementTablesData(_message.Message):
    __slots__ = ("vertices", "edges", "faces")
    VERTICES_FIELD_NUMBER: _ClassVar[int]
    EDGES_FIELD_NUMBER: _ClassVar[int]
    FACES_FIELD_NUMBER: _ClassVar[int]
    vertices: _containers.RepeatedCompositeFieldContainer[BrepElementData]
    edges: _containers.RepeatedCompositeFieldContainer[BrepElementData]
    faces: _containers.RepeatedCompositeFieldContainer[BrepElementData]
    def __init__(self, vertices: _Optional[_Iterable[_Union[BrepElementData, _Mapping]]] = ..., edges: _Optional[_Iterable[_Union[BrepElementData, _Mapping]]] = ..., faces: _Optional[_Iterable[_Union[BrepElementData, _Mapping]]] = ...) -> None: ...

class BrepElementData(_message.Message):
    __slots__ = ("index", "id", "attributes_json")
    INDEX_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    ATTRIBUTES_JSON_FIELD_NUMBER: _ClassVar[int]
    index: int
    id: str
    attributes_json: str
    def __init__(self, index: _Optional[int] = ..., id: _Optional[str] = ..., attributes_json: _Optional[str] = ...) -> None: ...

class ColorData(_message.Message):
    __slots__ = ("guid", "name", "red", "green", "blue", "alpha")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    RED_FIELD_NUMBER: _ClassVar[int]
    GREEN_FIELD_NUMBER: _ClassVar[int]
    BLUE_FIELD_NUMBER: _ClassVar[int]
    ALPHA_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    red: float
    green: float
    blue: float
    alpha: float
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., red: _Optional[float] = ..., green: _Optional[float] = ..., blue: _Optional[float] = ..., alpha: _Optional[float] = ...) -> None: ...

class ColorMapData(_message.Message):
    __slots__ = ("guid", "name", "rgba")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    RGBA_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    rgba: _containers.RepeatedScalarFieldContainer[float]
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., rgba: _Optional[_Iterable[float]] = ...) -> None: ...

class ColorDictData(_message.Message):
    __slots__ = ("guid", "name", "default", "keys", "colors")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    DEFAULT_FIELD_NUMBER: _ClassVar[int]
    KEYS_FIELD_NUMBER: _ClassVar[int]
    COLORS_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    default: ColorData
    keys: _containers.RepeatedCompositeFieldContainer[_message_pb2.AnyData]
    colors: _containers.RepeatedCompositeFieldContainer[ColorData]
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., default: _Optional[_Union[ColorData, _Mapping]] = ..., keys: _Optional[_Iterable[_Union[_message_pb2.AnyData, _Mapping]]] = ..., colors: _Optional[_Iterable[_Union[ColorData, _Mapping]]] = ...) -> None: ...

class TransformationData(_message.Message):
    __slots__ = ("guid", "name", "matrix")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    MATRIX_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    matrix: _containers.RepeatedScalarFieldContainer[float]
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., matrix: _Optional[_Iterable[float]] = ...) -> None: ...

class TranslationData(_message.Message):
    __slots__ = ("guid", "name", "translation_vector")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    TRANSLATION_VECTOR_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    translation_vector: VectorData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., translation_vector: _Optional[_Union[VectorData, _Mapping]] = ...) -> None: ...

class RotationData(_message.Message):
    __slots__ = ("guid", "name", "matrix")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    MATRIX_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    matrix: _containers.RepeatedScalarFieldContainer[float]
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., matrix: _Optional[_Iterable[float]] = ...) -> None: ...

class ScaleData(_message.Message):
    __slots__ = ("guid", "name", "matrix")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    MATRIX_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    matrix: _containers.RepeatedScalarFieldContainer[float]
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., matrix: _Optional[_Iterable[float]] = ...) -> None: ...

class ReflectionData(_message.Message):
    __slots__ = ("guid", "name", "matrix")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    MATRIX_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    matrix: _containers.RepeatedScalarFieldContainer[float]
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., matrix: _Optional[_Iterable[float]] = ...) -> None: ...

class ShearData(_message.Message):
    __slots__ = ("guid", "name", "matrix")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    MATRIX_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    matrix: _containers.RepeatedScalarFieldContainer[float]
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., matrix: _Optional[_Iterable[float]] = ...) -> None: ...

class ProjectionData(_message.Message):
    __slots__ = ("guid", "name", "matrix")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    MATRIX_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    matrix: _containers.RepeatedScalarFieldContainer[float]
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., matrix: _Optional[_Iterable[float]] = ...) -> None: ...
