"""The ConeQuest settings, and the labels of one image for each of its two tasks."""

from __future__ import annotations

from dataclasses import dataclass

from mars_multisensor_dataset.common.maths.box import Boxed


@dataclass(slots=True)
class ConeQuestSettings(Boxed):
    """The ConeQuest region labelled at 48 m, the cones scored there, and its CTX.

    Attributes:
        repository: The Hugging Face dataset its metadata is read from.
        region: The region, as ConeQuest names it, whose subtiles are annotated whole.
        min_lat: The southernmost latitude of its subtiles in degrees.
        max_lat: The northernmost latitude of its subtiles in degrees.
        west_lon: The westernmost longitude of its subtiles in degrees, 0 to 360.
        east_lon: The easternmost longitude of its subtiles in degrees, 0 to 360.
        min_cone_diameter_m: The narrowest cone scored, as the diameter of its area.
        ctx_share: The share of an image the CTX scans picked for it have to cover.
    """

    repository: str
    region: str
    min_lat: float
    max_lat: float
    west_lon: float
    east_lon: float
    min_cone_diameter_m: float
    ctx_share: float


@dataclass(frozen=True, slots=True)
class ConeSegmentationLabel:
    """One ConeQuest image, and the outline of every cone reaching into it.

    Attributes:
        sample: The image, as its sample is named.
        subtile: The mosaic subtile its centre lies in, such as "E-046_N12".
        outline_east_m: Every outline's vertices in metres east of the image centre,
            one outline after another.
        outline_north_m: The same northward.
        outline_starts: Where each outline's vertices start.
        resolved: Whether each cone is wide enough to be scored at 48 m.
    """

    sample: str
    subtile: str
    outline_east_m: tuple[float, ...]
    outline_north_m: tuple[float, ...]
    outline_starts: tuple[int, ...]
    resolved: tuple[bool, ...]


@dataclass(frozen=True, slots=True)
class ConeDetectionLabel:
    """One ConeQuest image, and the box of every cone reaching into it.

    Attributes:
        sample: The image, as its sample is named.
        subtile: The mosaic subtile its centre lies in, such as "E-046_N12".
        west_m: Each box's west edge, in metres east of the image centre.
        east_m: Each box's east edge, the same.
        south_m: Each box's south edge, in metres north of the image centre.
        north_m: Each box's north edge, the same.
        resolved: Whether each cone is wide enough to be scored at 48 m.
    """

    sample: str
    subtile: str
    west_m: tuple[float, ...]
    east_m: tuple[float, ...]
    south_m: tuple[float, ...]
    north_m: tuple[float, ...]
    resolved: tuple[bool, ...]
