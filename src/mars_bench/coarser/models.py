"""The 48 m sources, one sample of either, and what CTX saw of it."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

import numpy as np


class CoarserSource(StrEnum):
    """The sources labelled at 48 m, each with its own folder."""

    conequest = "conequest"
    domars16k = "domars16k"


@dataclass(frozen=True, slots=True)
class CoarserSample:
    """One 48 m sample: the ground around a point, as CTX observations saw it.

    Attributes:
        sample: What tells it from every other, such as "hypanis_r03_c07".
        pdsids: The CTX observations it is cut from, as ODE names them, the one
            covering most of it first.
        centre_lon: The longitude of its centre, -180 to 180.
        centre_lat: The latitude of its centre, in degrees.
    """

    sample: str
    pdsids: tuple[str, ...]
    centre_lon: float
    centre_lat: float


@dataclass(frozen=True, slots=True)
class SampleObservation:
    """One sample as CTX saw it, standardised and averaged to 48 m.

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
