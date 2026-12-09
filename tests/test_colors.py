from compas.colors import Color
from compas.datastructures import Mesh

from compas_pb import pb_dump_bts
from compas_pb import pb_load_bts


def test_color_roundtrip():
    color = Color(0.1, 0.25, 0.8, 0.5, name="glass")
    guid = color.guid

    result = pb_load_bts(pb_dump_bts(color))

    assert isinstance(result, Color)
    assert result.guid == guid
    assert result.name == "glass"
    assert result.rgba == (0.1, 0.25, 0.8, 0.5)


def test_colors_in_collections():
    palette = {"wall": Color.red(), "floor": Color.from_hex("#336699")}

    result = pb_load_bts(pb_dump_bts(palette))

    assert result["wall"] == Color.red()
    assert result["floor"].hex == "#336699"


def test_color_as_mesh_attribute():
    mesh = Mesh.from_vertices_and_faces([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]])
    mesh.face_attribute(0, "color", Color.green())

    result = pb_load_bts(pb_dump_bts(mesh))

    color = result.face_attribute(next(result.faces()), "color")
    assert isinstance(color, Color)
    assert color == Color.green()
