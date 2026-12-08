"""Building one lava flow dataset on DigitalHub, published a checkpoint at a time."""

from __future__ import annotations

import os
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from mars_multisensor_dataset.analysis.selector.models.selection import Selection
from mars_multisensor_dataset.building import paths, runner
from mars_multisensor_dataset.building.models.settings import BuildSettings
from mars_multisensor_dataset.common.console import PLAIN_LOG_ENV

from dhub import store

if TYPE_CHECKING:
    from digitalhub.entities.artifact._base.entity import Artifact
    from digitalhub.entities.project._base.entity import Project


@dataclass(frozen=True, slots=True)
class DigitalHubBuild:
    """One build published in a subfolder, worked through from a job's small disk.

    Attributes:
        project: The DigitalHub project the dataset is logged into.
        name: The folder the dataset is published in.
        base: The directory the folder's keys are taken relative to.
        root: The dataset's own root directory, inside the base.
        workers: How many files are sent or fetched at once.
    """

    project: Project
    name: str
    base: Path
    root: Path
    workers: int

    def publish(self) -> Artifact:
        """Send every image file the disk holds, then the index, and free the disk.

        Returns:
            dataset: The published folder.
        """
        images = paths.image_paths(self.root)
        print(f"CHECKPOINT UPLOADING AND CLEANING {len(images):,} files", flush=True)
        # Whatever sits beside the images describes them, so it goes up after them
        index = sorted(one for one in self.root.iterdir() if one.is_file())
        dataset = store.upload_folder_as_artifact(
            self.project, self.name, self.base, images, index, self.workers
        )
        for image in images:
            image.unlink()
        return dataset

    def fetch(self, names: Sequence[str]) -> None:
        """Bring some files of the build back, by their path under its root."""
        subfolder = self.root.relative_to(self.base).as_posix()
        store.download_published_files(
            self.project, self.name, self.root, names, self.workers, subfolder
        )

    def delete(self, names: Sequence[str]) -> None:
        """Delete some files of the build from the store, by the same paths."""
        subfolder = self.root.relative_to(self.base).as_posix()
        store.delete_published_files(self.project, self.name, names, subfolder)

    def fetch_manifest(self, build: str, into: Path) -> None:
        """Bring the manifest of another build into a directory."""
        store.download_published_folder(
            self.project, f"dataset-{build}", into, [paths.DATASET_MANIFEST_NAME]
        )


def build_and_publish_dataset(
    project,
    name: str,
    base: Path,
    root: Path,
    settings: BuildSettings,
    picked: Sequence[Selection],
    force: bool,
):
    """Build one dataset on DigitalHub into a subfolder, and publish what it left.

    Args:
        project: The DigitalHub project the dataset is logged into.
        name: The folder the dataset is published in.
        base: The directory the folder's keys are taken relative to.
        root: Where the build is written, a subfolder of the base.
        settings: The settled choices for the build, sized as the job was.
        picked: The tiles to build, each with the observations it keeps.
        force: Whether to build from nothing rather than fill in what is missing.

    Returns:
        dataset: The published folder.

    Raises:
        RuntimeError: When a product failed.
    """
    os.environ[PLAIN_LOG_ENV] = "1"
    subfolder = root.relative_to(base).as_posix()
    # A job starts on an empty disk, so only the index of what is built comes down
    if not force:
        store.download_published_folder(
            project, name, root, paths.INDEX_NAMES, subfolder=subfolder
        )
    print(f"building the dataset as {settings.name}", flush=True)
    published = DigitalHubBuild(project, name, base, root, settings.workers)
    failed = runner.build_dataset(settings, picked, force, published, root)
    dataset = published.publish()
    if failed:
        raise RuntimeError(
            "the build had failures; what was published holds what finished"
        )
    print("done", flush=True)
    return dataset
