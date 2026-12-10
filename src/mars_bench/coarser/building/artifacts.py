"""One HDF5 file per CTX observation, a group per sample cut from it, read back."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import fields
from pathlib import Path

import h5py
from mars_multisensor_dataset.building.metadata.acquisition_info import (
    AcquisitionInfo,
)
from mars_multisensor_dataset.common.disk.files import atomic_path

from mars_bench.coarser.configs import observation_samples_path
from mars_bench.coarser.models import CoarserSample, SampleObservation


def write_observation_samples(
    path: Path,
    samples: Sequence[CoarserSample],
    observations: Sequence[SampleObservation],
) -> None:
    """Write every sample cut from one CTX observation, a group each.

    Args:
        path: Where the observation's file is written.
        samples: The samples, whose names and centres are kept.
        observations: Each sample as the observation saw it, in the same order.
    """
    with atomic_path(path) as held, h5py.File(held, "w") as handle:
        for sample, observation in zip(samples, observations, strict=True):
            group = handle.create_group(sample.sample)
            group.create_dataset("values", data=observation.values, compression="gzip")
            group.create_dataset(
                "measured", data=observation.measured, compression="gzip"
            )
            group.attrs.update(
                centre_lon=sample.centre_lon,
                centre_lat=sample.centre_lat,
                pixel_m=observation.pixel_m,
                **observation.acquisition,
            )


def read_sample_observations(
    root: Path, sample: CoarserSample
) -> dict[str, SampleObservation]:
    """Read back every CTX observation of one sample.

    Args:
        root: The build's root, holding a file per observation.
        sample: The sample read.

    Returns:
        observations: Each observation's view of the sample, by its PDS id, those
            not on disk or that measured none of the sample left out.
    """
    observations = {}
    for pdsid in sample.pdsids:
        path = observation_samples_path(root, pdsid)
        if not path.exists():
            continue
        with h5py.File(path) as handle:
            if sample.sample in handle:
                group = handle[sample.sample]
                observations[pdsid] = SampleObservation(
                    group["values"][()],
                    group["measured"][()],
                    group.attrs["pixel_m"],
                    {
                        one.name: float(group.attrs[one.name])
                        for one in fields(AcquisitionInfo)
                        if one.name in group.attrs
                    },
                )
    return observations


def gap_filled_sample_observation(
    observations: Mapping[str, SampleObservation],
) -> SampleObservation:
    """Return one sample's observations as one, each filling what those before left.

    Args:
        observations: The sample's observations, widest first, as read back.

    Returns:
        observation: The first observation, its unmeasured pixels taken from the next,
            its angles its own.
    """
    first, *rest = observations.values()
    values, measured = first.values.copy(), first.measured.copy()
    for one in rest:
        filled = one.measured & ~measured
        values[filled] = one.values[filled]
        measured |= one.measured
    return SampleObservation(values, measured, first.pixel_m, first.acquisition)
