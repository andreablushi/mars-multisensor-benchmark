"""The 48 m build of one source: its samples grouped by CTX observation, all at once."""

from __future__ import annotations

from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from pathlib import Path

from mars_multisensor_dataset.building.config import training_settings
from mars_multisensor_dataset.building.models.settings import Preprocessing
from mars_multisensor_dataset.common.pool import cancellable_pool

from mars_bench.coarser.artifacts import read_coarser_samples
from mars_bench.coarser.building.artifacts import write_observation_samples
from mars_bench.coarser.building.calibrate import calibrated_samples
from mars_bench.coarser.building.fetch import fetch_ctx_observation
from mars_bench.coarser.configs import DATASET_FOLDER, observation_samples_path
from mars_bench.coarser.models import CoarserSample


def build_observation_samples(
    pdsid: str,
    samples: Sequence[CoarserSample],
    root: Path,
    side_m: float,
    preprocessing: Preprocessing,
) -> str | None:
    """Fetch and calibrate one CTX observation, and write every sample it is kept for.

    Args:
        pdsid: The observation, as ODE names it.
        samples: The samples it is kept for.
        root: The build's root, where the observation's file is written.
        side_m: The side of every sample in metres.
        preprocessing: The training build's reader settings, of which CTX reads its own.

    Returns:
        failure: What went wrong, or None once the observation's file is written.
    """
    try:
        fetch_ctx_observation(pdsid)
        observations = calibrated_samples(pdsid, samples, side_m, preprocessing)
        write_observation_samples(
            observation_samples_path(root, pdsid), samples, observations
        )
    except (RuntimeError, OSError) as error:
        return f"{pdsid}: {error}"
    print(f"{pdsid}: {len(samples)} samples", flush=True)
    return None


def build_coarser_dataset(
    source_root: Path, side_m: float, workers: int | None = None
) -> int:
    """Build every sample of one source, a file per CTX observation not yet written.

    Args:
        source_root: The source's directory, holding its samples.
        side_m: The side of every sample in metres.
        workers: How many observations are built at once, or None for the dataset's.

    Returns:
        code: A process exit code, non zero when any observation failed.
    """
    settings = training_settings(workers)
    root = source_root / DATASET_FOLDER
    root.mkdir(parents=True, exist_ok=True)
    by_pdsid: dict[str, list[CoarserSample]] = {}
    for one in read_coarser_samples(source_root):
        for pdsid in one.pdsids:
            if not observation_samples_path(root, pdsid).exists():
                by_pdsid.setdefault(pdsid, []).append(one)
    print(f"building {len(by_pdsid)} CTX observations", flush=True)
    with cancellable_pool(ProcessPoolExecutor(settings.workers)) as pool:
        failed = [
            one
            for one in pool.map(
                build_observation_samples,
                by_pdsid,
                by_pdsid.values(),
                repeat(root),
                repeat(side_m),
                repeat(settings.preprocessing),
            )
            if one
        ]
    for one in failed:
        print(f"failed {one}", flush=True)
    return int(bool(failed))
