"""Single files of a Mars-Bench task's dataset, from Hugging Face."""

from __future__ import annotations

from pathlib import Path

from huggingface_hub import hf_hub_download


def downloaded_task_file(repository: str, name: str, root: Path) -> Path:
    """Fetch one file of a task's dataset into a directory, unless it is there.

    Args:
        repository: The task's Hugging Face dataset.
        name: The file, as the dataset names it.
        root: The directory it is kept in.

    Returns:
        path: Where it is on disk.
    """
    return Path(hf_hub_download(repository, name, repo_type="dataset", local_dir=root))
