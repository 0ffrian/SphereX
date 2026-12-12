"""H8 step 3 (A22.9.8; issue #229): each star's speed across the sky and its peculiar speed after
removing Galactic rotation and the Sun's motion, with errors by Monte Carlo.

Axes are Galactic Cartesian, heliocentric: x to the Galactic centre, y along the rotation at the
Sun, z to the north Galactic pole. The expected heliocentric velocity of a star on a circular orbit
is ``THETA0 * phi_hat - (U, THETA0 + V, W)``; the peculiar velocity is what is left of the star's
velocity. In 2D (no radial velocity) the line-of-sight part is removed from that difference.

Each value is the speed at the measured inputs; its error is the standard deviation over
``MC_DRAWS`` normal draws of parallax, proper motion and radial velocity. Each star has its own
random stream (seed and source id), so a star's numbers do not depend on the other stars.

The distance is 1/parallax for now; A22.9.8 step 2 asks for Bayesian distances.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import cache
from typing import Any

import numpy as np
from numpy.typing import NDArray

from app.core.hunts.runaways import config
from app.core.hunts.runaways.sample import SampleStar

F64 = NDArray[np.float64]

# Why a star has no speed (refuse rather than invent, A22.4.1).
MISSING_INPUT = "missing_input"  # parallax, a proper motion or one of their errors
NON_POSITIVE_PARALLAX = "non_positive_parallax"  # as measured, or in any draw
NO_SPREAD = "no_spread"  # the draws give no finite, non-zero error


@dataclass(frozen=True)
class StarSpeed:
    distance_kpc: float
    distance_lo_kpc: float  # 16th percentile of 1/drawn parallax
    distance_hi_kpc: float  # 84th percentile
    tangential_km_s: float
    tangential_error_km_s: float
    peculiar_2d_km_s: float
    peculiar_2d_error_km_s: float
    peculiar_3d_km_s: float | None  # ``None`` without both a radial velocity and its error
    peculiar_3d_error_km_s: float | None


@cache
def _icrs_to_galactic() -> F64:
    """The rotation matrix, from astropy's frames: its columns are the ICRS axes in Galactic."""
    import astropy.units as u
    from astropy.coordinates import ICRS, CartesianRepresentation, Galactic

    x, y, z = np.eye(3)
    axes = ICRS(CartesianRepresentation(x * u.one, y * u.one, z * u.one))
    return np.asarray(axes.transform_to(Galactic()).cartesian.xyz.value, dtype=np.float64)


def sky_basis(ra: float, dec: float) -> tuple[F64, F64, F64]:
    """Unit vectors in Galactic axes: to the star, to the east and to the north at the star."""
    a, d = math.radians(ra), math.radians(dec)
    sa, ca, sd, cd = math.sin(a), math.cos(a), math.sin(d), math.cos(d)
    m = _icrs_to_galactic()
    return (
        m @ np.array([cd * ca, cd * sa, sd]),
        m @ np.array([-sa, ca, 0.0]),
        m @ np.array([-sd * ca, -sd * sa, cd]),
    )


def velocities(
    basis: tuple[F64, F64, F64], parallax: F64, pmra: F64, pmdec: F64
) -> tuple[F64, F64]:
    """For arrays of (parallax mas, pmra, pmdec mas/yr): the velocity across the sky and the
    expected heliocentric velocity of a circular orbit there, both shape (3, n) in km/s."""
    r, east, north = basis
    scale = config.KM_S_PER_AU_YR / parallax
    v_t = scale * (pmra * east[:, None] + pmdec * north[:, None])
    dist = 1.0 / parallax  # kpc
    x, y = dist * r[0], dist * r[1]
    radius = np.hypot(x - config.R0_KPC, y)
    expected = np.empty((3, parallax.size), dtype=np.float64)
    expected[0] = config.THETA0_KM_S * (y / radius) - config.SUN_U_KM_S
    expected[1] = config.THETA0_KM_S * ((config.R0_KPC - x) / radius) - (
        config.THETA0_KM_S + config.SUN_V_KM_S
    )
    expected[2] = -config.SUN_W_KM_S
    return v_t, expected


def _norm(v: F64) -> F64:
    return np.asarray(np.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]), dtype=np.float64)


def _finite(*values: Any) -> bool:
    return all(v is not None and math.isfinite(v) for v in values)


def _spread(draws: F64) -> float | None:
    """The standard deviation, or ``None`` when the draws are all equal or not finite."""
    if not np.isfinite(draws).all() or float(np.ptp(draws)) == 0.0:
        return None
    return float(np.std(draws))


def star_speed(star: SampleStar, seed: int) -> StarSpeed | str:
    """The star's speeds, or the reason it has none. ``parallax`` is the zero-point corrected one,
    else the published one (the star then carries ``zero_point_not_applied``)."""
    if seed < 0:
        raise ValueError("the seed must not be negative")
    plx = (
        star.parallax_corrected_mas
        if star.parallax_corrected_mas is not None
        else star.parallax_mas
    )
    plx_err = star.parallax_error_used_mas
    pmra, pmra_err = star.pmra_mas_yr, star.pmra_error_mas_yr
    pmdec, pmdec_err = star.pmdec_mas_yr, star.pmdec_error_mas_yr
    if not _finite(star.ra, star.dec, plx, plx_err, pmra, pmra_err, pmdec, pmdec_err):
        return MISSING_INPUT
    assert plx is not None and plx_err is not None
    assert pmra is not None and pmra_err is not None
    assert pmdec is not None and pmdec_err is not None
    if plx <= 0.0:
        return NON_POSITIVE_PARALLAX
    rv, rv_err = star.rv_km_s, star.rv_error_km_s
    has_rv = _finite(rv, rv_err)

    rng = np.random.Generator(
        np.random.PCG64(np.random.SeedSequence([seed, config.STREAM_TAG, int(star.source_id)]))
    )
    # Four streams of normals always, so a radial velocity does not move the other draws.
    z = rng.standard_normal((4, config.MC_DRAWS))
    # Index 0 is the measured star, the rest are the draws.
    z = np.concatenate([np.zeros((4, 1)), z], axis=1)
    plx_d = plx + plx_err * z[0]
    if not (plx_d > 0.0).all():
        return NON_POSITIVE_PARALLAX
    basis = sky_basis(star.ra, star.dec)
    r = basis[0]
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        v_t, expected = velocities(basis, plx_d, pmra + pmra_err * z[1], pmdec + pmdec_err * z[2])
        along = r[0] * expected[0] + r[1] * expected[1] + r[2] * expected[2]
        tangential = _norm(v_t)
        peculiar_2d = _norm(v_t - (expected - r[:, None] * along))
        peculiar_3d = None
        if has_rv:
            assert rv is not None and rv_err is not None
            peculiar_3d = _norm(v_t + r[:, None] * (rv + rv_err * z[3]) - expected)

    tangential_err = _spread(tangential[1:])
    err_2d = _spread(peculiar_2d[1:])
    if tangential_err is None or err_2d is None:
        return NO_SPREAD
    value_3d = err_3d = None
    if peculiar_3d is not None:
        err_3d = _spread(peculiar_3d[1:])
        if err_3d is None:
            return NO_SPREAD
        value_3d = float(peculiar_3d[0])
    lo, hi = np.percentile(1.0 / plx_d[1:], [16.0, 84.0])
    return StarSpeed(
        distance_kpc=1.0 / plx,
        distance_lo_kpc=float(lo),
        distance_hi_kpc=float(hi),
        tangential_km_s=float(tangential[0]),
        tangential_error_km_s=tangential_err,
        peculiar_2d_km_s=float(peculiar_2d[0]),
        peculiar_2d_error_km_s=err_2d,
        peculiar_3d_km_s=value_3d,
        peculiar_3d_error_km_s=err_3d,
    )
