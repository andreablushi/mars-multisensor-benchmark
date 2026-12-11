"""Where the DoMars16k samples are written, how its chips are named and placed."""

from __future__ import annotations

import re

from mars_bench.coarser.configs import COARSER_ROOT
from mars_bench.coarser.models import CoarserSource

DOMARS_ROOT = COARSER_ROOT / CoarserSource.domars16k

ANNOTATION_NAME = "annotation.csv"
CHIP_NAME = re.compile(r"^(?P<pdsid>.+)_CX(?P<x>\d+)_CY(?P<y>\d+)\.\w+$")
CHIP_PIXELS = 200
VOLUME = re.compile(r"/(mrox_\d+)/")
HEADER_BYTES = 1 << 20
HEADER_STEP = 1 << 16
POLAR_KEY = "ProjNatOriginLatGeoKey"
EQUIRECTANGULAR = (
    "+proj=eqc +lat_ts={ProjStdParallel1GeoKey} +lon_0={ProjCenterLongGeoKey}"
    " +R={GeogSemiMajorAxisGeoKey}"
)
POLAR_STEREOGRAPHIC = (
    "+proj=stere +lat_0={ProjNatOriginLatGeoKey}"
    " +lon_0={ProjStraightVertPoleLongGeoKey} +k_0=1 +R={GeogSemiMajorAxisGeoKey}"
)
