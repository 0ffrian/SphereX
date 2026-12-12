"""H8 speeds: worked examples, the rotation model, the Monte Carlo errors (issue #229).

Every star here is made up; no network.
"""

from __future__ import annotations

import math
from typing import Any

import astropy.units as u
import numpy as np
import pytest
from astropy.coordinates import SkyCoord

from app.core.hunts.runaways import config
from app.core.hunts.runaways.sample import SampleStar
from app.core.hunts.runaways.speed import (
    MISSING_INPUT,
    NO_SPREAD,
    NON_POSITIVE_PARALLAX,
    StarSpeed,
    sky_basis,
    star_speed,
    velocities,
)

K = config.KM_S_PER_AU_YR


def make_star(**kw: Any) -> SampleStar:
    """A made-up star; ``parallax`` sets both the published and the corrected parallax."""
    parallax = kw.pop("parallax", 1.0)
    values: dict[str, Any] = {
        "source_id": "1",
        "ra": 300.0,
        "dec": 40.0,
        "ref_epoch": 2016.0,
        "parallax_mas": parallax,
        "parallax_error_mas": 0.02,
        "pmra_mas_yr": 0.0,
        "pmra_error_mas_yr": 0.02,
        "pmdec_mas_yr": 0.0,
        "pmdec_error_mas_yr": 0.02,
        "ruwe": 1.0,
        "excess_noise_mas": 0.1,
        "excess_noise_sig": 0.5,
        "g_mag": 10.0,
        "bp_rp": 0.0,
        "rv_km_s": None,
        "rv_error_km_s": None,
        "zero_point_mas": 0.0,
        "parallax_corrected_mas": parallax,
        "parallax_error_used_mas": 0.02,
        "flags": (),
    }
    values.update(kw)
    return SampleStar(**values)


def icrs_of(gal_l: float, gal_b: float) -> tuple[float, float]:
    c = SkyCoord(l=gal_l * u.deg, b=gal_b * u.deg, frame="galactic").icrs
    return float(c.ra.deg), float(c.dec.deg)


def star_with_peculiar(
    gal_l: float,
    gal_b: float,
    speed_2d: float,
    *,
    parallax: float = 1.0,
    rv_excess: float | None = None,
    **kw: Any,
) -> SampleStar:
    """A star built to have this 2D peculiar speed (eastward). With ``rv_excess`` it also has a
    radial velocity that far from the circular orbit's."""
    ra, dec = icrs_of(gal_l, gal_b)
    r, east, north = sky_basis(ra, dec)
    expected = velocities((r, east, north), np.array([parallax]), np.zeros(1), np.zeros(1))[1][:, 0]
    along = float(expected @ r)
    v_t = expected - along * r + speed_2d * east
    values: dict[str, Any] = {
        "ra": ra,
        "dec": dec,
        "parallax": parallax,
        "pmra_mas_yr": float(v_t @ east) * parallax / K,
        "pmdec_mas_yr": float(v_t @ north) * parallax / K,
    }
    if rv_excess is not None:
        values.update(rv_km_s=along + rv_excess, rv_error_km_s=1.0)
    values.update(kw)
    return make_star(**values)


def speeds(star: SampleStar, seed: int = 1) -> StarSpeed:
    out = star_speed(star, seed)
    assert isinstance(out, StarSpeed), out
    return out


def test_worked_example_tangential_speed() -> None:
    s = speeds(make_star(pmra_mas_yr=3.0, pmdec_mas_yr=4.0, parallax=1.0))
    assert s.tangential_km_s == pytest.approx(23.702, abs=5e-4)
    assert s.distance_kpc == 1.0 and s.distance_lo_kpc < 1.0 < s.distance_hi_kpc


def test_worked_examples_at_the_north_galactic_pole() -> None:
    ra, dec = icrs_of(0.0, 90.0)
    still = speeds(make_star(ra=ra, dec=dec))
    assert still.peculiar_2d_km_s == pytest.approx(math.hypot(10.6, 10.7), abs=1e-6)
    assert still.peculiar_2d_km_s == pytest.approx(15.06, abs=5e-3)
    assert still.peculiar_3d_km_s is None and still.peculiar_3d_error_km_s is None
    two = speeds(star_with_peculiar(0.0, 90.0, 50.0))
    assert two.peculiar_2d_km_s == pytest.approx(50.0, abs=1e-6)
    three = speeds(star_with_peculiar(0.0, 90.0, 50.0, rv_excess=120.0))
    assert three.peculiar_3d_km_s == pytest.approx(130.0, abs=1e-6)


def test_rotation_at_longitude_90() -> None:
    ra, dec = icrs_of(90.0, 0.0)
    assert speeds(make_star(ra=ra, dec=dec)).peculiar_2d_km_s == pytest.approx(19.67, abs=5e-3)


@pytest.mark.parametrize("gal_l", [0.0, 30.0, 90.0, 135.0, 180.0, 250.0, 320.0])
def test_rotation_closed_form_in_the_plane(gal_l: float) -> None:
    d, r0, theta = 2.0, 8.15, 236.0
    lon = math.radians(gal_l)
    x, y = d * math.cos(lon), d * math.sin(lon)
    radius = math.hypot(x - r0, y)
    ex = theta * y / radius - 10.6
    ey = theta * (r0 - x) / radius - (theta + 10.7)
    # across the sky: the in-plane part along increasing longitude, and the vertical -W
    want = math.hypot(-math.sin(lon) * ex + math.cos(lon) * ey, 7.6)
    ra, dec = icrs_of(gal_l, 0.0)
    got = speeds(make_star(ra=ra, dec=dec, parallax=1.0 / d)).peculiar_2d_km_s
    assert got == pytest.approx(want, abs=1e-6)


@pytest.mark.parametrize("ra,dec", [(10.0, 85.0), (200.0, -80.0), (83.8, -5.4)])
def test_the_velocity_across_the_sky_matches_astropy(ra: float, dec: float) -> None:
    plx, pmra, pmdec = 0.8, 12.0, -7.0
    want = (
        SkyCoord(
            ra=ra * u.deg,
            dec=dec * u.deg,
            distance=(1.0 / plx) * u.kpc,
            pm_ra_cosdec=pmra * u.mas / u.yr,
            pm_dec=pmdec * u.mas / u.yr,
            radial_velocity=0.0 * u.km / u.s,
            frame="icrs",
        )
        .galactic.cartesian.differentials["s"]
        .d_xyz.to_value(u.km / u.s)
    )
    got = velocities(sky_basis(ra, dec), np.array([plx]), np.array([pmra]), np.array([pmdec]))[0]
    assert got[:, 0] == pytest.approx(want, abs=1e-3)


def test_the_corrected_parallax_is_used_else_the_published_one() -> None:
    corrected = speeds(make_star(pmra_mas_yr=3.0, parallax_corrected_mas=2.0, parallax=1.0))
    assert corrected.distance_kpc == 0.5
    published = speeds(make_star(pmra_mas_yr=3.0, parallax_corrected_mas=None, parallax=1.0))
    assert published.distance_kpc == 1.0


def test_a_radial_velocity_does_not_change_the_2d_numbers() -> None:
    without = speeds(make_star(pmra_mas_yr=5.0))
    with_rv = speeds(make_star(pmra_mas_yr=5.0, rv_km_s=40.0, rv_error_km_s=5.0))
    assert with_rv.peculiar_3d_km_s is not None
    for name in (
        "distance_lo_kpc",
        "distance_hi_kpc",
        "tangential_km_s",
        "tangential_error_km_s",
        "peculiar_2d_km_s",
        "peculiar_2d_error_km_s",
    ):
        assert getattr(with_rv, name) == getattr(without, name)


@pytest.mark.parametrize("rv,err", [(40.0, None), (None, 5.0), (math.nan, 5.0)])
def test_3d_needs_both_the_radial_velocity_and_its_error(
    rv: float | None, err: float | None
) -> None:
    assert speeds(make_star(rv_km_s=rv, rv_error_km_s=err)).peculiar_3d_km_s is None


def test_the_same_seed_repeats_and_a_new_seed_keeps_the_point_speeds() -> None:
    star = make_star(pmra_mas_yr=5.0, rv_km_s=40.0, rv_error_km_s=5.0)
    a, b, c = speeds(star, 7), speeds(star, 7), speeds(star, 8)
    assert a == b
    assert (c.tangential_km_s, c.peculiar_2d_km_s, c.peculiar_3d_km_s) == (
        a.tangential_km_s,
        a.peculiar_2d_km_s,
        a.peculiar_3d_km_s,
    )
    assert c.peculiar_2d_error_km_s != a.peculiar_2d_error_km_s
    other = speeds(make_star(source_id="2", pmra_mas_yr=5.0), 7)
    assert other.tangential_error_km_s != a.tangential_error_km_s  # its own stream


# The errors against first-order propagation, one input error at a time.
NO_ERRORS: dict[str, float] = {
    "parallax_error_used_mas": 0.0,
    "pmra_error_mas_yr": 0.0,
    "pmdec_error_mas_yr": 0.0,
}


@pytest.mark.parametrize("axis", ["pmra", "pmdec"])
def test_the_error_from_each_proper_motion_axis(axis: str) -> None:
    errors = {"pmra": 0.2, "pmdec": 0.05}
    kw: dict[str, Any] = {**NO_ERRORS, f"{axis}_mas_yr": 10.0}
    kw.update({f"{a}_error_mas_yr": e for a, e in errors.items()})
    s = speeds(make_star(parallax=2.0, **kw))
    assert s.tangential_error_km_s == pytest.approx(K * errors[axis] / 2.0, rel=0.1)


def test_the_peculiar_error_from_a_proper_motion_error() -> None:
    # the peculiar velocity points east, so only the pmra error counts at first order
    star = star_with_peculiar(
        0.0, 90.0, 50.0, **{**NO_ERRORS, "pmra_error_mas_yr": 0.2, "pmdec_error_mas_yr": 0.05}
    )
    assert speeds(star).peculiar_2d_error_km_s == pytest.approx(K * 0.2, rel=0.1)


def test_the_error_and_the_distance_range_from_the_parallax_error() -> None:
    kw = {**NO_ERRORS, "parallax_error_used_mas": 0.05}
    s = speeds(make_star(pmra_mas_yr=10.0, **kw))
    assert s.tangential_error_km_s == pytest.approx(K * 10.0 * 0.05, rel=0.1)
    # 16th and 84th percentiles of a normal are 0.9945 sigma from the middle
    assert s.distance_lo_kpc == pytest.approx(1.0 / (1.0 + 0.9945 * 0.05), abs=0.006)
    assert s.distance_hi_kpc == pytest.approx(1.0 / (1.0 - 0.9945 * 0.05), abs=0.006)


def test_the_error_from_the_radial_velocity_error() -> None:
    # a tiny proper-motion error only so that the 2D speed has a spread
    kw = {**NO_ERRORS, "pmra_error_mas_yr": 1e-6, "rv_error_km_s": 2.0}
    s = speeds(star_with_peculiar(0.0, 90.0, 10.0, rv_excess=100.0, **kw))
    want = 2.0 * 100.0 / math.hypot(10.0, 100.0)
    assert s.peculiar_3d_error_km_s == pytest.approx(want, rel=0.1)


def test_a_negative_seed_is_rejected() -> None:
    with pytest.raises(ValueError, match="seed"):
        star_speed(make_star(), -1)


@pytest.mark.parametrize(
    "kw",
    [
        {"parallax_corrected_mas": None, "parallax_mas": None},
        {"parallax_error_used_mas": None},
        {"pmra_mas_yr": None},
        {"pmra_error_mas_yr": None},
        {"pmdec_mas_yr": None},
        {"pmdec_error_mas_yr": math.inf},
        {"pmra_mas_yr": math.nan},
    ],
)
def test_a_missing_or_non_finite_input_gives_no_speed(kw: dict[str, Any]) -> None:
    assert star_speed(make_star(**kw), 1) == MISSING_INPUT


@pytest.mark.parametrize(
    "kw",
    [
        {"parallax": 0.0},
        {"parallax": -0.5},
        {"parallax_error_used_mas": 1.0},  # some draws go below zero
    ],
)
def test_a_non_positive_parallax_gives_no_speed(kw: dict[str, Any]) -> None:
    assert star_speed(make_star(**kw), 1) == NON_POSITIVE_PARALLAX


def test_zero_errors_give_no_speed() -> None:
    star = make_star(
        pmra_mas_yr=5.0,
        parallax_error_used_mas=0.0,
        pmra_error_mas_yr=0.0,
        pmdec_error_mas_yr=0.0,
    )
    assert star_speed(star, 1) == NO_SPREAD
