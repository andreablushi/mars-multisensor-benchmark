"""Splitting the 48 m samples into training, validation and test, by place."""

from __future__ import annotations

from collections.abc import Sequence

from common.split import balanced_kfold_split, square_of
from mars_bench.coarser.conequest.models import ConeSegmentationLabel
from mars_bench.coarser.domars.models import DoMarsLabel


def cone_image_split(
    labels: Sequence[ConeSegmentationLabel], folds: int, seed: int
) -> tuple[list[str], list[str], list[str]]:
    """Return the ConeQuest images split by subtile, balanced on holding a cone.

    Args:
        labels: Each image's cones.
        folds: How many equal folds the images are dealt into.
        seed: What fixes the deal.

    Returns:
        training: The training images.
        validation: The validation images.
        test: The test images.
    """
    return balanced_kfold_split(
        [one.sample for one in labels],
        [any(one.resolved) for one in labels],
        [one.subtile for one in labels],
        folds,
        seed,
    )


def chip_split(
    labels: Sequence[DoMarsLabel], folds: int, seed: int
) -> tuple[list[str], list[str], list[str]]:
    """Return the DoMars16k chips split by square, balanced on their landform.

    Args:
        labels: Each chip's place and landform.
        folds: How many equal folds the chips are dealt into.
        seed: What fixes the deal.

    Returns:
        training: The training chips.
        validation: The validation chips.
        test: The test chips.
    """
    return balanced_kfold_split(
        [one.sample for one in labels],
        [one.label for one in labels],
        [square_of(one.centre_lat, one.centre_lon) for one in labels],
        folds,
        seed,
    )
