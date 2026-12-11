"""The 48 m samples of one source: their table, and their images, a file per scan."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import h5py
from mars_multisensor_dataset.common.disk import parquet
from mars_multisensor_dataset.common.disk.files import atomic_path

from mars_bench.coarser.configs import SAMPLES_NAME, ctx_observation_path
from mars_bench.coarser.models import CoarserSample, SampleObservation


def write_samples(source_root: Path, samples: Sequence[CoarserSample]) -> None:
    """Write every sample of one source with its label.

    Args:
        source_root: The source's directory.
        samples: Its samples, all of one model.
    """
    schema = parquet.schema_of(type(samples[0]))
    parquet.write_rows(samples, schema, source_root / SAMPLES_NAME)


def read_samples[Sample: CoarserSample](
    source_root: Path, model: type[Sample]
) -> list[Sample]:
    """Read back every sample of one source, in the order they were written.

    Args:
        source_root: The source's directory.
        model: What each is read as, the source's own or `CoarserSample` alone.

    Returns:
        samples: Its samples.
    """
    return parquet.read_rows(
        model, parquet.schema_of(model), source_root / SAMPLES_NAME
    )


def write_sample_observations(
    path: Path,
    samples: Sequence[CoarserSample],
    observations: Sequence[SampleObservation],
) -> None:
    """Write every sample cut from one CTX observation, a group each.

    Args:
        path: Where the observation's file is written.
        samples: The samples, each naming its group.
        observations: Each sample as the observation saw it, in the same order.
    """
    with atomic_path(path) as held, h5py.File(held, "w") as handle:
        for sample, observation in zip(samples, observations, strict=True):
            group = handle.create_group(sample.sample)
            for name in ("values", "measured"):
                group.create_dataset(
                    name, data=getattr(observation, name), compression="gzip"
                )
            group.attrs.update(pixel_m=observation.pixel_m, **observation.acquisition)


def read_sample_observation(
    source_root: Path, sample: CoarserSample
) -> SampleObservation:
    """Read back one sample, each pixel from its first observation measuring it.

    Args:
        source_root: The source's directory.
        sample: The sample read.

    Returns:
        observation: The sample, taken under its first observation's angles.
    """
    cuts = []
    for pdsid in sample.pdsids:
        with h5py.File(ctx_observation_path(source_root, pdsid)) as handle:
            group = handle[sample.sample]
            acquisition = {name: float(value) for name, value in group.attrs.items()}
            pixel_m = acquisition.pop("pixel_m")
            cuts.append(
                SampleObservation(
                    group["values"][()], group["measured"][()], pixel_m, acquisition
                )
            )
    mosaic, *others = cuts
    for one in others:
        gap = one.measured & ~mosaic.measured
        mosaic.values[gap] = one.values[gap]
        mosaic.measured[gap] = True
    return mosaic
