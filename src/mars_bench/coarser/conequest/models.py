"""The ConeQuest settings, and one image with the mask of its cones."""

from __future__ import annotations

from dataclasses import dataclass

from mars_multisensor_dataset.common.maths.box import Boxed

from mars_bench.coarser.models import CoarserSample


@dataclass(slots=True)
class ConeQuestSettings(Boxed):
    """The ConeQuest region labelled at 48 m.

    Attributes:
        repository: The Hugging Face dataset its metadata is read from.
        region: The region, as ConeQuest names it, whose subtiles are annotated whole.
        min_lat: The southernmost latitude of its subtiles in degrees.
        max_lat: The northernmost latitude of its subtiles in degrees.
        west_lon: The westernmost longitude of its subtiles in degrees, 0 to 360.
        east_lon: The easternmost longitude of its subtiles in degrees, 0 to 360.
    """

    repository: str
    region: str
    min_lat: float
    max_lat: float
    west_lon: float
    east_lon: float


@dataclass(frozen=True, slots=True)
class ConeImage(CoarserSample):
    """One ConeQuest image, and where its cones are.

    Attributes:
        mask: A PNG of every pixel's class, 1 over a cone, rows from the north.
    """

    mask: bytes
