"""The square of ground a 48 m sample covers, and points placed in metres on it."""

from __future__ import annotations

import math

import numpy as np
import shapely
from mars_multisensor_dataset.common.maths import geodesy
from mars_multisensor_dataset.common.maths.physics import EQUATORIAL_RADIUS_M


def square_half_spans_deg(centre_lat: float, side_m: float) -> tuple[float, float]:
    """Return the half spans in degrees of a square of ground centred at a latitude.

    Args:
        centre_lat: The latitude of the square's centre, in degrees.
        side_m: The square's side in metres.

    Returns:
        half_lon: Half its span in longitude, at its centre's latitude.
        half_lat: Half its span in latitude.
    """
    half_lat = math.degrees(side_m / 2 / EQUATORIAL_RADIUS_M)
    return half_lat / math.cos(math.radians(centre_lat)), half_lat


def sample_square(
    centre_lon: float, centre_lat: float, side_m: float
) -> shapely.Polygon:
    """Return the ground of one sample as a box in degrees.

    Args:
        centre_lon: The longitude of its centre, -180 to 180.
        centre_lat: The latitude of its centre, in degrees.
        side_m: Its side in metres.

    Returns:
        square: Its box, longitudes -180 to 180.
    """
    half_lon, half_lat = square_half_spans_deg(centre_lat, side_m)
    return shapely.box(
        centre_lon - half_lon,
        centre_lat - half_lat,
        centre_lon + half_lon,
        centre_lat + half_lat,
    )


def metres_from_centre(
    centre_lon: float, centre_lat: float, lon: np.ndarray, lat: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Return how far east and north of a centre points stand, along the geodesic.

    Args:
        centre_lon: The longitude of the centre, in degrees.
        centre_lat: The latitude of the centre, in degrees.
        lon: The longitudes of the points, in degrees.
        lat: The latitudes of the points, in degrees.

    Returns:
        east_m: The metres eastward of each point.
        north_m: The metres northward of each point.
    """
    lon, lat = np.broadcast_arrays(np.asarray(lon, float), np.asarray(lat, float))
    azimuth, _, span = geodesy.SPHEROID.inv(
        np.full(lon.shape, centre_lon), np.full(lon.shape, centre_lat), lon, lat
    )
    bearing = np.radians(azimuth)
    return span * np.sin(bearing), span * np.cos(bearing)
