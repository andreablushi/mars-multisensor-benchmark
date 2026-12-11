"""The notebook's figures of the 48 m tasks: cones outlined, landforms by class."""

from __future__ import annotations

from collections.abc import Sequence

from matplotlib import pyplot as plt
from matplotlib.figure import Figure

from mars_bench.models import ClassifiedImage, SegmentedImage


def cone_figure(images: Sequence[SegmentedImage], count: int) -> Figure:
    """Draw the first images holding a cone, each cone outlined.

    Args:
        images: The ConeQuest images at 48 m.
        count: How many are drawn.

    Returns:
        figure: The images in a row, the cones' edges in red.
    """
    held = [one for one in images if one.mask.any()][:count]
    figure, axes = plt.subplots(1, len(held), figsize=(2.2 * len(held), 2.4))
    for axis, one in zip(axes, held, strict=True):
        axis.imshow(one.image, cmap="gray")
        axis.contour(one.mask, levels=[0.5], colors="red", linewidths=0.8)
        axis.set_axis_off()
    figure.tight_layout()
    return figure


def landform_figure(
    images: Sequence[ClassifiedImage], names: Sequence[str], per_class: int
) -> Figure:
    """Draw the first chips of every class, a row each.

    Args:
        images: The DoMars16k chips at 48 m.
        names: Each class's name, by its number.
        per_class: How many chips a row holds.

    Returns:
        figure: A row per class, its name on the left.
    """
    figure, axes = plt.subplots(
        len(names), per_class, figsize=(1.4 * per_class + 1.6, 1.4 * len(names))
    )
    for label, row in enumerate(axes):
        chips = [one for one in images if one.label == label][:per_class]
        for axis, one in zip(row, chips, strict=False):
            axis.imshow(one.image, cmap="gray")
        for axis in row:
            axis.set_xticks([])
            axis.set_yticks([])
            axis.spines[:].set_visible(False)
        row[0].set_ylabel(names[label], rotation=0, ha="right", va="center")
    figure.tight_layout()
    return figure
