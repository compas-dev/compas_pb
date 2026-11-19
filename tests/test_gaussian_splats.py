from io import BytesIO

import numpy as np
import pytest
from compas.files import read_spz
from compas.geometry import GaussianSplats

from compas_pb import pb_dump_bts
from compas_pb import pb_load_bts
from compas_pb.conversions import gaussian_splats_to_pb


def random_splats(count=50, degree=3, offset=0.0):
    rng = np.random.default_rng(5)
    rotations = rng.normal(size=(count, 4))
    rotations /= np.linalg.norm(rotations, axis=1, keepdims=True)
    return GaussianSplats(
        positions=rng.uniform(-10, 10, size=(count, 3)) + offset,
        scales=rng.uniform(0.01, 0.5, size=(count, 3)),
        rotations=rotations,
        opacities=rng.uniform(0, 1, size=count),
        sh=rng.uniform(-0.9, 0.9, size=(count, (degree + 1) ** 2, 3)),
        antialiased=True,
        name="scan",
    )


def assert_close(result, splats, position_tolerance):
    assert np.abs(result.positions - splats.positions).max() <= position_tolerance
    assert np.abs(np.log(result.scales) - np.log(splats.scales)).max() <= 0.5 / 16 + 1e-6
    assert np.abs(result.opacities - splats.opacities).max() <= 0.5 / 255 + 1e-6
    assert result.degree == splats.degree
    assert result.antialiased == splats.antialiased


@pytest.mark.parametrize("degree", [0, 1, 3])
def test_roundtrip(degree):
    splats = random_splats(degree=degree)
    guid = splats.guid
    result = pb_load_bts(pb_dump_bts(splats))
    assert type(result) is GaussianSplats
    assert result.guid == guid
    assert result.name == "scan"
    assert_close(result, splats, 0.5 / 4096 + 1e-6)


def test_message_contains_a_readable_spz_file():
    splats = random_splats()
    message = gaussian_splats_to_pb(splats)
    assert message.spz[:2] == b"\x1f\x8b"
    assert len(read_spz(BytesIO(message.spz))) == len(splats)


def test_georeferenced_coordinates_keep_their_precision_budget():
    # Swiss coordinates (LV95) are in the millions; SPZ positions have 24 bits.
    splats = random_splats(offset=2_600_000.0)
    result = pb_load_bts(pb_dump_bts(splats))
    # 2.6 million needs 22 integer bits, which leaves one fractional bit.
    assert_close(result, splats, 0.25 + 1e-6)


def test_splats_inside_collections():
    splats = random_splats(count=3, degree=0)
    result = pb_load_bts(pb_dump_bts({"items": [splats, 1, "text"]}))
    assert type(result["items"][0]) is GaussianSplats
    assert result["items"][1:] == [1, "text"]
