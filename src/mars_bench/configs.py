"""Where the Mars-Bench part writes, and its settings."""

from __future__ import annotations

from collections.abc import Sequence

from mars_multisensor_dataset.common.config import load_config

from common.paths import CONFIGS_ROOT, VERSION_ROOT
from mars_bench.models import MarsBenchSettings

MARS_BENCH_ROOT = VERSION_ROOT / "mars_bench"
CLASS_NAMES_FILE = "mapping.json"
SPLIT_FILES = "data/{split}-*.parquet"


def read_mars_bench_settings(overrides: Sequence[str] = ()) -> MarsBenchSettings:
    """Read `mars_bench.yaml` with its overrides.

    Args:
        overrides: Hydra overrides of the file, such as `coarser.pool=4`.

    Returns:
        settings: The tasks fetched at 6 m, and how two of them are averaged to 48 m.
    """
    return load_config(
        "mars_bench", MarsBenchSettings, tuple(overrides), root=CONFIGS_ROOT
    )
