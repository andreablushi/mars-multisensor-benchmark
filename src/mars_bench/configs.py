"""Where the Mars-Bench part writes, and its settings."""

from __future__ import annotations

from collections.abc import Sequence

from mars_multisensor_dataset.common.config import load_config

from common.paths import CONFIGS_ROOT, VERSION_ROOT
from mars_bench.models import MarsBenchSettings

MARS_BENCH_ROOT = VERSION_ROOT / "mars_bench"

CLASS_NAMES = {
    "domars16k": (
        "Aeolian Straight",
        "Rough Terrain",
        "Cliff",
        "Aeolian Curved",
        "Textured Terrain",
        "Smooth Terrain",
        "Mass Wasting",
        "Ridge",
        "Slope Streaks",
        "Mounds",
        "Channel",
        "Gullies",
        "Crater Field",
        "Crater",
        "Mixed Terrain",
    ),
    "change_cls_ctx": ("No Change", "Change"),
}


def read_mars_bench_settings(overrides: Sequence[str] = ()) -> MarsBenchSettings:
    """Read `mars_bench.yaml` with its overrides.

    Args:
        overrides: Hydra overrides of the file, such as `coarser.side_m=10752`.

    Returns:
        settings: The tasks fetched at 6 m, and how the 48 m samples are labelled.
    """
    return load_config(
        "mars_bench", MarsBenchSettings, tuple(overrides), root=CONFIGS_ROOT
    )
