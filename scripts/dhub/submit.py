"""Registering a version of one stage on DigitalHub, and starting it."""

from __future__ import annotations

import sys
from argparse import ArgumentParser, Namespace
from collections.abc import Sequence

import digitalhub as dh
from hydra.core.global_hydra import GlobalHydra
from hydra.core.hydra_config import HydraConfig
from mars_multisensor_dataset.building.preprocessing.ctx import isis
from omegaconf import DictConfig

from common.paths import REPO_ROOT


def runner_flags_parser(description: str) -> ArgumentParser:
    """Return a parser of every pipeline script's flags, beside Hydra's overrides.

    Args:
        description: What the script does, shown by --help.

    Returns:
        parser: The parser holding --dh and --ref, for the script to add its own.
    """
    parser = ArgumentParser(description=description, allow_abbrev=False)
    parser.add_argument(
        "--dh", action="store_true", help="submit to DigitalHub instead of running here"
    )
    parser.add_argument(
        "--ref", default="main", help="with --dh, the branch or tag the platform clones"
    )
    return parser


def stripped_script_flags(parser: ArgumentParser) -> Namespace:
    """Read the script's flags off the command line, leaving Hydra its overrides.

    Args:
        parser: The script's flags.

    Returns:
        flags: What the command line set them to, their defaults elsewhere.
    """
    flags, sys.argv[1:] = parser.parse_known_args()
    return flags


def command_line_stage_overrides() -> list[str]:
    """Return the command line's overrides of the stage's config, clearing Hydra.

    Returns:
        overrides: All but the platform's, which the stage composes its own config with.
    """
    overrides = [
        one
        for one in HydraConfig.get().overrides.task
        if one.split("=")[0].lstrip("+~").split(".")[0] != "digitalhub"
    ]
    GlobalHydra.instance().clear()
    return overrides


def submit_stage_run(
    stage: str,
    ref: str,
    platform: DictConfig,
    overrides: Sequence[str] = (),
    **parameters,
) -> None:
    """Register a version of one stage from a pushed commit, and run it.

    Args:
        stage: The stage to submit, as `digitalhub.yaml` names its resources.
        ref: The branch or tag the platform clones.
        platform: The DigitalHub config, its overrides applied.
        overrides: Hydra overrides of the stage's own config, handed to the job.
        **parameters: What the handler is called with on the platform.
    """
    asked = platform.resources[stage]
    # The job installs the repository's requirements itself, so no image is built
    function = dh.get_or_create_project(platform.project).new_function(
        name=stage.replace("_", "-"),
        kind="python",
        python_version=platform.python_version,
        base_image=platform.base_image,
        code_src=f"git+{platform.repository}#{ref}",
        handler="scripts.dhub.job:installed_stage_outputs",
        requirements=str(REPO_ROOT / "requirements.txt"),
    )

    # Start the job, told where the clone lands and what the box holds
    root = platform.source_root
    run = function.run(
        action="job",
        profile=asked.profile + ("-shared" if asked.get("shared") else ""),
        resources={"cpu": str(asked.cpu), "mem": asked.memory, "disk": asked.disk},
        secrets=["DHCORE_PERSONAL_ACCESS_TOKEN"],
        envs=[
            {"name": "PYTHONPATH", "value": f"{root}:{root}/src:{root}/scripts"},
            *(isis.ENVS if asked.get("isis") else []),
        ],
        parameters={
            "stage": stage,
            "arguments": parameters
            | {"workers": asked.cpu}
            | ({"overrides": list(overrides)} if overrides else {}),
            "requirements": function.spec.requirements,
            "dataset_archive": platform.dataset_archive,
        },
        wait=False,
    )
    print(run.key)
