"""One image of a 6 m task read from its row, a function per kind of task."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import numpy as np

from mars_bench.artifacts import decoded_pixels
from mars_bench.models import ClassifiedImage, DetectedImage, SegmentedImage


def read_classified_image(row: Mapping[str, Any]) -> ClassifiedImage:
    """Read one image of a classification task.

    Args:
        row: The image's row, as Mars-Bench publishes it.

    Returns:
        image: The image and its class.
    """
    return ClassifiedImage(decoded_pixels(row["image"]["bytes"]), row["label"])


def read_segmented_image(row: Mapping[str, Any]) -> SegmentedImage:
    """Read one image of a segmentation task.

    Args:
        row: The image's row, as Mars-Bench publishes it.

    Returns:
        image: The image and the class of every pixel.
    """
    return SegmentedImage(
        decoded_pixels(row["image"]["bytes"]), decoded_pixels(row["mask"]["bytes"])
    )


def read_detected_image(row: Mapping[str, Any]) -> DetectedImage:
    """Read one image of a detection task.

    Args:
        row: The image's row, as Mars-Bench publishes it.

    Returns:
        image: The image and the box of every object in it.
    """
    boxes = row["pascal_voc_annotation"]["objects"]["bbox"]
    edges = [[one["xmin"], one["ymin"], one["xmax"], one["ymax"]] for one in boxes]
    return DetectedImage(
        decoded_pixels(row["image"]["bytes"]),
        np.array(edges, dtype=np.float32).reshape(-1, 4),
    )
