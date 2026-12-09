"""Registering a version of one stage on DigitalHub, and starting it."""

from __future__ import annotations

from collections.abc import Collection, Sequence

import digitalhub as dh
from hydra.core.global_hydra import GlobalHydra
from hydra.core.hydra_config import HydraConfig
from mars_multisensor_dataset.building.preprocessing.ctx import isis
from omegaconf import DictConfig

from common.paths import REPO_ROOT


def command_line_stage_overrides(switches: Collection[str]) -> list[str]:
    """Return the command line's overrides of the stage's config, clearing Hydra.

    Args:
        switches: The script's own keys, left out with the platform's.

    Returns:
        overrides: The rest, which the stage composes its own config with.
    """
    left_out = {*switches, "digitalhub"}
    overrides = [
        one
        for one in HydraConfig.get().overrides.task
        if one.split("=")[0].lstrip("+~").split(".")[0] not in left_out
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
        ref: The branch, tag, or commit the platform clones.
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
