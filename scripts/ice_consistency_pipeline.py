#!/usr/bin/env python
"""The SWIM ice labels of every grid tile and evaluation box, here or with dh=true."""

from __future__ import annotations

from collections.abc import Sequence

import hydra
from dhub import store, submit
from digitalhub_runtime_python import handler
from omegaconf import DictConfig

from ice_consistency.configs import read_ice_consistency_settings
from ice_consistency.labels import write_evaluation_ice_labels, write_grid_ice_labels

SWITCHES = ("force", "dh", "ref")


def write_every_ice_label(force: bool, overrides: Sequence[str] = ()) -> None:
    """Label the grid tiles and the evaluation boxes with the ice under them.

    Args:
        force: Whether to fetch the SWIM maps again rather than read them.
        overrides: Hydra overrides of the ice consistency config file.
    """
    settings = read_ice_consistency_settings(overrides)
    write_grid_ice_labels(force, settings)
    write_evaluation_ice_labels(settings)


@handler(outputs=[store.ICE_CONSISTENCY])
def published_ice_labels(
    project, force: bool = False, workers: int | None = None, overrides=()
):
    """Label the grid and the evaluation boxes on DigitalHub, and publish them.

    Args:
        project: The DigitalHub project the folder is logged into.
        force: Whether to fetch the SWIM maps again rather than read them.
        workers: How many cores the job was sized with, unused by the labelling.
        overrides: Hydra overrides of the ice consistency config file.

    Returns:
        ice_consistency: The folder of the SWIM maps and every label they give.
    """
    store.download_published_folder(project, "labels", store.ARTIFACTS["labels"])
    write_every_ice_label(force, overrides)
    print("done", flush=True)
    return store.upload_folder_as_artifact(
        project, store.ICE_CONSISTENCY, store.ARTIFACTS[store.ICE_CONSISTENCY]
    )


@hydra.main(
    config_path="../configs",
    config_name="scripts/ice_consistency_pipeline",
    version_base="1.3",
)
def main(composed: DictConfig) -> None:
    """Label the grid and the evaluation boxes where it was asked for.

    Args:
        composed: The script's switches over the ice and the platform configs.
    """
    overrides = submit.command_line_stage_overrides(SWITCHES)
    if composed.dh:
        submit.submit_stage_run(
            "ice_consistency",
            composed.ref,
            composed.digitalhub,
            overrides,
            force=composed.force,
        )
    else:
        write_every_ice_label(composed.force, overrides)


if __name__ == "__main__":
    main()
