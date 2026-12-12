"""Where this repo lives on disk, under the dataset version it labels.

Importing it lets Hydra find the dataset's configs as `${dataset_configs_root:}`.
"""

from __future__ import annotations

from pathlib import Path

from mars_multisensor_dataset.common.paths import CONFIGS_ROOT as DATASET_CONFIGS_ROOT
from mars_multisensor_dataset.common.paths import VERSION
from omegaconf import OmegaConf

REPO_ROOT = Path(__file__).resolve().parents[2]

CONFIGS_ROOT = REPO_ROOT / "configs"
DATA_ROOT = REPO_ROOT / "data"
VERSION_ROOT = DATA_ROOT / VERSION if VERSION else DATA_ROOT

OmegaConf.register_new_resolver("dataset_configs_root", DATASET_CONFIGS_ROOT.as_posix)
