"""The ConeQuest labels of every image, for segmentation and detection, read back."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from mars_multisensor_dataset.common.disk import parquet

from mars_bench.coarser.conequest.configs import (
    DETECTION,
    DETECTION_NAME,
    SEGMENTATION,
    SEGMENTATION_NAME,
)
from mars_bench.coarser.conequest.models import (
    ConeDetectionLabel,
    ConeSegmentationLabel,
)


def write_cone_labels(
    root: Path,
    segmentation: Sequence[ConeSegmentationLabel],
    detection: Sequence[ConeDetectionLabel],
) -> None:
    """Write every image's cones, as outlines and as boxes.

    Args:
        root: The ConeQuest directory.
        segmentation: Each image's outlines.
        detection: Each image's boxes.
    """
    parquet.write_rows(segmentation, SEGMENTATION, root / SEGMENTATION_NAME)
    parquet.write_rows(detection, DETECTION, root / DETECTION_NAME)


def read_cone_segmentation_labels(root: Path) -> list[ConeSegmentationLabel]:
    """Read back every image's outlines, in the images' order.

    Args:
        root: The ConeQuest directory.

    Returns:
        labels: Each image's outlines.
    """
    return parquet.read_rows(
        ConeSegmentationLabel, SEGMENTATION, root / SEGMENTATION_NAME
    )


def read_cone_detection_labels(root: Path) -> list[ConeDetectionLabel]:
    """Read back every image's boxes, in the images' order.

    Args:
        root: The ConeQuest directory.

    Returns:
        labels: Each image's boxes.
    """
    return parquet.read_rows(ConeDetectionLabel, DETECTION, root / DETECTION_NAME)
