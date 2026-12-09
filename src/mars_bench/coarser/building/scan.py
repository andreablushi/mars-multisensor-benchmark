"""One CTX scan fetched and calibrated as the dataset does, and its samples cut."""

from __future__ import annotations

import shutil
from collections.abc import Sequence
from pathlib import Path

import httpx
from mars_multisensor_dataset.building.configs import ctx
from mars_multisensor_dataset.building.download.ctx import fetch, place
from mars_multisensor_dataset.building.models.settings import Preprocessing
from mars_multisensor_dataset.building.preprocessing.ctx.read import read_observation
from mars_multisensor_dataset.common.fetch.http import REQUEST_TIMEOUT, TLS_CONTEXT

from mars_bench.coarser.building.project import projected_sample
from mars_bench.coarser.building.write import scan_samples_path, write_scan_samples
from mars_bench.coarser.models import CoarserSample


def scan_build_failure(
    pdsid: str,
    samples: Sequence[CoarserSample],
    root: Path,
    side_m: float,
    preprocessing: Preprocessing,
) -> str | None:
    """Fetch and calibrate one scan, cut every sample it is kept for, and write them.

    Args:
        pdsid: The scan, as ODE names it.
        samples: The samples it is kept for.
        root: The build's root, where the scan's file is written.
        side_m: The side of every sample in metres.
        preprocessing: The training build's reader settings, of which CTX reads its own.

    Returns:
        failure: What went wrong, or None once the scan's file is written.
    """
    identifier = pdsid.lower()
    try:
        with httpx.Client(verify=TLS_CONTEXT, timeout=REQUEST_TIMEOUT) as client:
            fetch(identifier, client, ())
        place(identifier)
        observation = read_observation(identifier, preprocessing)
        try:
            built = [projected_sample(observation, one, side_m) for one in samples]
            write_scan_samples(
                scan_samples_path(root, pdsid),
                samples,
                built,
                ctx.PIXEL_RESOLUTION_M * observation.pool,
            )
        finally:
            shutil.rmtree(observation.cube.parent, ignore_errors=True)
    except (RuntimeError, OSError) as error:
        return f"{pdsid}: {error}"
    print(f"{pdsid}: {len(samples)} samples", flush=True)
    return None
