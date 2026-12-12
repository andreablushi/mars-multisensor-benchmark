"""One image of a task as Mars-Bench publishes it, as the readers return it."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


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


@dataclass(frozen=True, slots=True)
class Resolution:
    """What one resolution's images are, written beside its tasks.

    Attributes:
        pixel_m: The ground side of one pixel, in metres.
        clip: The percentiles an image is clipped at before it is standardised,
            0 and 100 for none.
    """

    pixel_m: float
    clip: list[float]
