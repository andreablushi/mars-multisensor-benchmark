"""The 6 m tasks fetched from Hugging Face, and one split of a task read back."""

from __future__ import annotations

import io
from collections.abc import Mapping

import numpy as np
import pyarrow.parquet as pq
from huggingface_hub import snapshot_download
from PIL import Image

from mars_bench.finer.configs import FINER_ROOT, LEFT_OUT, SPLIT_FILES
from mars_bench.models import ClassifiedImage, DetectedImage, SegmentedImage


def download_finer_tasks(tasks: Mapping[str, str]) -> None:
    """Fetch every task's splits as Mars-Bench publishes them, without partition copies.

    Args:
        tasks: The Hugging Face dataset of every task, by its name.
    """
    for name, repository in tasks.items():
        snapshot_download(
            repository,
            repo_type="dataset",
            local_dir=FINER_ROOT / name,
            ignore_patterns=list(LEFT_OUT),
        )
        print(f"mars-bench: {name} fetched", flush=True)


def read_finer_split(
    task: str, split: str
) -> list[ClassifiedImage] | list[SegmentedImage] | list[DetectedImage]:
    """Read every image of one split of a fetched task, as its kind of task holds it.

    Args:
        task: The task, as `mars_bench.yaml` names it under `finer.tasks`.
        split: The split, train, val or test.

    Returns:
        images: Every image of the split, classified, segmented or detected.
    """
    paths = sorted((FINER_ROOT / task).glob(SPLIT_FILES.format(split=split)))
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
