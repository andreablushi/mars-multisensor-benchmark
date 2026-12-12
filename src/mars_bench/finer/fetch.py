"""The 6 m tasks fetched from Hugging Face as Mars-Bench publishes them."""

from __future__ import annotations

from collections.abc import Mapping

from huggingface_hub import snapshot_download

from mars_bench.artifacts import write_resolution
from mars_bench.finer.configs import FINER_RESOLUTION, FINER_ROOT, LEFT_OUT


def download_finer_tasks(tasks: Mapping[str, str]) -> None:
    """Fetch every task's splits as Mars-Bench publishes them, and their resolution.

    Args:
        tasks: The Hugging Face dataset of every task, by its name.
    """
    for name, repository in tasks.items():
        snapshot_download(
            repository,
            repo_type="dataset",
            local_dir=FINER_ROOT / name,
            ignore_patterns=list(LEFT_OUT),
        )
        print(f"mars-bench: {name} fetched", flush=True)
    write_resolution(FINER_ROOT, FINER_RESOLUTION)
