"""Round trips of the core types added with COMPAS 3, compared through their JSON data."""

import json

import pytest
from compas.colors import Color
from compas.colors import ColorDict
from compas.colors import ColorMap
from compas.data import json_dumps
from compas.datastructures import CellNetwork
from compas.datastructures import HashTree
from compas.datastructures import Tree
from compas.datastructures import TreeNode
from compas.datastructures import VolMesh
from compas.geometry import LineCurve
from compas.geometry import PlanarRegion

from compas_pb import pb_dump_bts
from compas_pb import pb_load_bts


def without_guids(data):
    if isinstance(data, dict):
        return {key: without_guids(value) for key, value in data.items() if key != "guid"}
    if isinstance(data, list):
        return [without_guids(value) for value in data]
    return data


def roundtrip(obj):
    guid = obj.guid
    result = pb_load_bts(pb_dump_bts(obj))
    assert type(result) is type(obj)
    assert result.guid == guid
    assert without_guids(json.loads(json_dumps(result))) == without_guids(json.loads(json_dumps(obj)))
    return result


def test_line_curve():
    roundtrip(LineCurve([0, 0, 0], [1, 2, 3], name="axis"))


def test_planar_region_with_holes():
    outer = [[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0]]
    holes = [[[1, 1, 0], [1, 2, 0], [2, 2, 0], [2, 1, 0]], [[3, 3, 0], [3, 3.5, 0], [3.5, 3.5, 0]]]
    roundtrip(PlanarRegion.__from_data__({"outer": outer, "holes": holes}))
    roundtrip(PlanarRegion.__from_data__({"outer": outer, "holes": []}))


def test_colormap():
    roundtrip(ColorMap.from_two_colors(Color.red(), Color(0.0, 0.0, 1.0, 0.5)))


def test_colordict_keeps_key_types():
    colors = ColorDict(default=Color.grey(), name="colors")
    colors["a"] = Color.red()
    colors[3] = Color.green()
    colors[(1, 2)] = Color.blue()
    result = roundtrip(colors)
    assert result[(1, 2)] == Color.blue()
    assert result[3] == Color.green()


def test_volmesh():
    volmesh = VolMesh.from_meshgrid(2, 1, 1, nx=2, ny=1, nz=1)
    volmesh.name = "grid"
    volmesh.attributes["phase"] = 1
    volmesh.vertex_attribute(0, "load", 1.5)
    volmesh.vertex_attribute(1, "fixed", True)
    volmesh.cell_attribute(0, "material", "steel")
    volmesh.edge_attribute((0, 1), "weight", 2)
    volmesh.face_attribute(next(volmesh.faces()), "count", 3)
    volmesh.default_cell_attributes["material"] = "timber"
    roundtrip(volmesh)


def test_empty_volmesh():
    roundtrip(VolMesh())


def cube_network():
    network = CellNetwork(name="cube")
    points = [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]]
    for key, (x, y, z) in enumerate(points):
        network.add_vertex(key, x=x, y=y, z=z)
    faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    fkeys = [network.add_face(face) for face in faces]
    network.add_cell(fkeys)
    return network, fkeys


def test_cell_network():
    network, fkeys = cube_network()
    network.add_edge(0, 6, weight=1.0)
    network.add_vertex(8, x=2.0, y=2.0, z=2.0, support=True)
    network.face_attribute(fkeys[0], "label", "floor")
    network.cell_attribute(0, "volume", 1)
    roundtrip(network)


def test_empty_cell_network():
    roundtrip(CellNetwork())


def test_tree():
    tree = Tree(name="tree")
    tree.attributes["source"] = "test"
    root = TreeNode("root", level=0)
    tree.add(root)
    branch = TreeNode("branch", level=1)
    root.add(branch)
    branch.add(TreeNode())
    roundtrip(tree)
    roundtrip(Tree())


def test_hashtree():
    roundtrip(HashTree.from_dict({"a": {"b": 1, "c": [1.5, "x"]}, "d": None}))
    roundtrip(HashTree())


def test_tree_with_mixed_node_attributes():
    tree = Tree()
    root = TreeNode("root", level=0, weight=1.5)
    tree.add(root)
    for index in range(3):
        root.add(TreeNode(f"child{index}", level=1, tags=["a", index]))
    root.children[1].add(TreeNode(flag=True))
    roundtrip(tree)


def test_deep_trees():
    # Deeper than the 100 levels protobuf parses for nested messages. The JSON comparison
    # of the test itself recurses, which Python before 3.12 limits sooner.
    depth = 150
    tree = Tree()
    node = TreeNode("0")
    tree.add(node)
    for index in range(depth):
        child = TreeNode(str(index + 1), depth=index)
        node.add(child)
        node = child
    roundtrip(tree)

    nested = value = {}
    for index in range(depth):
        value["k"] = value = {}
    value["leaf"] = 1
    roundtrip(HashTree.from_dict(nested))


@pytest.mark.parametrize("obj", [LineCurve([0, 0, 0], [1, 0, 0]), ColorMap.from_two_colors(Color.red(), Color.blue())])
def test_new_types_are_not_sent_as_fallback(obj):
    from compas_pb.generated import message_pb2

    message = message_pb2.MessageData()
    message.ParseFromString(pb_dump_bts(obj))
    assert message.data.WhichOneof("data") == "message"
