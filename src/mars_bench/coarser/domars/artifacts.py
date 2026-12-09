"""The DoMars16k labels of every chip, written and read back."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from mars_multisensor_dataset.common.disk import parquet

from mars_bench.coarser.domars.configs import LABELS, LABELS_NAME
from mars_bench.coarser.domars.models import DoMarsLabel


def write_domars_labels(root: Path, labels: Sequence[DoMarsLabel]) -> None:
    """Write every chip's place and landform.

    Args:
        root: The DoMars16k directory.
        labels: Every chip's label.
    """
    parquet.write_rows(labels, LABELS, root / LABELS_NAME)


def read_domars_labels(root: Path) -> list[DoMarsLabel]:
    """Read back every chip's place and landform, in the order they were written.

    Args:
        root: The DoMars16k directory.

    Returns:
        labels: Every chip's label.
    """
    return parquet.read_rows(DoMarsLabel, LABELS, root / LABELS_NAME)
