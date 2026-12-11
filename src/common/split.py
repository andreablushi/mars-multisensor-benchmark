"""Splitting labelled places into training, validation and test, groups dealt whole."""

from __future__ import annotations

import math
from collections.abc import Hashable, Sequence

import numpy as np
from sklearn.model_selection import StratifiedGroupKFold

SQUARE_DEG = 10.0


def square_of(
    centre_lat: float, centre_lon: float, side_deg: float = SQUARE_DEG
) -> tuple[int, int]:
    """Return the square of some degrees a side a place's centre lies in.

    Args:
        centre_lat: The latitude of the centre, in degrees.
        centre_lon: The longitude of the centre, in degrees.
        side_deg: The side of every square, in degrees.

    Returns:
        square: Its row and column of squares.
    """
    return math.floor(centre_lat / side_deg), math.floor(centre_lon / side_deg)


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
