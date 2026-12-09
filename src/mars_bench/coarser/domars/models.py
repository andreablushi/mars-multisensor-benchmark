"""The DoMars16k settings, one chip as annotated, the frame placing it, its label."""

from __future__ import annotations

from dataclasses import dataclass

from pyproj import Proj


@dataclass(slots=True)
class DoMarsSettings:
    """Where DoMars16k's chips are read from, and their CTX observations placed.

    Attributes:
        repository: The Hugging Face dataset its annotation is read from.
        projected_url: Where ASU serves a projected observation, given `pdsid` and
            `volume`.
    """

    repository: str
    projected_url: str


@dataclass(frozen=True, slots=True)
class DoMarsChip:
    """One DoMars16k chip as its annotation gives it, in the pixels it was cut from.

    Attributes:
        sample: The chip, as DoMars16k names its file without the suffix.
        pdsid: The CTX observation it was cut from.
        x: The column of its centre in the projected observation.
        y: The row of its centre in the projected observation.
        landform: The class, as DoMars16k abbreviates it, such as "cra".
        label: The class's index, as Mars-Bench numbers it.
    """

    sample: str
    pdsid: str
    x: int
    y: int
    landform: str
    label: int


@dataclass(frozen=True, slots=True)
class ProjectedFrame:
    """Where the pixels of one projected CTX observation lie on Mars.

    Attributes:
        projection: The map projection ASU projected it with, in metres.
        west_m: The west edge of its first column, in the projection's metres.
        north_m: The north edge of its first row, the same.
        pixel_m: The ground side of one pixel, in metres.
    """

    projection: Proj
    west_m: float
    north_m: float
    pixel_m: float


@dataclass(frozen=True, slots=True)
class DoMarsLabel:
    """One DoMars16k chip, the sample centred on it, and its landform.

    Attributes:
        sample: The chip, as DoMars16k names its file without the suffix.
        pdsid: The CTX observation it was cut from, the one observation of its sample.
        centre_lon: The longitude of its centre, -180 to 180.
        centre_lat: The latitude of its centre, in degrees.
        side_m: Its side in metres, at the middle of its sample.
        landform: The class, as DoMars16k abbreviates it, such as "cra".
        label: The class's index, as Mars-Bench numbers it.
    """

    sample: str
    pdsid: str
    centre_lon: float
    centre_lat: float
    side_m: float
    landform: str
    label: int
