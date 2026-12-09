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

from mars_bench.coarser.building.build import build_coarser_dataset
from mars_bench.coarser.conequest.configs import CONEQUEST
from mars_bench.coarser.conequest.labels import write_conequest_labels
from mars_bench.coarser.configs import COARSER_ROOT, DATASET_FOLDER, SAMPLES_NAME
from mars_bench.coarser.domars.labels import write_domars_labels
from mars_bench.configs import MARS_BENCH_ROOT, read_mars_bench_settings

SWITCHES = ("labels", "source", "dh", "ref")


def write_coarser_labels(source: str, overrides: Sequence[str] = ()) -> None:
    """Lay out one source's samples, label them and pick their CTX scans.

    Args:
        source: The source labelled, conequest or domars16k.
        overrides: Hydra overrides of the Mars-Bench config file.
    """
    settings = read_mars_bench_settings(overrides).coarser
    if source == CONEQUEST:
        write_conequest_labels(settings.conequest, settings.side_m)
    else:
        write_domars_labels(settings.domars16k)


def build_coarser(
    source: str, overrides: Sequence[str] = (), workers: int | None = None
) -> int:
    """Build one source's samples from CTX.

    Args:
        source: The source built, conequest or domars16k.
        overrides: Hydra overrides of the Mars-Bench config file.
        workers: How many scans are built at once, or None for the dataset's.

    Returns:
        code: A process exit code, non zero when a scan failed.
    """
    side_m = read_mars_bench_settings(overrides).coarser.side_m
    return build_coarser_dataset(COARSER_ROOT / source, side_m, workers)


@handler(outputs=[store.MARS_BENCH])
def published_coarser_labels(
    project, workers: int | None = None, overrides=(), source: str = CONEQUEST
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
        sorted((COARSER_ROOT / source).glob("*.parquet")),
    )


@handler(outputs=[store.MARS_BENCH])
def published_coarser_build(
    project, workers: int | None = None, overrides=(), source: str = CONEQUEST
):
    """Build one source's samples from CTX on DigitalHub, and publish them.

    Args:
        project: The DigitalHub project the folder is logged into.
        workers: How many scans are built at once, as the job was sized.
        overrides: Hydra overrides of the Mars-Bench config file.
        source: The source built, conequest or domars16k.

    Returns:
        mars_bench: The folder holding the source's samples, a file per scan.

    Raises:
        RuntimeError: When a scan failed, once what finished is published.
    """
    if "ISISROOT" in os.environ:
        install_isis()
    root = COARSER_ROOT / source
    store.download_published_folder(
        project,
        store.MARS_BENCH,
        root,
        [SAMPLES_NAME],
        subfolder=root.relative_to(MARS_BENCH_ROOT).as_posix(),
    )
    failed = build_coarser(source, overrides, workers)
    published = store.upload_folder_as_artifact(
        project,
        store.MARS_BENCH,
        MARS_BENCH_ROOT,
        sorted((root / DATASET_FOLDER).iterdir()),
    )
    if failed:
        raise RuntimeError("some scans failed; what was published holds the rest")
    return published


@hydra.main(config_path="../configs", config_name="mars_bench", version_base="1.3")
def main(composed: DictConfig) -> None:
    """Run the labelling or the build where it was asked for.

    Args:
        composed: The Mars-Bench config, the platform's under `digitalhub`.

    Raises:
        SystemExit: With the build's exit code, when a scan failed.
    """
    overrides = submit.command_line_stage_overrides(SWITCHES)
    if composed.labels and composed.dh:
        submit.submit_stage_run(
            "mars_bench_labels",
            composed.ref,
            composed.digitalhub,
            overrides,
            source=composed.source,
        )
    elif composed.labels:
        write_coarser_labels(composed.source, overrides)
    elif composed.dh:
        submit.submit_stage_run(
            "build_mars_bench",
            composed.ref,
            composed.digitalhub,
            overrides,
            source=composed.source,
        )
    elif code := build_coarser(composed.source, overrides):
        raise SystemExit(code)


if __name__ == "__main__":
    main()
