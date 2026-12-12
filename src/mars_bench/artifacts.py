"""One split of a Mars-Bench task read back at either resolution, and its classes."""

from __future__ import annotations

import io
import json
from collections.abc import Mapping
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
import pyarrow.parquet as pq
from PIL import Image, ImageSequence

from mars_bench.configs import CLASS_NAMES_FILE, RESOLUTION_FILE, SPLIT_FILES
from mars_bench.models import (
    ClassifiedImage,
    DetectedImage,
    Resolution,
    SegmentedImage,
)


def convert_bytes_to_array(encoded: bytes) -> np.ndarray:
    """Return one image file's pixels, a TIFF's pages stacked as rows, as MMLS's are.

    Args:
        encoded: The image file.

    Returns:
        pixels: Its pixels, the channels last where it has any. (H, W) or (H, W, C)
    """
    image = Image.open(io.BytesIO(encoded))
    pages = [np.asarray(page) for page in ImageSequence.Iterator(image)]
    return np.stack(pages) if len(pages) > 1 else pages[0]


def read_classified_image(row: Mapping[str, Any]) -> ClassifiedImage:
    """Read one image of a classification task.

    Args:
        row: The image's row, as Mars-Bench publishes it.

    Returns:
        image: The image and its class.
    """
    return ClassifiedImage(convert_bytes_to_array(row["image"]["bytes"]), row["label"])


def read_segmented_image(row: Mapping[str, Any]) -> SegmentedImage:
    """Read one image of a segmentation task.

    Args:
        row: The image's row, as Mars-Bench publishes it.

    Returns:
        image: The image and the class of every pixel.
    """
    return SegmentedImage(
        convert_bytes_to_array(row["image"]["bytes"]),
        convert_bytes_to_array(row["mask"]["bytes"]),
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
        convert_bytes_to_array(row["image"]["bytes"]),
        np.array(edges, dtype=np.float32).reshape(-1, 4),
    )


READERS = {
    "domars16k": read_classified_image,
    "change_cls_ctx": read_classified_image,
    "conequest_seg": read_segmented_image,
    "mmls": read_segmented_image,
    "conequest_det": read_detected_image,
    "dust_devil_det": read_detected_image,
}


def read_task_split(
    task: str, split: str, root: Path
) -> list[ClassifiedImage] | list[SegmentedImage] | list[DetectedImage]:
    """Read every image of one split of a task, by its kind of task.

    Args:
        task: The task, as `mars_bench.yaml` names it under `finer`.
        split: The split, train, val or test.
        root: Where the tasks of one resolution lie, a folder per task.

    Returns:
        images: Every image of the split, classified, segmented or detected.
    """
    paths = sorted((root / task).glob(SPLIT_FILES.format(split=split)))
    return [READERS[task](row) for row in pq.read_table(paths).to_pylist()]


def read_class_names(root: Path) -> list[str]:
    """Return the classes of one classification task, as Mars-Bench names them.

    Args:
        root: The task's directory.

    Returns:
        names: Each class's name, by its index.
    """
    mapping = json.loads((root / CLASS_NAMES_FILE).read_text())
    return [name for _, name in mapping.values()]


def write_resolution(root: Path, resolution: Resolution) -> None:
    """Write what one resolution's images are beside its tasks.

    Args:
        root: The resolution's directory, a folder per task.
        resolution: The ground side of one pixel and the clip of an image.
    """
    root.mkdir(parents=True, exist_ok=True)
    (root / RESOLUTION_FILE).write_text(json.dumps(asdict(resolution)))


def read_resolution(root: Path) -> Resolution:
    """Return what one resolution's images are, as written beside its tasks.

    Args:
        root: The resolution's directory, a folder per task.

    Returns:
        resolution: The ground side of one pixel and the clip of an image.
    """
    return Resolution(**json.loads((root / RESOLUTION_FILE).read_text()))
