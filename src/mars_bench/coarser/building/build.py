"""The 48 m build of one source: its samples grouped by scan, every scan at once."""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from pathlib import Path

from mars_multisensor_dataset.building.config import training_settings
from mars_multisensor_dataset.common.disk import parquet
from mars_multisensor_dataset.common.pool import cancellable_pool

from mars_bench.coarser.building.scan import scan_build_failure
from mars_bench.coarser.configs import DATASET_FOLDER, SAMPLES, SAMPLES_NAME
from mars_bench.coarser.models import CoarserSample


def build_coarser_dataset(
    source_root: Path, side_m: float, workers: int | None = None
) -> int:
    """Build every sample of one source, a file per CTX scan, as the training build.

    Args:
        source_root: The source's directory, holding its samples.
        side_m: The side of every sample in metres.
        workers: How many scans are built at once, or None for the dataset's.

    Returns:
        code: A process exit code, non zero when any scan failed.
    """
    settings = training_settings(workers)
    root = source_root / DATASET_FOLDER
    root.mkdir(parents=True, exist_ok=True)
    by_scan: dict[str, list[CoarserSample]] = {}
    for one in parquet.read_rows(CoarserSample, SAMPLES, source_root / SAMPLES_NAME):
        for scan in one.scans:
            by_scan.setdefault(scan, []).append(one)
    print(f"building {len(by_scan)} CTX scans", flush=True)
    with cancellable_pool(ProcessPoolExecutor(settings.workers)) as pool:
        failed = [
            one
            for one in pool.map(
                scan_build_failure,
                by_scan,
                by_scan.values(),
                repeat(root),
                repeat(side_m),
                repeat(settings.preprocessing),
            )
            if one
        ]
    for one in failed:
        print(f"failed {one}", flush=True)
    return int(bool(failed))
