"""The ice labels as written: one row per tile, every grid tile, box or split."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import BinaryIO

from mars_multisensor_dataset.common.disk import parquet

from ice_consistency.configs import ICE_LABELS_PATH
from ice_consistency.models import IceLabel

ICE_LABELS = parquet.schema_of(IceLabel)


def read_ice_labels(file: Path | BinaryIO = ICE_LABELS_PATH) -> list[IceLabel]:
    """Read back every tile one labels file holds, in the order they were written.

    Args:
        file: The labels file, on disk or already open: the grid's, the
            evaluation's or one split's.

    Returns:
        labels: One label per tile.
    """
    return parquet.read_rows(IceLabel, ICE_LABELS, file)


def write_ice_labels(labels: Sequence[IceLabel], path: Path = ICE_LABELS_PATH) -> None:
    """Write some tiles' ice labels down.

    Args:
        labels: One label per tile.
        path: The labels file: the grid's, the evaluation's or one split's.
    """
    parquet.write_rows(labels, ICE_LABELS, path)
