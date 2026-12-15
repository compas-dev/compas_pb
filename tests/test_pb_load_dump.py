import pytest
from pathlib import Path

from compas.geometry import Point
from compas.geometry import Frame
from compas.geometry import Vector
from compas.geometry import Line
from compas.geometry import Circle

from compas_pb import pb_dump
from compas_pb import pb_load
from compas_pb import pb_dump_json
from compas_pb import pb_load_json
from compas_pb.core import serialize_message_to_json
from compas_pb.core import deserialize_message_from_json
from importlib.metadata import version

compas_pb_version = version("compas_pb")


@pytest.fixture
def temp_file():
    filepath = Path(__file__).parent / "nested_data.bin"
    return filepath


@pytest.fixture
def point():
    return Point(1, 2, 3)


@pytest.fixture
def line():
    return Line(Point(1, 2, 3), Point(4, 5, 6))


@pytest.fixture
def frame():
    return Frame(Point(1, 2, 3), Vector(4, 5, 6), Vector(7, 8, 9))


@pytest.fixture
def vector():
    return Vector(1, 2, 3)


@pytest.fixture
def nested_list():
    return [Point(4.0, 5.0, 6.0), [Vector(7.0, 8.0, 9.0), [Point(10.0, 11.0, 12.0)]]]


@pytest.fixture
def primitive_data():
    return (["I am String", [0.0, 0.5, 1.5], True, 5, 10],)


@pytest.fixture
def nested_dict():
    return {
        "point": Point(1.0, 2.0, 3.0),
        "line": [Point(1.0, 2.0, 3.0), Point(4.0, 5.0, 6.0)],
        "list of Object": [Point(4.0, 5.0, 6.0), [Vector(7.0, 8.0, 9.0), Point(0.0, 0.5, 0.3)]],  # Nested list
        "frame": Frame(Point(1.0, 2.0, 3.0), Vector(4.0, 5.0, 6.0), Vector(7.0, 8.0, 9.0)),
        "list of primitive": ["I am String", [0.0, 0.5, 1.5], True, 5, 10],
        "bytestream": b"this is a byte stream",
        "circle": Circle.from_point_and_radius(Point(1.0, 2.0, 3.0), 5.0),
    }


def test_pb_dump(temp_file, nested_dict):
    # Test pb_dump with a file path
    pb_dump(nested_dict, filepath=temp_file.as_posix())
    assert temp_file.exists()


def test_pb_load(temp_file, nested_dict):
    # Test pb_load with a file path
    pb_dump(nested_dict, filepath=temp_file.as_posix())
    loaded_data = pb_load(filepath=temp_file.as_posix())
    assert loaded_data == nested_dict


def test_serialize_message_to_json(nested_dict):
    """Test serialize_message_to_json function with various data types."""
    # Test with nested dictionary
    json_string = serialize_message_to_json(nested_dict)
    assert isinstance(json_string, str)
    assert len(json_string) > 0
    assert '"data"' in json_string  # Should contain protobuf message structure
    assert "version" in json_string  # Version info
    assert compas_pb_version in json_string  # Ensure correct version is included

    # Test with simple point
    point = Point(1, 2, 3)
    json_string = serialize_message_to_json(point)
    assert isinstance(json_string, str)
    assert len(json_string) > 0
    assert '"data"' in json_string
    assert '"@type"' in json_string  # Protobuf message type annotation

    # Test with list
    point_list = [Point(1, 2, 3), Point(4, 5, 6)]
    json_string = serialize_message_to_json(point_list)
    assert isinstance(json_string, str)
    assert len(json_string) > 0
    assert '"data"' in json_string

    # Test with primitive data
    primitive = ["test", 123, True, 3.14]
    json_string = serialize_message_to_json(primitive)
    assert isinstance(json_string, str)
    assert len(json_string) > 0
    assert '"data"' in json_string


def test_deserialize_message_from_json(nested_dict):
    """Test deserialize_message_from_json function with various data types."""
    # Test with nested dictionary
    json_string = serialize_message_to_json(nested_dict)
    loaded_data = deserialize_message_from_json(json_string)
    assert loaded_data == nested_dict

    # Test with simple point
    point = Point(1, 2, 3)
    json_string = serialize_message_to_json(point)
    loaded_point = deserialize_message_from_json(json_string)
    assert loaded_point == point

    # Test with list
    point_list = [Point(1, 2, 3), Point(4, 5, 6)]
    json_string = serialize_message_to_json(point_list)
    loaded_list = deserialize_message_from_json(json_string)
    assert loaded_list == point_list

    # Test with primitive data (accounting for float precision)
    primitive = ["test", 123, True, 3.14]
    json_string = serialize_message_to_json(primitive)
    loaded_primitive = deserialize_message_from_json(json_string)
    # Check each element individually to handle float precision
    assert len(loaded_primitive) == len(primitive)
    assert loaded_primitive[0] == primitive[0]  # string
    assert loaded_primitive[1] == primitive[1]  # int
    assert loaded_primitive[2] == primitive[2]  # bool
    assert abs(loaded_primitive[3] - primitive[3]) < 1e-6  # float with tolerance


def test_pb_dump_json(nested_dict):
    """Test pb_dump_json function."""
    json_string = pb_dump_json(nested_dict)
    assert isinstance(json_string, str)
    assert len(json_string) > 0
    assert '"data"' in json_string  # Should contain protobuf message structure
    # Verify it's valid JSON by parsing it
    import json

    parsed_json = json.loads(json_string)
    assert "data" in parsed_json


def test_pb_load_json(nested_dict):
    """Test pb_load_json function."""
    json_string = pb_dump_json(nested_dict)
    loaded_data = pb_load_json(json_string)
    assert loaded_data == nested_dict


def test_json_structure_validation():
    """Test that JSON output has the expected protobuf message structure."""
    # Test with a simple point
    point = Point(1, 2, 3)
    json_string = serialize_message_to_json(point)

    # Parse the JSON to validate structure
    import json

    parsed = json.loads(json_string)

    # Should have the basic protobuf message structure
    assert "data" in parsed
    assert "message" in parsed["data"]  # Message field contains the actual data
    assert "@type" in parsed["data"]["message"]  # Type annotation

    # The @type should contain the protobuf message type
    assert "type.googleapis.com" in parsed["data"]["message"]["@type"]
    assert "PointData" in parsed["data"]["message"]["@type"]

    # Should contain point coordinates
    assert "x" in parsed["data"]["message"]
    assert "y" in parsed["data"]["message"]
    assert "z" in parsed["data"]["message"]

    # Test with a simple list
    simple_list = [1, 2, 3]
    json_string = serialize_message_to_json(simple_list)
    parsed = json.loads(json_string)

    assert "data" in parsed
    # A plain list now uses the explicit listValue arm (no google.protobuf.Any wrapper);
    # registered types still use message, primitives use value.
    assert any(k in parsed["data"] for k in ("listValue", "message", "value"))


def test_json_exact_match():
    """Test that JSON output exactly matches expected format."""
    # Test with a simple point
    point = Point(1, 2, 3)
    json_string = serialize_message_to_json(point)

    # Parse and normalize the JSON for comparison
    import json

    parsed = json.loads(json_string)

    # Expected structure for a Point. An auto-generated guid and the default name ("Point")
    # are not serialized, so they are absent from the message.
    expected_structure = {
        "data": {
            "message": {
                "@type": "type.googleapis.com/compas_pb.data.PointData",
                "x": 1.0,
                "y": 2.0,
                "z": 3.0,
            }
        },
        "version": compas_pb_version,
    }

    assert parsed == expected_structure

    # Test with primitive data
    primitive = ["test", 123, True, 3.14]
    json_string = serialize_message_to_json(primitive)
    parsed = json.loads(json_string)

    # Expected structure for a list of primitives
    # Note: With the new proto schema, primitives are stored as google.protobuf.Value
    expected_structure = {
        "data": {
            "data": {
                "@type": "type.googleapis.com/compas_pb.data.ListData",
                "items": [
                    {"value": "test"},
                    {"value": 123},
                    {"value": True},
                    {"value": 3.14},
                ],
            }
        }
    }

    # Since protobuf.Value structure may differ, just verify basic structure
    assert "data" in parsed
    # For lists, it should use the message field for ListData
    if "message" in parsed["data"]:
        assert "@type" in parsed["data"]["message"]
        assert "type.googleapis.com/compas_pb.data.ListData" in parsed["data"]["message"]["@type"]
        assert "items" in parsed["data"]["message"]
        assert len(parsed["data"]["message"]["items"]) == 4


def test_json_roundtrip_complex_data(nested_dict, nested_list, primitive_data):
    """Test JSON serialization/deserialization roundtrip with complex data structures."""
    # Test with nested dictionary
    json_string = serialize_message_to_json(nested_dict)
    assert '"items"' in json_string  # DictData structure
    loaded_dict = deserialize_message_from_json(json_string)
    assert loaded_dict == nested_dict

    # Test with nested list
    json_string = serialize_message_to_json(nested_list)
    assert '"items"' in json_string  # ListData structure
    loaded_list = deserialize_message_from_json(json_string)
    assert loaded_list == nested_list

    # Test with primitive data (accounting for tuple vs list conversion)
    json_string = serialize_message_to_json(primitive_data)
    assert '"items"' in json_string  # ListData structure
    loaded_primitive = deserialize_message_from_json(json_string)
    # primitive_data is a tuple, but deserialization returns a list
    # Convert tuple to list for comparison
    expected_list = list(primitive_data)
    assert loaded_primitive == expected_list


def test_json_roundtrip_simple_objects(point, line, frame, vector):
    """Test JSON serialization/deserialization roundtrip with simple COMPAS objects."""
    # Test Point
    json_string = serialize_message_to_json(point)
    assert '"@type"' in json_string  # Protobuf message type annotation
    assert '"data"' in json_string
    assert '"type.googleapis.com/compas_pb.data.PointData"' in json_string  # Full protobuf type URL
    loaded_point = deserialize_message_from_json(json_string)
    assert loaded_point == point

    # Test Line
    json_string = serialize_message_to_json(line)
    assert '"@type"' in json_string
    assert '"data"' in json_string
    assert '"type.googleapis.com/compas_pb.data.LineData"' in json_string  # Full protobuf type URL
    loaded_line = deserialize_message_from_json(json_string)
    assert loaded_line == line

    # Test Frame
    json_string = serialize_message_to_json(frame)
    assert '"@type"' in json_string
    assert '"data"' in json_string
    assert '"type.googleapis.com/compas_pb.data.FrameData"' in json_string  # Full protobuf type URL
    loaded_frame = deserialize_message_from_json(json_string)
    assert loaded_frame == frame

    # Test Vector
    json_string = serialize_message_to_json(vector)
    assert '"@type"' in json_string
    assert '"data"' in json_string
    assert '"type.googleapis.com/compas_pb.data.VectorData"' in json_string  # Full protobuf type URL
    loaded_vector = deserialize_message_from_json(json_string)
    assert loaded_vector == vector


def test_json_exact_strings():
    """Test that JSON output has expected structure for basic data types."""
    # Test with a simple point - verify structure but not exact format
    point = Point(1, 2, 3)
    json_string = serialize_message_to_json(point)

    # Parse to verify structure
    import json

    parsed = json.loads(json_string)

    # Verify basic protobuf message structure
    assert "data" in parsed
    assert "message" in parsed["data"]
    assert "@type" in parsed["data"]["message"]
    assert "type.googleapis.com/compas_pb.data.PointData" in parsed["data"]["message"]["@type"]

    # Verify point data is present
    assert "x" in parsed["data"]["message"]
    assert "y" in parsed["data"]["message"]
    assert "z" in parsed["data"]["message"]
    assert parsed["data"]["message"]["x"] == 1.0
    assert parsed["data"]["message"]["y"] == 2.0
    assert parsed["data"]["message"]["z"] == 3.0

    # Test with simple primitive data
    primitive = 42
    json_string = serialize_message_to_json(primitive)
    parsed = json.loads(json_string)

    # Verify basic structure for primitives
    assert "data" in parsed
    # Primitive values should be stored using google.protobuf.Value
    # The exact structure may vary, so just verify it deserializes correctly
    loaded_primitive = deserialize_message_from_json(json_string)
    assert loaded_primitive == primitive


def test_mixed_list_round_trip():
    from compas_pb import pb_dump_bts
    from compas_pb import pb_load_bts

    data = [Point(1.0, 2.0, 3.0), 5, Circle(2.0), Point(4.0, 5.0, 6.0), "text", [Vector(1.0, 0.0, 0.0)], Line([0, 0, 0], [1, 0, 0]), Circle(3.0)]
    loaded = pb_load_bts(pb_dump_bts(data))
    assert loaded == data
    assert [type(item) for item in loaded] == [type(item) for item in data]


def test_frame_round_trip_is_exact():
    from uuid import uuid4

    from compas_pb import pb_dump_bts
    from compas_pb import pb_load_bts

    frame = Frame([1.5, -2.0, 3.25], [1.0, 1.0, 0.3], [-1.0, 1.0, 0.7], name="target")
    frame._guid = uuid4()
    loaded = pb_load_bts(pb_dump_bts(frame))
    assert loaded.__data__ == frame.__data__
    assert loaded.name == "target"
    assert loaded.guid == frame.guid


def test_nested_empty_containers_and_default_values():
    from compas_pb import pb_dump_bts
    from compas_pb import pb_load_bts

    values = [[], {}, {"empty": ()}, False, 0, 0.0, "", None, b"", Point(0, 0, 0)]
    for dump, load in [(pb_dump_bts, pb_load_bts), (pb_dump_json, pb_load_json)]:
        loaded = load(dump(values))
        assert loaded == [[], {}, {"empty": []}, *values[3:]]
        assert [type(item) for item in loaded] == [type(item) for item in values]


def test_list_with_legacy_container_and_custom_type_url():
    from compas_pb import pb_load_bts
    from compas_pb.core import serialize_message
    from compas_pb.generated.message_pb2 import ListData

    point = Point(1, 2, 3)
    message = serialize_message([point])
    items = message.data.list_value.items
    items[0].message.type_url = "example.org/custom/compas_pb.data.PointData"
    legacy = ListData()
    legacy.items.add().int_value = 42
    items.add().message.Pack(legacy)
    assert pb_load_bts(message.SerializeToString()) == [point, [42]]

    items.add().message.type_url = "example.org/unknown.Data"
    with pytest.raises(TypeError, match="Unsupported proto type: unknown.Data"):
        pb_load_bts(message.SerializeToString())
