"""One split of a fetched 6 m task read back, as its kind of task holds it."""

from __future__ import annotations

from pathlib import Path

import pyarrow.parquet as pq

from mars_bench.finer.configs import FINER_ROOT, SPLIT_FILES
from mars_bench.finer.images import (
    read_classified_image,
    read_detected_image,
    read_segmented_image,
)
from mars_bench.models import ClassifiedImage, DetectedImage, SegmentedImage

READERS = {
    "domars16k": read_classified_image,
    "change_cls_ctx": read_classified_image,
    "conequest_seg": read_segmented_image,
    "mmls": read_segmented_image,
    "conequest_det": read_detected_image,
    "dust_devil_det": read_detected_image,
}


def read_finer_split(
    task: str, split: str, root: Path = FINER_ROOT
) -> list[ClassifiedImage] | list[SegmentedImage] | list[DetectedImage]:
    """Read every image of one split of a fetched task, by its kind of task.

    Args:
        task: The task, as `mars_bench.yaml` names it under `finer`.
        split: The split, train, val or test.
        root: Where the fetched tasks lie, a folder per task.

    Returns:
        images: Every image of the split, classified, segmented or detected.
    """
    paths = sorted((root / task).glob(SPLIT_FILES.format(split=split)))
    return [READERS[task](row) for row in pq.read_table(paths).to_pylist()]
