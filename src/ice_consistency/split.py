"""Splitting the tiles SWIM labels into training, validation and test, by place."""

from __future__ import annotations

from collections.abc import Mapping

from common.split import balanced_kfold_split, square_of
from ice_consistency.models import IceLabel


def ice_tile_split(
    labels: Mapping[str, IceLabel], folds: int, seed: int
) -> tuple[list[str], list[str], list[str]]:
    """Return the labelled tiles split by square, balanced on their ice.

    Args:
        labels: Each tile's ice at both depths, keyed by the tile.
        folds: How many equal folds the tiles are dealt into.
        seed: What fixes the deal.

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
        seed,
    )
