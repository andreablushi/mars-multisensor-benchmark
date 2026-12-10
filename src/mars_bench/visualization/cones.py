"""The ConeQuest images at 48 m, each with its cones outlined and boxed."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import ipywidgets as widgets
import numpy as np
from mars_multisensor_dataset.visualization import panels
from mars_multisensor_dataset.visualization.labelled import TileStepper
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from mars_bench.coarser.conequest.models import (
    ConeDetectionLabel,
    ConeSegmentationLabel,
)
from mars_bench.coarser.models import CoarserSample
from mars_bench.visualization import config
from mars_bench.visualization.samples import shown_sample


def cone_image_widget(
    root: Path,
    samples: Sequence[CoarserSample],
    segmentation: Sequence[ConeSegmentationLabel],
    detection: Sequence[ConeDetectionLabel],
    side_m: float,
) -> widgets.Widget:
    """Step through every ConeQuest image, those with cones first offered.

    Args:
        root: The build's root, holding a file per CTX observation.
        samples: Every image.
        segmentation: The cone outlines of every image holding any.
        detection: The cone boxes of every image holding any.
        side_m: The side of every image in metres.

    Returns:
        stepper: The pickers, note and image, or a note when none is listed.
    """
    if not samples:
        return panels.unavailable(config.NOTHING_LISTED)
    outlines = {one.sample: one for one in segmentation}
    boxes = {one.sample: one for one in detection}
    ranked = {config.WITH_CONES: [], config.WITHOUT_CONES: []}
    for one in samples:
        held = config.WITH_CONES if one.sample in outlines else config.WITHOUT_CONES
        ranked[held].append(one)
    return ConeImageStepper(
        {name: held for name, held in ranked.items() if held},
        root,
        outlines,
        boxes,
        side_m,
    ).box


class ConeImageStepper(TileStepper):
    """The ConeQuest images, stepped through with and without cones.

    Attributes:
        box: The stepper's pickers, note and image, as one widget.
    """

    def __init__(
        self,
        ranked: dict[str, list[CoarserSample]],
        root: Path,
        outlines: dict[str, ConeSegmentationLabel],
        boxes: dict[str, ConeDetectionLabel],
        side_m: float,
    ) -> None:
        """Build the pickers, the images with cones offered first.

        Args:
            ranked: The images with cones and those without, in the order stepped.
            root: The build's root, holding a file per CTX observation.
            outlines: The cone outlines of every image holding any, by its name.
            boxes: The cone boxes of every image holding any, by its name.
            side_m: The side of every image in metres.
        """
        self._root = root
        self._outlines = outlines
        self._boxes = boxes
        self._side_m = side_m
        super().__init__(ranked, widgets.Box())
        self._group.description = "Images:"
        self._tile.description = "Image:"

    def _name(self, label: CoarserSample) -> str:
        """Return what the image picker calls one image."""
        return label.sample

    def _drawn(self, label: CoarserSample) -> widgets.Widget:
        """Draw one image twice, its cones outlined and then boxed."""
        return cone_image_panel(
            self._root,
            label,
            self._outlines.get(label.sample),
            self._boxes.get(label.sample),
            self._side_m,
        )

    def _place(self) -> str:
        """Return the chosen image's place in its group and its cones."""
        outline = self._outlines.get(self._tile.value.sample)
        cones = outline.resolved if outline else ()
        resolved = sum(cones)
        return (
            f"{self._tile.index + 1} of {len(self._tile.options)}, "
            f"{resolved} cones resolved at 48 m, {len(cones) - resolved} not"
        )


def cone_image_panel(
    root: Path,
    sample: CoarserSample,
    outline: ConeSegmentationLabel | None,
    box: ConeDetectionLabel | None,
    side_m: float,
) -> widgets.Widget:
    """Draw one image beside itself, its cones outlined and then boxed.

    Args:
        root: The build's root, holding a file per CTX observation.
        sample: The image.
        outline: Its cone outlines, or None when it holds no cone.
        box: Its cone boxes, or None when it holds no cone.
        side_m: Its side in metres.

    Returns:
        panel: The two panels rendered, or a note when the image is not on disk.
    """
    figure = Figure(figsize=config.FIGURE_SIZE, layout="constrained")
    axes = figure.subplots(1, 2)
    for axis, task in zip(axes, config.TASKS, strict=True):
        pdsids = shown_sample(axis, root, sample, side_m)
        if pdsids is None:
            return panels.unavailable(config.NOT_BUILT)
        panels.titled(axis, task)
    figure.suptitle(
        f"{sample.sample}, {sample.centre_lat:.2f}° N {sample.centre_lon:.2f}° E,"
        f" {pdsids}",
        fontsize=14,
    )
    if outline is not None:
        bounds = np.append(outline.outline_starts, len(outline.outline_east_m))
        for first, last, resolved in zip(
            bounds[:-1], bounds[1:], outline.resolved, strict=True
        ):
            axes[0].plot(
                outline.outline_east_m[first:last],
                outline.outline_north_m[first:last],
                color=config.RESOLVED if resolved else config.UNRESOLVED,
                linewidth=config.OUTLINE_WIDTH,
            )
    if box is not None:
        for west, east, south, north, resolved in zip(
            box.west_m, box.east_m, box.south_m, box.north_m, box.resolved, strict=True
        ):
            axes[1].add_patch(
                Rectangle(
                    (west, south),
                    east - west,
                    north - south,
                    fill=False,
                    edgecolor=config.RESOLVED if resolved else config.UNRESOLVED,
                    linewidth=config.OUTLINE_WIDTH,
                )
            )
    return panels.rendered(figure)
