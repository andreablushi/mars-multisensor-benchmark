"""Where the lava flow part writes, what a verdict can be, and its settings."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from mars_multisensor_dataset.building.models.settings import BuildSettings
from mars_multisensor_dataset.common.config import load_config
from mars_multisensor_dataset.common.maths.box import Boxed

from common.models import ScriptSettings
from common.paths import CONFIGS_ROOT, VERSION_ROOT

LAVAFLOW_ROOT = VERSION_ROOT / "lavaflow"
CANDIDATES_ROOT = LAVAFLOW_ROOT / "candidates"
DATASET_ROOT = LAVAFLOW_ROOT / "dataset"

LAVAFLOW_VERDICTS_PATH = LAVAFLOW_ROOT / "verdicts_lavaflow.json"

LAVAFLOW_LABELS_NAME = "lavaflow_labels.parquet"

REFLECTOR = "reflector"
NONE = "none"
UNSURE = "unsure"
KEPT_VERDICTS = (REFLECTOR, NONE)


@dataclass(slots=True)
class LavaFlowRegion(Boxed):
    """One region a paper reports reflectors in, and the tracks it names there.

    Attributes:
        source: The paper the region and its tracks are read from.
        min_lat: The southernmost latitude of the region in degrees.
        max_lat: The northernmost latitude of the region in degrees.
        west_lon: The westernmost longitude of the region in degrees, 0 to 360.
        east_lon: The easternmost longitude of the region in degrees, 0 to 360.
        tracks: The tracks the paper names, as ODE names them, such as "s_00495001".
    """

    source: str
    min_lat: float
    max_lat: float
    west_lon: float
    east_lon: float
    tracks: list[str]


@dataclass(slots=True)
class LavaFlowSettings(ScriptSettings):
    """The settled choices for listing the reflector crops, and for building them.

    Attributes:
        labels: Whether the script lists the candidate crops alone.
        annotation: Whether it builds every candidate, rather than the reviewed ones.
        force: Whether it builds from nothing, rather than fill in what is missing.
        regions: Every region a paper reports reflectors in, by its name.
        build: How the crops are built, over the dataset's own build choices.
    """

    labels: bool
    annotation: bool
    force: bool
    regions: dict[str, LavaFlowRegion]
    build: BuildSettings


def read_lavaflow_settings(
    workers: int | None = None, overrides: Sequence[str] = ()
) -> LavaFlowSettings:
    """Read `lavaflow.yaml` with its overrides, its build's workers unless None.

    Args:
        workers: How many products the build fetches at once, or None for the yaml's.
        overrides: Hydra overrides of the file, such as `build.name=x`.

    Returns:
        settings: Every region and its tracks, and the build of their crops.
    """
    workers_override = () if workers is None else (f"build.workers={workers}",)
    return load_config(
        "lavaflow",
        LavaFlowSettings,
        (*overrides, *workers_override),
        root=CONFIGS_ROOT,
    )


def lavaflow_build_root(annotation: bool) -> Path:
    """Return where the build is written, the candidates or the reviewed crops.

    Args:
        annotation: Whether every candidate is built, or only the reviewed crops.

    Returns:
        root: The build's root directory.
    """
    return CANDIDATES_ROOT if annotation else DATASET_ROOT
