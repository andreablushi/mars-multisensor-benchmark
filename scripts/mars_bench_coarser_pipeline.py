#!/usr/bin/env python
"""ConeQuest and DoMars16k averaged from 6 m to 48 m, here or with dh=true."""

from __future__ import annotations

from collections.abc import Sequence

import hydra
from dhub import store, submit
from digitalhub_runtime_python import handler
from mars_multisensor_dataset.common.paths import CONFIGS_ROOT
from omegaconf import DictConfig, OmegaConf

from mars_bench.coarser.conequest_build import build_conequest
from mars_bench.coarser.configs import COARSER_ROOT, COARSER_TASKS
from mars_bench.coarser.domars_build import build_domars16k
from mars_bench.configs import MARS_BENCH_ROOT, read_mars_bench_settings
from mars_bench.finer.configs import FINER_ROOT
from mars_bench.finer.fetch import download_finer_tasks

SWITCHES = ("dh", "ref")

OmegaConf.register_new_resolver("dataset_configs_root", CONFIGS_ROOT.as_posix)


def write_every_pooled_task(overrides: Sequence[str] = ()) -> None:
    """Fetch the 48 m tasks at 6 m, as Mars-Bench publishes them, and average them.

    Args:
        overrides: Hydra overrides of the Mars-Bench config file.
    """
    settings = read_mars_bench_settings(overrides)
    download_finer_tasks({task: settings.finer[task] for task in COARSER_TASKS})
    coarser = settings.coarser
    build_conequest(
        FINER_ROOT / "conequest_seg",
        COARSER_ROOT / "conequest_seg",
        coarser.pool,
        coarser.conequest_seg.cone_share,
    )
    build_domars16k(
        FINER_ROOT / "domars16k",
        COARSER_ROOT / "domars16k",
        coarser.pool,
        coarser.domars16k.kept,
        coarser.domars16k.dropped,
    )


@handler(outputs=[store.MARS_BENCH])
def published_coarser_tasks(project, workers: int | None = None, overrides=()):
    """Average the 48 m tasks on DigitalHub, and publish them.

    Args:
        project: The DigitalHub project the folder is logged into.
        workers: How many cores the job was sized with, unused by the averaging.
        overrides: Hydra overrides of the Mars-Bench config file.

    Returns:
        mars_bench: The folder holding every 48 m task.
    """
    write_every_pooled_task(overrides)
    return store.upload_folder_as_artifact(
        project,
        store.MARS_BENCH,
        MARS_BENCH_ROOT,
        [one for one in COARSER_ROOT.rglob("*") if one.is_file()],
    )


@hydra.main(config_path="../configs", config_name="mars_bench", version_base="1.3")
def main(composed: DictConfig) -> None:
    """Average the 48 m tasks where it was asked for.

    Args:
        composed: The Mars-Bench config, the platform's under `digitalhub`.
    """
    overrides = submit.command_line_stage_overrides(SWITCHES)
    if composed.dh:
        submit.submit_stage_run(
            "mars_bench_coarser", composed.ref, composed.digitalhub, overrides
        )
    else:
        write_every_pooled_task(overrides)


if __name__ == "__main__":
    main()
