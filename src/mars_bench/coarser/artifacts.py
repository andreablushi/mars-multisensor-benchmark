"""The 48 m samples of one source, written once labelled and read back to build them."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from mars_multisensor_dataset.common.disk import parquet

from mars_bench.coarser.configs import SAMPLES, SAMPLES_NAME
from mars_bench.coarser.models import CoarserSample


def write_coarser_samples(root: Path, samples: Sequence[CoarserSample]) -> None:
    """Write every sample of one source.

    Args:
        root: The source's directory.
        samples: Its samples.
    """
    parquet.write_rows(samples, SAMPLES, root / SAMPLES_NAME)


def read_coarser_samples(root: Path) -> list[CoarserSample]:
    """Read back every sample of one source, in the order they were written.

    Args:
        root: The source's directory.

    Returns:
        samples: Its samples.
    """
    return parquet.read_rows(CoarserSample, SAMPLES, root / SAMPLES_NAME)
