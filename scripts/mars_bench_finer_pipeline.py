#!/usr/bin/env python
"""The Mars-Bench tasks fetched as published at 6 m, here or with dh=true."""

from __future__ import annotations

from collections.abc import Sequence

import hydra
from dhub import store, submit
from digitalhub_runtime_python import handler
from omegaconf import DictConfig

from mars_bench.configs import MARS_BENCH_ROOT, read_mars_bench_settings
from mars_bench.finer.configs import FINER_ROOT
from mars_bench.finer.fetch import download_finer_tasks

SWITCHES = ("labels", "source", "dh", "ref")


def fetch_every_finer_task(overrides: Sequence[str] = ()) -> None:
    """Fetch every task as Mars-Bench publishes it.

    Args:
        overrides: Hydra overrides of the Mars-Bench config file.
    """
    download_finer_tasks(read_mars_bench_settings(overrides).finer.tasks)


@handler(outputs=[store.MARS_BENCH])
def published_finer_tasks(project, workers: int | None = None, overrides=()):
    """Fetch every task as Mars-Bench publishes it on DigitalHub, and publish them.

    Args:
        project: The DigitalHub project the folder is logged into.
        workers: How many cores the job was sized with, unused by the fetch.
        overrides: Hydra overrides of the Mars-Bench config file.

    Returns:
        mars_bench: The folder holding every task at 6 m.
    """
    fetch_every_finer_task(overrides)
    return store.upload_folder_as_artifact(
        project,
        store.MARS_BENCH,
        MARS_BENCH_ROOT,
        [
            one
            for one in FINER_ROOT.rglob("*")
            if one.is_file() and ".cache" not in one.parts
        ],
    )


@hydra.main(config_path="../configs", config_name="mars_bench", version_base="1.3")
def main(composed: DictConfig) -> None:
    """Fetch every task where it was asked for.

    Args:
        composed: The Mars-Bench config, the platform's under `digitalhub`.
    """
    overrides = submit.command_line_stage_overrides(SWITCHES)
    if composed.dh:
        submit.submit_stage_run(
            "mars_bench_finer", composed.ref, composed.digitalhub, overrides
        )
    else:
        fetch_every_finer_task(overrides)


if __name__ == "__main__":
    main()
