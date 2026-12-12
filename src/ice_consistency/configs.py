"""Where the ice consistency part writes, the SWIM maps' constants, and its settings."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from mars_multisensor_dataset.common.config import load_config

from common.models import ScriptSettings
from common.paths import CONFIGS_ROOT, VERSION_ROOT

ICE_CONSISTENCY_ROOT = VERSION_ROOT / "ice_consistency"
EVALUATION_ROOT = ICE_CONSISTENCY_ROOT / "evaluation"

SWIM_MAPS_PATH = ICE_CONSISTENCY_ROOT / "maps.zip"
SWIM_RADAR_PATH = ICE_CONSISTENCY_ROOT / "radar.zip"

ICE_LABELS_NAME = "ice_labels.parquet"
ICE_LABELS_PATH = ICE_CONSISTENCY_ROOT / ICE_LABELS_NAME
SPLITS = ("train", "val", "test")
SPLIT_LABELS_FILE = "splits/{split}.parquet"
SPLIT_DRAW = "benchmark/split"
SQUARE_DEG = 10.0

LAYERS = {
    "Ci_1_5": (SWIM_MAPS_PATH, "SWIM4MIM_Ci_1_5.tif"),
    "Ci_5": (SWIM_MAPS_PATH, "SWIM4MIM_Ci_5.tif"),
    "RS": (SWIM_RADAR_PATH, "SWIM2_RS.tif"),
}

ARCHIVES = {
    SWIM_MAPS_PATH: (
        "https://swim.psi.edu/SWIM4MIMProducts.php",
        ("Ci_1_5-GeoTIFF", "Ci_5-GeoTIFF"),
    ),
    SWIM_RADAR_PATH: (
        "https://swim.psi.edu/SWIM2Products.php",
        ("C_RS-GeoTIFF",),
    ),
}

# Every map is simple cylindrical at 20 pixels a degree, from 180W and 60N.
PIXELS_PER_DEGREE = 20
WEST_LON = -180.0
NORTH_LAT = 60.0

GRID_POINTS = 11
GRID_SPACING_KM = 3.0


@dataclass(slots=True)
class IceSplitSettings:
    """How the labelled tiles of one dataset build are split for the finetune.

    Attributes:
        build: The dataset build whose tiles are split.
        folds: How many equal folds the tiles are dealt into by square.
        seed: The pretraining's dataset seed, the deal's own seed named from it.
    """

    build: str
    folds: int
    seed: int


@dataclass(slots=True)
class IceConsistencySettings(ScriptSettings):
    """The settled choices for sampling the SWIM maps under every tile.

    Attributes:
        force: Whether the script fetches the SWIM maps again rather than read them.
        threshold_1_5m: The consistency from which a point is icy between 1 and 5 m.
        threshold_5m: The consistency from which a point is icy below 5 m.
        icy_share: The share of its points icy at a depth from which a tile is.
        split: How the labelled tiles of one build are split.
    """

    force: bool
    threshold_1_5m: float
    threshold_5m: float
    icy_share: float
    split: IceSplitSettings


def read_ice_consistency_settings(
    overrides: Sequence[str] = (),
) -> IceConsistencySettings:
    """Read `ice_consistency.yaml` with its overrides into the SWIM sampling settings.

    Args:
        overrides: Hydra overrides of the file, such as `icy_share=0.6`.

    Returns:
        settings: The thresholds and the icy share every tile is labelled with.
    """
    return load_config(
        "ice_consistency", IceConsistencySettings, tuple(overrides), root=CONFIGS_ROOT
    )
