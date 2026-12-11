from io import BytesIO
from typing import Optional
from uuid import UUID

from compas.geometry import GaussianSplats


class SpzSplats:
    """Gaussian splats as the bytes of an SPZ file.

    compas_pb serializes `SpzSplats` as `SpzData`, carrying the bytes unchanged in both
    directions. Use it to send splats to renderers such as Spark and three.js, which load
    SPZ directly, or to forward an SPZ file without decoding it.
    `compas.geometry.GaussianSplats` serializes as `GaussianSplatsData` instead, which is
    about five times larger but lossless.

    Parameters
    ----------
    data
        A complete SPZ file.
    name
        The name of the splats.
    guid
        The guid of the splats.

    Notes
    -----
    SPZ is lossy: positions are 24-bit fixed-point numbers, and the other attributes have
    8 bits or less per component. See [`from_splats`][compas_pb.spz.SpzSplats.from_splats].

    """

    def __init__(self, data: bytes, name: Optional[str] = None, guid: Optional[UUID] = None) -> None:
        self.data = data
        self.name = name
        self.guid = guid

    def __repr__(self) -> str:
        return "{}(<{} bytes>, name={!r})".format(type(self).__name__, len(self.data), self.name)

    @classmethod
    def from_file(cls, filepath: str, name: Optional[str] = None) -> "SpzSplats":
        """Read the bytes of an SPZ file without decoding them.

        Parameters
        ----------
        filepath
            The path of the SPZ file.
        name
            The name of the splats.

        Returns
        -------
        SpzSplats

        """
        with open(filepath, "rb") as file:
            return cls(file.read(), name=name)

    @classmethod
    def from_splats(cls, splats: GaussianSplats, version: int = 3, fractional_bits: Optional[int] = None) -> "SpzSplats":
        """Encode Gaussian splats as SPZ.

        Parameters
        ----------
        splats
            The splats to encode. Their name and guid are kept.
        version
            The SPZ version, 2, 3, or 4. Version 4 needs Python 3.14 or the `zstandard` package.
        fractional_bits
            The number of fractional bits of the 24-bit fixed-point positions. By default,
            as many as the largest absolute coordinate allows, up to 12. Positions are then
            rounded to multiples of $2^{-b}$ for $b$ fractional bits: 0.00024 for splats
            within 2048 units of the origin, but 0.5 or 1 for coordinates in the millions,
            such as georeferenced ones. Coordinates of $2^{23}$ or more cannot be encoded.

        Returns
        -------
        SpzSplats

        Raises
        ------
        ValueError
            If a position cannot be represented with the fractional bits.

        """
        from compas.files import write_spz

        if fractional_bits is None:
            fractional_bits = _fractional_bits(splats)
        stream = BytesIO()
        write_spz(stream, splats, version=version, fractional_bits=fractional_bits)
        return cls(stream.getvalue(), name=splats._name, guid=splats.guid)

    def to_splats(self) -> GaussianSplats:
        """Decode the SPZ file into Gaussian splats.

        Returns
        -------
        compas.geometry.GaussianSplats
            The splats, with the name and guid of this object.

        Raises
        ------
        compas.files.spz.SPZError
            If the data is not a valid SPZ file.

        """
        from compas.files import read_spz

        splats = read_spz(BytesIO(self.data))
        if self.name is not None:
            splats.name = self.name
        if self.guid is not None:
            splats._guid = self.guid
        return splats

    def to_file(self, filepath: str) -> None:
        """Write the bytes to an SPZ file.

        Parameters
        ----------
        filepath
            The path of the SPZ file.

        """
        with open(filepath, "wb") as file:
            file.write(self.data)


def _fractional_bits(splats: GaussianSplats) -> int:
    """Use as many fractional bits as the 24-bit fixed-point positions of SPZ allow, up to 12."""
    from math import ceil
    from math import log2

    extent = float(abs(splats.positions).max()) if len(splats) else 0.0
    integer_bits = max(0, ceil(log2(extent + 1)))
    return max(0, min(12, 23 - integer_bits))
