"""One split of a fetched 6 m task read back, as its kind of task holds it."""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from PIL import Image

from mars_bench.finer.configs import FINER_ROOT, SPLIT_FILES
from mars_bench.models import ClassifiedImage, DetectedImage, SegmentedImage


def read_finer_split(
    task: str, split: str, root: Path = FINER_ROOT
) -> list[ClassifiedImage] | list[SegmentedImage] | list[DetectedImage]:
    """Read every image of one split of a fetched task, as its kind of task holds it.

    Args:
        task: The task, as `mars_bench.yaml` names it under `finer.tasks`.
        split: The split, train, val or test.
        root: Where the fetched tasks lie, a folder per task.

    Returns:
        images: Every image of the split, classified, segmented or detected.
    """
    paths = sorted((root / task).glob(SPLIT_FILES.format(split=split)))
    rows = pq.read_table(paths).to_pylist()
    decoded = [
        np.asarray(Image.open(io.BytesIO(row["image"]["bytes"]))) for row in rows
    ]
    if "label" in rows[0]:
        return [
            ClassifiedImage(image, row["label"])
            for image, row in zip(decoded, rows, strict=True)
        ]
    if "mask" in rows[0]:
        return [
            SegmentedImage(
                image,
                np.asarray(Image.open(io.BytesIO(row["mask"]["bytes"]))),
                tuple(row["class_labels"]),
            )
            for image, row in zip(decoded, rows, strict=True)
        ]
    objects = [row["pascal_voc_annotation"]["objects"] for row in rows]
    return [
        DetectedImage(
            image,
            np.array(
                [
                    [box["xmin"], box["ymin"], box["xmax"], box["ymax"]]
                    for box in held["bbox"]
                ],
                dtype=np.float32,
            ).reshape(-1, 4),
            tuple(held["name"]),
        )
        for image, held in zip(decoded, objects, strict=True)
    ]
