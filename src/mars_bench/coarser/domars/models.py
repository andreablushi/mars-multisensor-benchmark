"""The DoMars16k settings, and the label of one chip."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class DoMarsSettings:
    """Where DoMars16k's chips are read from, and their scans placed.

    Attributes:
        repository: The Hugging Face dataset its annotation is read from.
        projected_url: Where ASU serves a projected scan, given `scan` and `volume`.
    """

    repository: str
    projected_url: str


@dataclass(frozen=True, slots=True)
class DoMarsLabel:
    """One DoMars16k chip, the sample centred on it, and its landform.

    Attributes:
        sample: The chip, as DoMars16k names its file without the suffix.
        pdsid: The scan it was cut from, the one observation of its sample.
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
