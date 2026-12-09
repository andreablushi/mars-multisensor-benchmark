"""The folders a platform run publishes to the store, and reads back from it."""

from __future__ import annotations

import shutil
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from itertools import batched, repeat
from pathlib import Path
from urllib.parse import urlparse

import digitalhub as dh
from digitalhub.stores.data.api import get_default_store
from mars_multisensor_dataset.analysis import paths as analysis_paths
from mars_multisensor_dataset.common.paths import VERSION
from mars_multisensor_dataset.common.pool import cancellable_pool

from ice_consistency.configs import ICE_CONSISTENCY_ROOT
from lavaflow.configs import LAVAFLOW_ROOT
from mars_bench.configs import MARS_BENCH_ROOT

ICE_CONSISTENCY = "ice-consistency"
LAVAFLOW = "lavaflow"
MARS_BENCH = "mars-bench"

ARTIFACTS = {
    "coverage": analysis_paths.COVERAGE_ROOT,
    "selection": analysis_paths.SELECTION_ROOT,
    "labels": analysis_paths.LABELS_ROOT,
    ICE_CONSISTENCY: ICE_CONSISTENCY_ROOT,
    LAVAFLOW: LAVAFLOW_ROOT,
    MARS_BENCH: MARS_BENCH_ROOT,
}
SHARED = ("coverage",)

DELETED_AT_ONCE = 1000


def published_artifact_name(name: str) -> str:
    """Return what one folder is published as, prefixed by its version unless shared."""
    return name if name in SHARED else f"{VERSION}-{name}"


def artifact_folder_key(name: str) -> str:
    """Return the folder one artifact is kept in, under its version unless shared."""
    return name if name in SHARED else f"{VERSION}/{name}"


def stored_folder_location(
    project, name: str, subfolder: str = ""
) -> tuple[object, str, str]:
    """Return the S3 client, bucket and key prefix one published folder lives under.

    Args:
        project: The DigitalHub project the folder belongs to.
        name: The folder, its version added unless shared.
        subfolder: The folder inside it the prefix ends at, or "" for its top.

    Returns:
        client: The S3 client, its credentials fresh.
        bucket: The bucket the folder is kept in.
        prefix: The key every object of the folder, or of its subfolder, starts with.
    """
    # A bare S3 client never refreshes itself, unlike the platform's own calls
    dh.refresh_token()
    root = get_default_store(project.name)
    inside = f"{subfolder}/" if subfolder else ""
    place = urlparse(
        f"{root}/{project.name}/artifacts/{artifact_folder_key(name)}/{inside}"
    )
    return dh.get_s3_client(), place.netloc, place.path.lstrip("/")


def upload_folder_as_artifact(
    project,
    name: str,
    root: Path,
    files: Sequence[Path] | None = None,
    last: Sequence[Path] = (),
    uploads: int = 16,
):
    """Publish files of one directory as a folder, many at once and a few after them.

    Args:
        project: The DigitalHub project to log the folder into.
        name: The folder, its version added unless shared.
        root: The directory the files sit in, which keys are taken relative to.
        files: What to send in any order, or None for every file under the root.
        last: What is sent one by one, only once every other file is up.
        uploads: How many files are sent at once.

    Returns:
        artifact: The logged artifact.
    """
    client, bucket, prefix = stored_folder_location(project, name)
    files = (
        [one for one in root.rglob("*") if one.is_file()] if files is None else files
    )
    going = sum(path.stat().st_size for path in [*files, *last])
    told = f"{len(files) + len(last):,} files, {going / 1e6:.0f} MB"
    print(f"uploading {name}, {told}", flush=True)
    keys = [prefix + path.relative_to(root).as_posix() for path in [*files, *last]]
    with cancellable_pool(ThreadPoolExecutor(uploads)) as sending:
        list(sending.map(client.upload_file, map(str, files), repeat(bucket), keys))
    for path, key in zip(last, keys[len(files) :], strict=True):
        client.upload_file(str(path), bucket, key)
    return project.new_artifact(
        name=published_artifact_name(name),
        kind="artifact",
        path=f"s3://{bucket}/{prefix}",
    )


def delete_published_folder(project, name: str, subfolder: str = "") -> None:
    """Delete every object one published folder holds, so it can be built anew.

    Args:
        project: The DigitalHub project the folder is logged into.
        name: The folder, its version added unless shared.
        subfolder: The folder inside it deleted alone, or "" for all of it.
    """
    client, bucket, prefix = stored_folder_location(project, name, subfolder)
    pages = client.get_paginator("list_objects_v2").paginate(
        Bucket=bucket, Prefix=prefix
    )
    held = [one["Key"] for page in pages for one in page.get("Contents", [])]
    names = [key[len(prefix) :] for key in held]
    delete_published_files(project, name, names, subfolder)


def delete_published_files(
    project, name: str, names: Sequence[str], subfolder: str = ""
) -> None:
    """Delete some files of one published folder, however deep they sit.

    Args:
        project: The DigitalHub project the folder is logged into.
        name: The folder, its version added unless shared.
        names: The files, each by its path inside the folder or its subfolder.
        subfolder: The folder inside it the paths start at, or "" for its top.
    """
    client, bucket, prefix = stored_folder_location(project, name, subfolder)
    print(f"deleting {name}/{subfolder}, {len(names):,} files", flush=True)
    for held in batched(names, DELETED_AT_ONCE):
        client.delete_objects(
            Bucket=bucket, Delete={"Objects": [{"Key": prefix + one} for one in held]}
        )


def download_published_folder(
    project,
    name: str,
    into: Path,
    names: Sequence[str] | None = None,
    downloads: int = 16,
    subfolder: str = "",
) -> None:
    """Bring a published folder back to disk, whole or only some files at its top.

    Args:
        project: The DigitalHub project the folder was logged into.
        name: The folder, its version added unless shared, possibly not yet published.
        into: The directory it lands in, replaced when the whole folder comes down.
        names: The files to bring down from the top of the folder, those missing
            skipped, or None for the whole folder.
        downloads: How many files are brought down at once.
        subfolder: The folder inside it brought down alone, or "" for its top.
    """
    client, bucket, prefix = stored_folder_location(project, name, subfolder)
    listed = client.get_paginator("list_objects_v2").paginate(
        Bucket=bucket, Prefix=prefix, **({"Delimiter": "/"} if names else {})
    )
    held = [one["Key"] for page in listed for one in page.get("Contents", [])]
    wanted = [key for key in held if names is None or key[len(prefix) :] in names]
    if not wanted:
        print(f"nothing is published as {name}, so this starts from none", flush=True)
        return
    if names is None:
        shutil.rmtree(into, ignore_errors=True)
    names = [key[len(prefix) :] for key in wanted]
    download_published_files(project, name, into, names, downloads, subfolder)


def download_published_files(
    project,
    name: str,
    into: Path,
    names: Sequence[str],
    downloads: int,
    subfolder: str = "",
) -> None:
    """Bring some files of a published folder back to disk, however deep they sit.

    Args:
        project: The DigitalHub project the folder was logged into.
        name: The folder, its version added unless shared.
        into: The directory they land in, laid out as the folder is.
        names: The files, each by its path inside the folder or its subfolder.
        downloads: How many files are brought down at once.
        subfolder: The folder inside it the paths start at, or "" for its top.
    """
    client, bucket, prefix = stored_folder_location(project, name, subfolder)
    files = [into / one for one in names]
    for one in files:
        one.parent.mkdir(parents=True, exist_ok=True)
    print(f"fetching {name}, {len(names):,} files", flush=True)
    keys = [prefix + one for one in names]
    with cancellable_pool(ThreadPoolExecutor(downloads)) as fetching:
        list(fetching.map(client.download_file, repeat(bucket), keys, map(str, files)))
