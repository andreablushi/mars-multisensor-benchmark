"""The Mars-Bench settings, and one image of a task as Mars-Bench publishes it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from common.models import ScriptSettings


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
        conequest_seg: How ConeQuest's cone masks are averaged.
        domars16k: Which DoMars16k classes are kept.
    """

    pool: int
    conequest_seg: ConeQuestPooling
    domars16k: DoMarsPooling


@dataclass(slots=True)
class MarsBenchSettings(ScriptSettings):
    """The tasks fetched at 6 m, and how two of them are averaged to 48 m.

    Attributes:
        building: The dataset's build settings, read for its CTX pool alone.
        finer: The Hugging Face dataset of every task fetched at 6 m, by its name.
        coarser: How the 48 m tasks are averaged.
    """

    building: dict[str, Any]
    finer: dict[str, str]
    coarser: CoarserSettings


@dataclass(frozen=True, slots=True)
class ClassifiedImage:
    """One image of a classification task, and its class.

    Attributes:
        image: The image, rows from the top. (H, W) or (H, W, C)
        label: The class's index, as the task numbers it.
    """

    image: np.ndarray
    label: int


@dataclass(frozen=True, slots=True)
class SegmentedImage:
    """One image of a segmentation task, and the class of every pixel.

    Attributes:
        image: The image, rows from the top. (H, W) or (H, W, C)
        mask: The class index of every pixel. (H, W)
    """

    image: np.ndarray
    mask: np.ndarray


@dataclass(frozen=True, slots=True)
class DetectedImage:
    """One image of a detection task, and the box of every object in it.

    Attributes:
        image: The image, rows from the top. (H, W) or (H, W, C)
        boxes: Each box's left, top, right and bottom edges in pixels. (N, 4)
    """

    image: np.ndarray
    boxes: np.ndarray
