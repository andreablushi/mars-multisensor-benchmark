"""The 48 m images of one source, built a CTX observation at a time, many at once."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from mars_multisensor_dataset.building.config import training_settings
from mars_multisensor_dataset.building.models.settings import Preprocessing
from mars_multisensor_dataset.common.pool import cancellable_pool

from mars_bench.coarser.artifacts import read_samples, write_sample_observations
from mars_bench.coarser.building.cut import cut_samples
from mars_bench.coarser.building.fetch import fetch_ctx_observation
from mars_bench.coarser.configs import ctx_observation_path
from mars_bench.coarser.models import CoarserSample


def build_ctx_observation_file(
    path: Path,
    pdsid: str,
    samples: Sequence[CoarserSample],
    side_pixels: int,
    preprocessing: Preprocessing,
) -> None:
    """Fetch one CTX observation, calibrate it, and write every sample cut from it.

    Args:
        path: Where the samples are written.
        pdsid: The observation, as ODE names it.
        samples: The samples it is kept for.
        side_pixels: The side of every sample in pixels.
        preprocessing: The training build's reader settings, of which CTX reads its own.
    """
    fetch_ctx_observation(pdsid)
    observations = cut_samples(pdsid, samples, side_pixels, preprocessing)
    write_sample_observations(path, samples, observations)
    print(f"{pdsid}: {len(samples)} samples", flush=True)


def build_missing_ctx_observation_files(
    source_root: Path, side_pixels: int, workers: int | None = None
) -> None:
    """Build every file of one source not on disk, raising an error once all are tried.

    Args:
        source_root: The source's directory, holding its samples.
        side_pixels: The side of every sample in pixels.
        workers: How many observations are built at once, or None for the dataset's.
    """
    settings = training_settings(workers)
    by_pdsid = defaultdict(list)
    for one in read_samples(source_root, CoarserSample):
        for pdsid in one.pdsids:
            by_pdsid[pdsid].append(one)
    with cancellable_pool(ProcessPoolExecutor(settings.workers)) as pool:
        building = [
            pool.submit(
                build_ctx_observation_file,
                path,
                pdsid,
                samples,
                side_pixels,
                settings.preprocessing,
            )
            for pdsid, samples in by_pdsid.items()
            if not (path := ctx_observation_path(source_root, pdsid)).exists()
        ]
    for one in building:
        one.result()
