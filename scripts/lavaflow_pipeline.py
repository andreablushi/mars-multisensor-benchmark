#!/usr/bin/env python
"""The lava flow labels and builds: the reviewed crops, every candidate, or the list."""

from __future__ import annotations

import hydra
from dhub import build, store, submit
from digitalhub_runtime_python import handler
from omegaconf import DictConfig

from lavaflow import configs
from lavaflow.build import build_lavaflow_dataset, prepared_lavaflow_build
from lavaflow.labels import write_candidate_lavaflow_labels

PARSER = submit.runner_flags_parser(__doc__)
PARSER.add_argument(
    "--labels", action="store_true", help="list the candidate crops alone"
)
PARSER.add_argument(
    "--annotation",
    action="store_true",
    help="build every candidate crop to review, rather than the reviewed ones",
)
PARSER.add_argument(
    "--force",
    action="store_true",
    help="build again from nothing, rather than fill in what is missing",
)


@handler(outputs=[store.LAVAFLOW])
def published_lavaflow_labels(
    project, force: bool = False, workers: int | None = None, overrides=()
):
    """List the lava flow crops on DigitalHub, and publish the list.

    Args:
        project: The DigitalHub project the folder is logged into.
        force: Unused, since the list is always written anew.
        workers: How many cores the job was sized with, unused by the listing.
        overrides: Hydra overrides of the lava flow config file.

    Returns:
        lavaflow: The folder holding the candidate list.
    """
    store.download_published_folder(project, "coverage", store.ARTIFACTS["coverage"])
    write_candidate_lavaflow_labels(
        configs.read_lavaflow_settings(overrides=overrides).regions
    )
    print("done", flush=True)
    listed = configs.LAVAFLOW_ROOT / configs.LAVAFLOW_LABELS_NAME
    return store.upload_folder_as_artifact(
        project, store.LAVAFLOW, configs.LAVAFLOW_ROOT, [listed]
    )


@handler(outputs=["dataset"])
def published_lavaflow_build(
    project,
    force: bool = False,
    workers: int | None = None,
    overrides=(),
    annotation: bool = False,
):
    """Build the lava flow dataset on DigitalHub and publish what it left on disk.

    Args:
        project: The DigitalHub project the dataset is logged into.
        force: Whether to delete the candidates and build them from nothing.
        workers: How many products to build at once, as the job was sized.
        overrides: Hydra overrides of the lava flow config file.
        annotation: Whether every candidate is built, or only the reviewed crops.

    Returns:
        dataset: The published folder, one object per tile.
    """
    settings = configs.read_lavaflow_settings(workers, overrides).build
    store.download_published_folder(project, "selection", store.ARTIFACTS["selection"])
    store.download_published_folder(
        project,
        store.LAVAFLOW,
        configs.LAVAFLOW_ROOT,
        [configs.LAVAFLOW_LABELS_NAME, configs.LAVAFLOW_VERDICTS_PATH.name],
    )
    prepared = prepared_lavaflow_build(annotation, force)
    if prepared.fresh:
        subfolder = prepared.root.relative_to(configs.LAVAFLOW_ROOT).as_posix()
        store.delete_published_folder(project, store.LAVAFLOW, subfolder)
    return build.build_and_publish_dataset(
        project,
        store.LAVAFLOW,
        configs.LAVAFLOW_ROOT,
        prepared.root,
        settings,
        prepared.selections,
        prepared.fresh,
    )


@hydra.main(
    config_path="../configs",
    config_name="lavaflow",
    version_base="1.3",
)
def main(composed: DictConfig) -> None:
    """Run the listing or the build where it was asked for.

    Args:
        composed: The lava flow and the platform configs.

    Raises:
        SystemExit: With the build's exit code, when a product failed.
    """
    overrides = submit.command_line_stage_overrides()
    if FLAGS.labels and FLAGS.dh:
        submit.submit_stage_run(
            "lavaflow_labels", FLAGS.ref, composed.digitalhub, overrides
        )
    elif FLAGS.labels:
        write_candidate_lavaflow_labels(
            configs.read_lavaflow_settings(overrides=overrides).regions
        )
    elif FLAGS.dh:
        submit.submit_stage_run(
            "build_lavaflow",
            FLAGS.ref,
            composed.digitalhub,
            overrides,
            force=FLAGS.force,
            annotation=FLAGS.annotation,
        )
    elif code := build_lavaflow_dataset(
        configs.read_lavaflow_settings(overrides=overrides).build,
        FLAGS.annotation,
        FLAGS.force,
    ):
        raise SystemExit(code)


if __name__ == "__main__":
    FLAGS = submit.stripped_script_flags(PARSER)
    main()
