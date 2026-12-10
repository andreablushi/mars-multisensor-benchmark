"""The settings of the 48 m tasks, their sources, one 48 m sample and one view of it."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

import numpy as np

from mars_bench.coarser.conequest.models import ConeQuestSettings
from mars_bench.coarser.domars.models import DoMarsSettings


class CoarserSource(StrEnum):
    """The sources labelled at 48 m, each with its own folder."""

    conequest = "conequest"
    domars16k = "domars16k"


@dataclass(slots=True)
class CoarserSettings:
    """How the 48 m samples are laid out and labelled.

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
    """One 48 m sample: a square of ground centred on a point, and its CTX observations.

    Attributes:
        sample: What tells it from every other, such as "hypanis_r03_c07".
        centre_lon: The longitude of its centre, -180 to 180.
        centre_lat: The latitude of its centre, in degrees.
        pdsids: The CTX observations it is built from, as ODE names them.
    """

    sample: str
    centre_lon: float
    centre_lat: float
    pdsids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SampleObservation:
    """One CTX observation of one sample, standardised and averaged to 48 m.

    Attributes:
        values: The clipped and standardised brightness, zero where nothing was
            measured, rows from the north. (N, N)
        measured: Whether each stored pixel holds any measured one. (N, N)
        pixel_m: The ground side of one stored pixel, in metres.
        acquisition: What it was taken under, by the dataset's `AcquisitionInfo` field
            names, those its label lacks left out.
    """

    values: np.ndarray
    measured: np.ndarray
    pixel_m: float
    acquisition: dict[str, float]
