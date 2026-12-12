"""Splitting the tiles SWIM labels into training, validation and test, by place."""

from __future__ import annotations

import math
import zlib
from collections.abc import Hashable, Mapping, Sequence

import numpy as np
import pyarrow.parquet as pq
from mars_multisensor_dataset.building.paths import (
    OBSERVATION_METADATA_NAME,
    dataset_root,
)
from sklearn.model_selection import StratifiedGroupKFold

from ice_consistency.configs import SPLIT_DRAW, SQUARE_DEG
from ice_consistency.models import IceLabel


def square_of(centre_lat: float, centre_lon: float) -> tuple[int, int]:
    """Return the square of SQUARE_DEG degrees a place's centre lies in.

    Args:
        centre_lat: The latitude of the centre, in degrees.
        centre_lon: The longitude of the centre, in degrees.

    Returns:
        square: Its row and column of squares.
    """
    return math.floor(centre_lat / SQUARE_DEG), math.floor(centre_lon / SQUARE_DEG)


def balanced_kfold_split(
    names: Sequence[str],
    strata: Sequence[Hashable],
    groups: Sequence[Hashable],
    folds: int,
    seed: int,
) -> tuple[list[str], list[str], list[str]]:
    """Return some places split into training, validation and test, groups whole.

    Args:
        names: The places, in a fixed order.
        strata: What each place's folds are balanced on.
        groups: What each place is dealt with, a group never split.
        folds: How many equal folds they are dealt into, the first two held out.
        seed: What fixes the deal.

    Returns:
        training: The places of every other fold.
        validation: The places of the second fold.
        test: The places of the first fold.
    """
    dealt = StratifiedGroupKFold(folds, shuffle=True, random_state=seed).split(
        names, [str(one) for one in strata], [str(one) for one in groups]
    )
    test, validation, *rest = (held for _, held in dealt)
    return tuple(
        [names[at] for at in sorted(held)]
        for held in (np.concatenate(rest), validation, test)
    )


def read_build_tiles(build: str) -> set[str]:
    """Return every tile one dataset build holds an observation of.

    Args:
        build: The build, as the dataset names it.

    Returns:
        tiles: The tiles of its observation index.
    """
    path = dataset_root(build) / OBSERVATION_METADATA_NAME
    return set(pq.read_table(path, columns=["tile"]).column("tile").to_pylist())


def ice_tile_split(
    labels: Mapping[str, IceLabel], folds: int, seed: int
) -> tuple[list[str], list[str], list[str]]:
    """Return the labelled tiles split by square, balanced on their ice.

    Args:
        labels: Each tile's ice at both depths, keyed by the tile.
        folds: How many equal folds the tiles are dealt into.
        seed: The pretraining's dataset seed, the deal's own seed named from it.

    Returns:
        training: The training tiles.
        validation: The validation tiles.
        test: The test tiles.
    """
    tiles = sorted(labels)
    return balanced_kfold_split(
        tiles,
        [(labels[tile].ice_1_5m, labels[tile].ice_5m) for tile in tiles],
        [square_of(labels[tile].centre_lat, labels[tile].centre_lon) for tile in tiles],
        folds,
        zlib.crc32(f"{seed}/{SPLIT_DRAW}".encode()),
    )
