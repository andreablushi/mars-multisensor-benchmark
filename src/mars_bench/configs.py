"""Where the Mars-Bench part writes, and its settings."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from mars_multisensor_dataset.common.config import load_config

from common.models import ScriptSettings
from common.paths import CONFIGS_ROOT, VERSION_ROOT
from mars_bench.coarser.models import CoarserSettings

MARS_BENCH_ROOT = VERSION_ROOT / "mars_bench"
CLASS_NAMES_FILE = "mapping.json"

RESOLUTION_FILE = "resolution.json"
SPLIT_FILES = "data/{split}-*.parquet"


@dataclass(slots=True)
class MarsBenchSettings(ScriptSettings):
    """The tasks fetched at 6 m, and how two of them are averaged to 48 m.

    Attributes:
        building: The dataset's build settings, read for its CTX pool and clip alone.
        finer: The Hugging Face dataset of every task fetched at 6 m, by its name.
        coarser: How the 48 m tasks are averaged.
    """

    building: dict[str, Any]
    finer: dict[str, str]
    coarser: CoarserSettings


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
