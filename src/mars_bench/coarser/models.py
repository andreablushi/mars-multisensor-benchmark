"""The settings of the 48 m tasks, and one 48 m sample."""

from __future__ import annotations

from dataclasses import dataclass

from mars_bench.coarser.conequest.models import ConeQuestSettings
from mars_bench.coarser.domars.models import DoMarsSettings


@dataclass(slots=True)
class CoarserSettings:
    """How the 48 m samples of every source are laid out and labelled.

    Attributes:
        side_m: The side of every sample, in metres.
        conequest: The ConeQuest region and the cones scored there.
        domars16k: Where DoMars16k's chips are read from.
    """

    side_m: float
    conequest: ConeQuestSettings
    domars16k: DoMarsSettings


@dataclass(frozen=True, slots=True)
class CoarserSample:
    """One 48 m sample: a square of ground centred on a point, and its CTX scans.

    Attributes:
        sample: What tells it from every other, such as "hypanis_r03_c07".
        centre_lon: The longitude of its centre, -180 to 180.
        centre_lat: The latitude of its centre, in degrees.
        scans: The CTX scans it is built from, each one observation of it.
    """

    sample: str
    centre_lon: float
    centre_lat: float
    scans: tuple[str, ...]
