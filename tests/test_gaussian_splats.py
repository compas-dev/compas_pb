import numpy as np
import pytest
from compas.files import write_spz
from compas.geometry import GaussianSplats

from compas_pb import SpzSplats
from compas_pb import pb_dump_bts
from compas_pb import pb_load_bts
from compas_pb.conversions import gaussian_splats_to_pb


def random_splats(count=50, degree=3, offset=0.0):
    rng = np.random.default_rng(5)
    rotations = rng.normal(size=(count, 4))
    rotations /= np.linalg.norm(rotations, axis=1, keepdims=True)
    splats = GaussianSplats(
        positions=rng.uniform(-10, 10, size=(count, 3)) + offset,
        scales=rng.uniform(0.01, 0.5, size=(count, 3)).astype(np.float32),
        rotations=rotations.astype(np.float32),
        opacities=rng.uniform(0, 1, size=count).astype(np.float32),
        sh=rng.uniform(-0.9, 0.9, size=(count, (degree + 1) ** 2, 3)).astype(np.float32),
        antialiased=True,
        name="scan",
    )
    splats.guid  # guids are created lazily; create it so that round trips can compare it
    return splats


def assert_equal(result, splats):
    assert type(result) is GaussianSplats
    assert result.guid == splats.guid
    assert result.name == splats.name
    assert result.antialiased == splats.antialiased
    assert result.degree == splats.degree
    np.testing.assert_array_equal(result.positions, splats.positions)
    np.testing.assert_array_equal(result.scales, splats.scales)
    np.testing.assert_array_equal(result.rotations, splats.rotations)
    np.testing.assert_array_equal(result.opacities, splats.opacities)
    np.testing.assert_array_equal(result.sh, splats.sh)


def assert_close(result, splats, position_tolerance):
    assert np.abs(result.positions - splats.positions).max() <= position_tolerance
    assert np.abs(np.log(result.scales) - np.log(splats.scales)).max() <= 0.5 / 16 + 1e-6
    assert np.abs(result.opacities - splats.opacities).max() <= 0.5 / 255 + 1e-6
    assert result.degree == splats.degree
    assert result.antialiased == splats.antialiased


# =============================================================================
# GaussianSplats as arrays
# =============================================================================


@pytest.mark.parametrize("degree", [0, 1, 3, 4])
def test_roundtrip_is_lossless(degree):
    splats = random_splats(degree=degree)
    assert_equal(pb_load_bts(pb_dump_bts(splats)), splats)


@pytest.mark.parametrize("offset", [2_600_000.0, 2_600_000_000.0])
def test_georeferenced_positions_are_lossless(offset):
    # Swiss coordinates (LV95) in metres and in millimetres.
    splats = random_splats(offset=offset)
    assert_equal(pb_load_bts(pb_dump_bts(splats)), splats)


def test_empty_splats_keep_their_degree():
    splats = random_splats(count=0, degree=2)
    # pb_dump_bts rejects falsy top-level data, and empty splats have no length.
    assert_equal(pb_load_bts(pb_dump_bts([splats]))[0], splats)


def test_message_contains_flat_arrays():
    splats = random_splats(count=4, degree=1)
    message = gaussian_splats_to_pb(splats)
    assert message.degree == 1
    assert len(message.positions) == 4 * 3
    assert len(message.rotations) == 4 * 4
    assert len(message.opacities) == 4
    assert len(message.sh) == 4 * 4 * 3


def test_splats_inside_collections():
    splats = random_splats(count=3, degree=0)
    result = pb_load_bts(pb_dump_bts({"items": [splats, 1, "text"]}))
    assert_equal(result["items"][0], splats)
    assert result["items"][1:] == [1, "text"]


# =============================================================================
# SPZ
# =============================================================================


def test_spz_bytes_pass_through_unchanged(tmp_path):
    filepath = tmp_path / "scan.spz"
    write_spz(filepath, random_splats(), version=3, fractional_bits=10)
    spz = SpzSplats.from_file(filepath, name="scan")
    result = pb_load_bts(pb_dump_bts(spz))
    assert type(result) is SpzSplats
    assert result.data == filepath.read_bytes()
    assert result.name == "scan"
    result.to_file(tmp_path / "copy.spz")
    assert (tmp_path / "copy.spz").read_bytes() == filepath.read_bytes()


def test_spz_from_splats_keeps_name_and_guid():
    splats = random_splats()
    spz = SpzSplats.from_splats(splats)
    result = pb_load_bts(pb_dump_bts(spz))
    assert result.guid == splats.guid
    assert result.name == "scan"
    decoded = result.to_splats()
    assert decoded.guid == splats.guid
    assert decoded.name == "scan"
    assert len(decoded) == len(splats)
    assert_close(decoded, splats, 0.5 / 4096 + 1e-6)


def test_spz_positions_lose_precision_far_from_the_origin():
    # 2.6 million needs 22 of the 23 bits, which leaves one fractional bit.
    splats = random_splats(offset=2_600_000.0)
    assert_close(SpzSplats.from_splats(splats).to_splats(), splats, 0.25 + 1e-6)


def test_spz_rejects_positions_beyond_24_bits():
    with pytest.raises(ValueError):
        SpzSplats.from_splats(random_splats(offset=2_600_000_000.0))


def test_spz_splats_inside_collections():
    spz = SpzSplats.from_splats(random_splats(count=3, degree=0))
    result = pb_load_bts(pb_dump_bts([spz, 1]))
    assert type(result[0]) is SpzSplats
    assert result[0].data == spz.data
    assert result[1] == 1
