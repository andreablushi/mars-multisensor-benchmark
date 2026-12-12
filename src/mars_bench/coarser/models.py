"""How the 48 m tasks are averaged from their 6 m images."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class ConeQuestPooling:
    """How ConeQuest's cone masks are averaged to 48 m.

    Attributes:
        cone_share: The least share of a block's pixels that are cone for it to be one.
    """

    cone_share: float


@dataclass(slots=True)
class DoMarsPooling:
    """Which DoMars16k classes are kept at 48 m, by Mars-Bench's class codes.

    Attributes:
        kept: The classes whose detail survives at 48 m, in any order.
        dropped: The classes whose detail is lost at 48 m.
    """

    kept: list[str]
    dropped: list[str]


@dataclass(slots=True)
class CoarserSettings:
    """How the 48 m tasks are averaged from their 6 m images.

    Attributes:
        pool: How many 6 m pixels a side one 48 m pixel averages.
        clip: The percentiles a 48 m image is clipped at, as the dataset clips CTX.
        conequest_seg: How ConeQuest's cone masks are averaged.
        domars16k: Which DoMars16k classes are kept.
    """

    pool: int
    clip: list[float]
    conequest_seg: ConeQuestPooling
    domars16k: DoMarsPooling
