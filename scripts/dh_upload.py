#!/usr/bin/env python
"""Publish the lava flow verdicts on DigitalHub, under the current version."""

from __future__ import annotations

import digitalhub as dh
import hydra
from dhub import store
from mars_multisensor_dataset.common.paths import CONFIGS_ROOT
from omegaconf import DictConfig, OmegaConf

from lavaflow import configs

OmegaConf.register_new_resolver("dataset_configs_root", CONFIGS_ROOT.as_posix)


@hydra.main(config_path="../configs", config_name="lavaflow", version_base="1.3")
def main(composed: DictConfig) -> None:
    """Upload the verdicts the lava flow annotation notebook wrote.

    Args:
        composed: The lava flow config, the platform's under `digitalhub`.
    """
    store.upload_folder_as_artifact(
        dh.get_or_create_project(composed.digitalhub.project),
        store.LAVAFLOW,
        configs.LAVAFLOW_ROOT,
        [configs.LAVAFLOW_VERDICTS_PATH],
    )


if __name__ == "__main__":
    main()
