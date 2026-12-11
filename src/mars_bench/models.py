"""The Mars-Bench settings, and one image of a task as every resolution hands it."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from common.models import ScriptSettings
from mars_bench.coarser.models import CoarserSettings, CoarserSource
from mars_bench.finer.models import FinerSettings

IGNORED = 255


@dataclass(slots=True)
class MarsBenchSettings(ScriptSettings):
    """The tasks fetched at 6 m, and how the 48 m samples are labelled and built.

    Attributes:
        labels: Whether the coarser script labels a source, rather than build it.
        source: The 48 m source labelled or built.
        finer: The tasks fetched as Mars-Bench publishes them.
        coarser: How the 48 m samples are laid out and labelled.
    """

    labels: bool
    source: CoarserSource
    finer: FinerSettings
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
        classes: The name of every class, by its index.
    """

    image: np.ndarray
    mask: np.ndarray
    classes: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class DetectedImage:
    """One image of a detection task, and the box of every object in it.

    Attributes:
        image: The image, rows from the top. (H, W) or (H, W, C)
        boxes: Each box's left, top, right and bottom edges in pixels. (N, 4)
        categories: Each box's category.
    """

    image: np.ndarray
    boxes: np.ndarray
    categories: tuple[str, ...]
