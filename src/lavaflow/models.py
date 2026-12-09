"""One SHARAD crop a lava flow reflector is looked for in, and what settles them."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from mars_multisensor_dataset.analysis.selector.models.selection import Selection
from mars_multisensor_dataset.building.models.settings import BuildSettings
from mars_multisensor_dataset.common.maths.box import Boxed

from common.models import ScriptSettings


@dataclass(slots=True)
class LavaFlowRegion(Boxed):
    """One region a paper reports reflectors in, and the tracks it names there.

    Attributes:
        source: The paper the region and its tracks are read from.
        min_lat: The southernmost latitude of the region in degrees.
        max_lat: The northernmost latitude of the region in degrees.
        west_lon: The westernmost longitude of the region in degrees, 0 to 360.
        east_lon: The easternmost longitude of the region in degrees, 0 to 360.
        tracks: The tracks the paper names, as ODE names them, such as "s_00495001".
    """

    source: str
    min_lat: float
    max_lat: float
    west_lon: float
    east_lon: float
    tracks: list[str]


@dataclass(slots=True)
class LavaFlowSettings(ScriptSettings):
    """The settled choices for listing the reflector crops, and for building them.

    Attributes:
        labels: Whether the script lists the candidate crops alone.
        annotation: Whether it builds every candidate, rather than the reviewed ones.
        force: Whether it builds from nothing, rather than fill in what is missing.
        regions: Every region a paper reports reflectors in, by its name.
        build: How the crops are built, over the dataset's own build choices.
    """

    labels: bool
    annotation: bool
    force: bool
    regions: dict[str, LavaFlowRegion]
    build: BuildSettings


@dataclass(frozen=True, slots=True)
class LavaFlowLabel:
    """One track over one tile of a region, and what the review saw in it.

    Attributes:
        tile: The tile's name, such as "b123_c0456".
        track: The track, as ODE names it, such as "s_00495001".
        pdsid: The radargram's PDS product identifier.
        t_start: When the track started.
        region: The region it lies in, as the config names it.
        source: The paper the region is read from.
        named: Whether that paper names the track.
        verdict: What the review saw, reflector, none or unsure, or None before it.
    """

    tile: str
    track: str
    pdsid: str
    t_start: datetime
    region: str
    source: str
    named: bool
    verdict: str | None = None

    @property
    def crop(self) -> str:
        """Return what tells this crop from every other, as the verdicts key it."""
        return f"{self.tile}/{self.track}"


@dataclass(frozen=True, slots=True)
class LavaFlowBuild:
    """One lava flow build made ready to run, its labels already written in its root.

    Attributes:
        root: Where the build is written, the candidates or the reviewed crops.
        fresh: Whether it is built from nothing rather than filled in.
        selections: The tiles to build, each holding the tracks labelled on it.
    """

    root: Path
    fresh: bool
    selections: list[Selection]
