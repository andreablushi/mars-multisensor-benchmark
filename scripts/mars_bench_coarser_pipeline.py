#!/usr/bin/env python
"""ConeQuest and DoMars16k averaged from 6 m to 48 m, here or with --dh."""

from __future__ import annotations

import hydra
from dhub import store, submit
from digitalhub_runtime_python import handler
from omegaconf import DictConfig

from mars_bench.coarser.build import build_coarser_tasks
from mars_bench.coarser.configs import COARSER_ROOT
from mars_bench.configs import MARS_BENCH_ROOT, read_mars_bench_settings

PARSER = submit.runner_flags_parser(__doc__)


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
    build_coarser_tasks(read_mars_bench_settings(overrides))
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
    overrides = submit.command_line_stage_overrides()
    if FLAGS.dh:
        submit.submit_stage_run(
            "mars_bench_coarser", FLAGS.ref, composed.digitalhub, overrides
        )
    else:
        build_coarser_tasks(read_mars_bench_settings(overrides))


if __name__ == "__main__":
    FLAGS = submit.stripped_script_flags(PARSER)
    main()
