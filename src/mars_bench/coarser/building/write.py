"""One HDF5 file per CTX scan, a group per sample projected from it, read back."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import h5py
import numpy as np
from mars_multisensor_dataset.common.disk.files import atomic_path

from mars_bench.coarser.configs import SCAN_SUFFIX
from mars_bench.coarser.models import CoarserSample


def scan_samples_path(root: Path, pdsid: str) -> Path:
    """Return where the samples of one scan are written under a build's root."""
    return root / f"{pdsid.lower()}{SCAN_SUFFIX}"


def write_scan_samples(
    path: Path,
    samples: Sequence[CoarserSample],
    built: Sequence[tuple[np.ndarray, np.ndarray]],
    pixel_m: float,
) -> None:
    """Write every sample cut from one scan, a group each.

    Args:
        path: Where the scan's file is written.
        samples: The samples, whose names and centres are kept.
        built: Each sample's values and measured mask, rows from the north.
        pixel_m: The ground side of one stored pixel, in metres.
    """
    with atomic_path(path) as held, h5py.File(held, "w") as handle:
        for sample, (values, measured) in zip(samples, built, strict=True):
            group = handle.create_group(sample.sample)
            group.create_dataset("values", data=values, compression="gzip")
            group.create_dataset("measured", data=measured, compression="gzip")
            group.attrs.update(
                centre_lon=sample.centre_lon,
                centre_lat=sample.centre_lat,
                pixel_m=pixel_m,
            )


def read_sample_observations(
    root: Path, sample: CoarserSample
) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Read back every scan's view of one sample.

    Args:
        root: The build's root, holding a file per scan.
        sample: The sample read.

    Returns:
        observations: Each scan's values and measured mask, by its name, the scans
            not on disk or that measured none of the sample left out.
    """
    observations = {}
    for scan in sample.scans:
        path = scan_samples_path(root, scan)
        if not path.exists():
            continue
        with h5py.File(path) as handle:
            if sample.sample in handle:
                group = handle[sample.sample]
                observations[scan] = (group["values"][()], group["measured"][()])
    return observations
