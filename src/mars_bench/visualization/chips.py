"""The DoMars16k chips at 48 m, each in the middle of its sample."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import ipywidgets as widgets
from mars_multisensor_dataset.visualization import panels
from mars_multisensor_dataset.visualization.labelled import TileStepper
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from mars_bench.coarser.domars.models import DoMarsLabel
from mars_bench.coarser.models import CoarserSample
from mars_bench.visualization import config
from mars_bench.visualization.samples import shown_sample


def domars_chip_widget(
    root: Path,
    samples: Sequence[CoarserSample],
    labels: Sequence[DoMarsLabel],
    side_m: float,
) -> widgets.Widget:
    """Step through every DoMars16k chip, landform by landform.

    Args:
        root: The build's root, holding a file per CTX observation.
        samples: Every chip's sample.
        labels: Every chip's landform and ground.
        side_m: The side of every sample in metres.

    Returns:
        stepper: The pickers, note and sample, or a note when none is listed.
    """
    if not labels:
        return panels.unavailable(config.NOTHING_LISTED)
    ranked: dict[str, list[DoMarsLabel]] = {}
    for one in labels:
        ranked.setdefault(one.landform, []).append(one)
    return DoMarsChipStepper(
        ranked, root, {one.sample: one for one in samples}, side_m
    ).box


class DoMarsChipStepper(TileStepper):
    """The DoMars16k chips, stepped through landform by landform.

    Attributes:
        box: The stepper's pickers, note and sample, as one widget.
    """

    def __init__(
        self,
        ranked: dict[str, list[DoMarsLabel]],
        root: Path,
        samples: dict[str, CoarserSample],
        side_m: float,
    ) -> None:
        """Build the pickers, the first landform offered.

        Args:
            ranked: The chips of every landform, in the order stepped.
            root: The build's root, holding a file per CTX observation.
            samples: Every chip's sample, by its name.
            side_m: The side of every sample in metres.
        """
        self._root = root
        self._samples = samples
        self._side_m = side_m
        super().__init__(ranked, widgets.Box())
        self._group.description = "Landform:"
        self._tile.description = "Chip:"

    def _name(self, label: DoMarsLabel) -> str:
        """Return what the chip picker calls one chip."""
        return label.sample

    def _drawn(self, label: DoMarsLabel) -> widgets.Widget:
        """Draw one chip's sample, the chip framed in its middle."""
        return domars_chip_panel(
            self._root, self._samples[label.sample], label, self._side_m
        )

    def _place(self) -> str:
        """Return the chosen chip's place in its landform and its side."""
        return (
            f"{self._tile.index + 1} of {len(self._tile.options)}, "
            f"chip side {self._tile.value.side_m:.0f} m"
        )


def domars_chip_panel(
    root: Path, sample: CoarserSample, label: DoMarsLabel, side_m: float
) -> widgets.Widget:
    """Draw one chip's 48 m sample, the chip's own ground framed in its middle.

    Args:
        root: The build's root, holding a file per CTX observation.
        sample: The chip's sample.
        label: The chip's landform and ground.
        side_m: The sample's side in metres.

    Returns:
        panel: The sample rendered, or a note when it is not on disk.
    """
    figure = Figure(figsize=config.CHIP_FIGURE_SIZE, layout="constrained")
    axis = figure.subplots()
    if shown_sample(axis, root, sample, side_m) is None:
        return panels.unavailable(config.NOT_BUILT)
    half = label.side_m / 2
    axis.add_patch(
        Rectangle(
            (-half, -half),
            label.side_m,
            label.side_m,
            fill=False,
            edgecolor=config.CHIP_EDGE,
            linewidth=config.OUTLINE_WIDTH,
        )
    )
    panels.titled(
        axis,
        f"{label.landform}, {label.centre_lat:.2f}° N {label.centre_lon:.2f}° E",
    )
    return panels.rendered(figure)
