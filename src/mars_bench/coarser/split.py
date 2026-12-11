"""Splitting the 48 m samples into training, validation and test, by place."""

from __future__ import annotations

from collections.abc import Sequence

from common.split import balanced_kfold_split, square_of
from mars_bench.artifacts import decoded_pixels
from mars_bench.coarser.conequest.configs import CONEQUEST_SQUARE_DEG
from mars_bench.coarser.conequest.models import ConeImage
from mars_bench.coarser.domars.models import DoMarsSample


def split_conequest(
    images: Sequence[ConeImage], folds: int, seed: int
) -> tuple[list[str], list[str], list[str]]:
    """Return the ConeQuest images split by square, balanced on holding a cone.

    Args:
        images: Every image.
        folds: How many equal folds the images are dealt into.
        seed: What fixes the deal.

    Returns:
        training: The training images.
        validation: The validation images.
        test: The test images.
    """
    return balanced_kfold_split(
        [one.sample for one in images],
        [bool(decoded_pixels(one.mask).any()) for one in images],
        [
            square_of(one.centre_lat, one.centre_lon, CONEQUEST_SQUARE_DEG)
            for one in images
        ],
        folds,
        seed,
    )


def split_domars(
    chips: Sequence[DoMarsSample], folds: int, seed: int
) -> tuple[list[str], list[str], list[str]]:
    """Return the DoMars16k chips split by square, balanced on their landform.

    Args:
        chips: Every chip.
        folds: How many equal folds the chips are dealt into.
        seed: What fixes the deal.

    Returns:
        training: The training chips.
        validation: The validation chips.
        test: The test chips.
    """
    return balanced_kfold_split(
        [one.sample for one in chips],
        [one.label for one in chips],
        [square_of(one.centre_lat, one.centre_lon) for one in chips],
        folds,
        seed,
    )
