#!/usr/bin/env python
"""The Mars-Bench sources at 48 m: labelled, or built from CTX, here or with dh=true."""

from __future__ import annotations

import os
from collections.abc import Sequence

import hydra
from dhub import store, submit
from digitalhub_runtime_python import handler
from mars_multisensor_dataset.building.preprocessing.ctx.isis import install_isis
from omegaconf import DictConfig

from mars_bench.coarser.building.build import build_missing_ctx_observation_files
from mars_bench.coarser.conequest.labels import label_conequest
from mars_bench.coarser.configs import COARSER_ROOT, DATASET_FOLDER, SAMPLES_NAME
from mars_bench.coarser.domars.labels import label_domars16k
from mars_bench.coarser.models import CoarserSource
from mars_bench.configs import (
    CLASS_NAMES_FILE,
    MARS_BENCH_ROOT,
    read_mars_bench_settings,
)

SWITCHES = ("labels", "source", "dh", "ref")


def write_coarser_labels(source: str, overrides: Sequence[str] = ()) -> None:
    """Lay out one source's samples, label them and pick their CTX.

    Args:
        source: The source labelled, conequest or domars16k.
        overrides: Hydra overrides of the Mars-Bench config file.
    """
    settings = read_mars_bench_settings(overrides).coarser
    match CoarserSource(source):
        case CoarserSource.conequest:
            label_conequest(settings.conequest, settings.side_pixels)
        case CoarserSource.domars16k:
            label_domars16k(settings.domars16k)


def build_coarser(
    source: str, overrides: Sequence[str] = (), workers: int | None = None
) -> None:
    """Build one source's images from CTX, those already on disk left alone.

    Args:
        source: The source built, conequest or domars16k.
        overrides: Hydra overrides of the Mars-Bench config file.
        workers: How many CTX observations are built at once, or None for the dataset's.
    """
    side_pixels = read_mars_bench_settings(overrides).coarser.side_pixels
    build_missing_ctx_observation_files(COARSER_ROOT / source, side_pixels, workers)


@handler(outputs=[store.MARS_BENCH])
def published_coarser_labels(
    project,
    workers: int | None = None,
    overrides=(),
    source: str = CoarserSource.conequest,
):
    """Label one source on DigitalHub, and publish its samples and labels.

    Args:
        project: The DigitalHub project the folder is logged into.
        workers: How many cores the job was sized with, unused by the labelling.
        overrides: Hydra overrides of the Mars-Bench config file.
        source: The source labelled, conequest or domars16k.

    Returns:
        mars_bench: The folder holding the source's samples and labels.
    """
    write_coarser_labels(source, overrides)
    print("done", flush=True)
    return store.upload_folder_as_artifact(
        project,
        store.MARS_BENCH,
        MARS_BENCH_ROOT,
        [
            one
            for one in (COARSER_ROOT / source).iterdir()
            if one.name in (SAMPLES_NAME, CLASS_NAMES_FILE)
        ],
    )


@handler(outputs=[store.MARS_BENCH])
def published_coarser_build(
    project,
    workers: int | None = None,
    overrides=(),
    source: str = CoarserSource.conequest,
):
    """Build on DigitalHub one source's images not yet published, and publish them.

    Args:
        project: The DigitalHub project the folder is logged into.
        workers: How many CTX observations are built at once, as the job was sized.
        overrides: Hydra overrides of the Mars-Bench config file.
        source: The source built, conequest or domars16k.

    Returns:
        mars_bench: The folder holding the source's samples, a file per CTX observation.
    """
    if "ISISROOT" in os.environ:
        install_isis()
    root = COARSER_ROOT / source
    store.download_published_folder(
        project,
        store.MARS_BENCH,
        root,
        subfolder=root.relative_to(MARS_BENCH_ROOT).as_posix(),
    )
    try:
        build_coarser(source, overrides, workers)
    finally:
        published = store.upload_folder_as_artifact(
            project,
            store.MARS_BENCH,
            MARS_BENCH_ROOT,
            sorted((root / DATASET_FOLDER).iterdir()),
        )
    return published


@hydra.main(config_path="../configs", config_name="mars_bench", version_base="1.3")
def main(composed: DictConfig) -> None:
    """Run the labelling or the build where it was asked for.

    Args:
        composed: The Mars-Bench config, the platform's under `digitalhub`.

    Raises:
        ValueError: When the source is none of the 48 m ones.
    """
    source = CoarserSource(composed.source)
    overrides = submit.command_line_stage_overrides(SWITCHES)
    if composed.dh:
        submit.submit_stage_run(
            "mars_bench_labels" if composed.labels else "build_mars_bench",
            composed.ref,
            composed.digitalhub,
            overrides,
            source=source,
        )
    elif composed.labels:
        write_coarser_labels(source, overrides)
    else:
        build_coarser(source, overrides)


if __name__ == "__main__":
    main()
