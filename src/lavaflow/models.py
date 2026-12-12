"""One SHARAD crop a lava flow reflector is looked for in, and what the review saw."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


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
