#!/usr/bin/env python
"""The SWIM ice labels of every grid tile, evaluation box and split, here or --dh."""

from __future__ import annotations

import hydra
from dhub import store, submit
from digitalhub_runtime_python import handler
from mars_multisensor_dataset.building.paths import (
    OBSERVATION_METADATA_NAME,
    dataset_root,
)
from omegaconf import DictConfig

from ice_consistency.configs import read_ice_consistency_settings
from ice_consistency.labels import write_every_ice_label

PARSER = submit.runner_flags_parser(__doc__)
PARSER.add_argument(
    "--force",
    action="store_true",
    help="fetch the SWIM maps again rather than read them",
)


@handler(outputs=[store.ICE_CONSISTENCY])
def published_ice_labels(
    project, force: bool = False, workers: int | None = None, overrides=()
):
    """Label the grid and the evaluation boxes on DigitalHub, split, and publish them.

    Args:
        project: The DigitalHub project the folder is logged into.
        force: Whether to fetch the SWIM maps again rather than read them.
        workers: How many cores the job was sized with, unused by the labelling.
        overrides: Hydra overrides of the ice consistency config file.

    Returns:
        ice_consistency: The folder of the SWIM maps and every label they give.
    """
    settings = read_ice_consistency_settings(overrides)
    build = settings.split.build
    store.download_published_folder(project, "labels", store.ARTIFACTS["labels"])
    store.download_published_folder(
        project, f"dataset-{build}", dataset_root(build), [OBSERVATION_METADATA_NAME]
    )
    write_every_ice_label(force, settings)
    print("done", flush=True)
    return store.upload_folder_as_artifact(
        project, store.ICE_CONSISTENCY, store.ARTIFACTS[store.ICE_CONSISTENCY]
    )


@hydra.main(
    config_path="../configs",
    config_name="ice_consistency",
    version_base="1.3",
)
def main(composed: DictConfig) -> None:
    """Label the grid and the evaluation boxes, and split, where it was asked for.

    Args:
        composed: The ice and the platform configs.
    """
    overrides = submit.command_line_stage_overrides()
    if FLAGS.dh:
        submit.submit_stage_run(
            "ice_consistency",
            FLAGS.ref,
            composed.digitalhub,
            overrides,
            force=FLAGS.force,
        )
    else:
        write_every_ice_label(FLAGS.force, read_ice_consistency_settings(overrides))


if __name__ == "__main__":
    FLAGS = submit.stripped_script_flags(PARSER)
    main()
