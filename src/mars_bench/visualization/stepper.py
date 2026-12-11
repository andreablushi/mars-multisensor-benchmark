"""Every 48 m sample of one source, stepped through with its label drawn over it."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import ipywidgets as widgets
import numpy as np
from mars_multisensor_dataset.common.maths.geodesy import longitude_stretch
from mars_multisensor_dataset.common.models.tile import POLAR_LATITUDE
from mars_multisensor_dataset.visualization import panels
from mars_multisensor_dataset.visualization.labelled import TileStepper
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from mars_bench.artifacts import decoded_pixels
from mars_bench.coarser.artifacts import read_sample_observation
from mars_bench.coarser.conequest.models import ConeImage
from mars_bench.coarser.configs import ctx_observation_path
from mars_bench.coarser.domars.models import DoMarsSample
from mars_bench.visualization import config

LabelledSample = ConeImage | DoMarsSample


class SampleStepper(TileStepper):
    """The samples of one source, stepped through a group at a time.

    Attributes:
        box: The stepper's pickers, note and sample, as one widget.
    """

    def __init__(
        self, ranked: dict[str, list[LabelledSample]], source_root: Path
    ) -> None:
        """Build the pickers, the first group offered.

        Args:
            ranked: The samples of every group, in the order stepped.
            source_root: The source's directory.
        """
        self._source_root = source_root
        super().__init__(ranked, widgets.Box())
        self._group.description = "Group:"
        self._tile.description = "Sample:"

    def _name(self, label: LabelledSample) -> str:
        """Return what the picker calls one sample."""
        return label.sample

    def _drawn(self, label: LabelledSample) -> widgets.Widget:
        """Draw one sample under its label."""
        return sample_panel(self._source_root, label)

    def _place(self) -> str:
        """Return the chosen sample's place in its group."""
        return f"{self._tile.index + 1} of {len(self._tile.options)}"


def sample_stepper_widget(
    source_root: Path, samples: Sequence[LabelledSample]
) -> widgets.Widget:
    """Step through every sample of one source, a group at a time.

    Args:
        source_root: The source's directory.
        samples: Its samples, grouped by landform, or by holding a cone.

    Returns:
        stepper: The pickers, note and sample, or a note when none is listed.
    """
    if not samples:
        return panels.unavailable(config.NOTHING_LISTED)
    ranked: dict[str, list[LabelledSample]] = {}
    for one in samples:
        if isinstance(one, DoMarsSample):
            group = one.landform
        else:
            held = decoded_pixels(one.mask).any()
            group = config.WITH_CONES if held else config.WITHOUT_CONES
        ranked.setdefault(group, []).append(one)
    return SampleStepper(ranked, source_root).box


def sample_panel(source_root: Path, sample: LabelledSample) -> widgets.Widget:
    """Draw one sample in grey, its cones outlined or its chip framed.

    Args:
        source_root: The source's directory.
        sample: The sample.

    Returns:
        panel: The sample rendered, or a note when it is not on disk.
    """
    paths = [ctx_observation_path(source_root, one) for one in sample.pdsids]
    if not all(path.exists() for path in paths):
        return panels.unavailable(config.NOT_BUILT)
    observation = read_sample_observation(source_root, sample)
    shown = np.where(
        observation.measured, observation.values.astype(np.float32), np.nan
    )
    low, high = np.nanpercentile(shown, config.STRETCH)
    half = len(shown) * observation.pixel_m / 2
    polar = abs(sample.centre_lat) >= POLAR_LATITUDE
    across = half if polar else half * longitude_stretch(sample.centre_lat)
    extent = (-across, across, -half, half)
    figure = Figure(figsize=config.FIGURE_SIZE, layout="constrained")
    axis = figure.subplots()
    axis.imshow(shown, cmap="gray", vmin=low, vmax=high, extent=extent)
    if isinstance(sample, DoMarsSample):
        side = sample.side_m
        corner = (-side / 2, -side / 2)
        axis.add_patch(
            Rectangle(
                corner,
                side,
                side,
                fill=False,
                edgecolor=config.LABEL_EDGE,
                linewidth=config.OUTLINE_WIDTH,
            )
        )
    else:
        axis.contour(
            decoded_pixels(sample.mask),
            levels=[0.5],
            colors=config.LABEL_EDGE,
            linewidths=config.OUTLINE_WIDTH,
            extent=extent,
            origin="upper",
        )
    axis.set_xlabel("East of centre (m)")
    axis.set_ylabel("North of centre (m)")
    panels.titled(
        axis,
        f"{sample.sample}, {sample.centre_lat:.2f}° N {sample.centre_lon:.2f}° E",
    )
    return panels.rendered(figure)
