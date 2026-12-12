"""H8 steps 1 and 2 (A22.9.8; issue #228): the quality-cut Gaia DR3 sample for a patch, each star
with its parallax zero-point correction and its flags.

Step 1 is done by the archive: the cuts are in the ADQL (R-6), after a count query. Step 2 is done
here: the Lindegren et al. 2021 zero-point (``gaiadr3-zeropoint``) per star, and a flag (no
widened error yet, ``config.pending()``) for bright blue stars, where it leaves residuals.
Distances and speeds are not here (#229, HN-6).

Refuse rather than invent (A22.4.1): a failed archive call or a patch above the row limit gives a
``Sample`` with no stars and a ``missing`` code, never an empty sample that reads as "no stars".
A star the zero-point cannot be computed for keeps its published parallax, has no corrected
parallax and carries ``zero_point_not_applied``; the zero is never filled in.
"""

from __future__ import annotations

import json
import math
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cache
from importlib.metadata import version as package_version
from typing import Any

import numpy as np

from app.adapters import gaia
from app.cache.store import CacheMissOffline, UpstreamUnavailable
from app.context import Context
from app.core.area.geometry import AreaBox
from app.core.hunts import codes
from app.core.hunts.runaways import config

# A22.8.1: a survey's own astrometry and photometry are ``measured``; a value that rests on the
# zero-point model is ``model_dependent``; a rule applied to measured values is ``derived``.
FIELD_TAGS: dict[str, str] = {
    "ra": "measured",
    "dec": "measured",
    "ref_epoch": "measured",
    "parallax_mas": "measured",
    "parallax_error_mas": "measured",
    "pmra_mas_yr": "measured",
    "pmra_error_mas_yr": "measured",
    "pmdec_mas_yr": "measured",
    "pmdec_error_mas_yr": "measured",
    "ruwe": "measured",
    "excess_noise_mas": "measured",
    "excess_noise_sig": "measured",
    "g_mag": "measured",
    "bp_rp": "measured",
    "rv_km_s": "measured",
    "rv_error_km_s": "measured",
    "zero_point_mas": "model_dependent",
    "parallax_corrected_mas": "model_dependent",
    # The published error, until a sourced factor widens it for bright blue stars
    # (config.pending()); it is ``model_dependent`` when one does (Q-521).
    "parallax_error_used_mas": "measured",
    "flags": "derived",
}

FLAG_BRIGHT_BLUE = "bright_blue"
FLAG_ZERO_POINT_NOT_APPLIED = "zero_point_not_applied"
FLAG_NO_PARALLAX = "no_parallax"

ZERO_POINT_PACKAGE = "gaiadr3-zeropoint"
MAX_BOX_DEG = 12.0  # RunRegion's limit (shared/schemas/run.schema.json)


@dataclass(frozen=True)
class SampleStar:
    source_id: str
    ra: float
    dec: float
    ref_epoch: float
    parallax_mas: float | None  # as published
    parallax_error_mas: float | None  # as published
    pmra_mas_yr: float | None
    pmra_error_mas_yr: float | None
    pmdec_mas_yr: float | None
    pmdec_error_mas_yr: float | None
    ruwe: float | None
    excess_noise_mas: float | None  # Gaia's astrometric_excess_noise; not a cut (Q-537 (2))
    excess_noise_sig: float | None
    g_mag: float | None
    bp_rp: float | None
    rv_km_s: float | None
    rv_error_km_s: float | None
    zero_point_mas: float | None  # Lindegren et al. 2021; ``None`` when it cannot be computed
    parallax_corrected_mas: float | None  # parallax - zero point
    parallax_error_used_mas: float | None  # the published error (not widened, see config)
    flags: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        """Every value with its tag (A22.8.1), in a stable key order."""
        out: dict[str, Any] = {"source_id": self.source_id}
        for name, tag in FIELD_TAGS.items():
            value = getattr(self, name)
            out[name] = {"value": list(value) if name == "flags" else value, "tag": tag}
        return out


@dataclass(frozen=True)
class Sample:
    hunt_version: str
    release: str
    region: dict[str, float]  # ra, dec, width_deg, height_deg
    corners: tuple[tuple[float, float], ...]
    circle: tuple[float, float, float]  # ra, dec, radius_deg: holds the corners
    cuts: tuple[dict[str, Any], ...]  # name, value, adql: the selection function (A22.5)
    pending_decisions: dict[str, str]  # choices not made yet, stated as such
    stars: tuple[SampleStar, ...]
    expected_count: int | None  # the count query's answer; ``None`` when it failed
    # stars == expected_count. ``None`` when the count query failed or the patch was refused;
    # a patch with no star and a count of 0 gives ``True``.
    count_matches: bool | None
    table: str | None  # the mirror table that answered the data query
    count_table: str | None  # the one that answered the count query; it can differ
    tap_url: str | None
    count_adql: str | None
    sample_adql: str | None
    fetched_at: str | None
    zero_point_library: str
    missing: tuple[str, ...]  # hunt codes (A22.7.4); empty when the sample is whole

    def to_dict(self) -> dict[str, Any]:
        return {
            "hunt_version": self.hunt_version,
            "release": self.release,
            "region": self.region,
            "corners": [list(c) for c in self.corners],
            "circle": list(self.circle),
            "cuts": list(self.cuts),
            "pending_decisions": self.pending_decisions,
            "expected_count": self.expected_count,
            "count_matches": self.count_matches,
            "table": self.table,
            "count_table": self.count_table,
            "tap_url": self.tap_url,
            "count_adql": self.count_adql,
            "sample_adql": self.sample_adql,
            "fetched_at": self.fetched_at,
            "zero_point_library": self.zero_point_library,
            "missing": list(self.missing),
            "field_tags": FIELD_TAGS,
            "stars": [s.to_dict() for s in self.stars],
        }

    def to_json(self) -> str:
        """Same inputs, same bytes (A22.4.1)."""
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"), allow_nan=False)


def box_corners(
    ra: float, dec: float, width_deg: float, height_deg: float
) -> tuple[tuple[float, float], ...]:
    """The area box's corners: south-west, north-west, north-east, south-east. That is counter-
    clockwise "when viewed from the origin toward the sky" (east is to the left there), the winding
    DALI 1.1 section 3.3 asks of a polygon. The box is a rectangle on the gnomonic plane about
    ``(ra, dec)`` with ``width_deg`` along RA (Q-400 (1)); its edges are great circles."""
    if not (0.0 < width_deg <= MAX_BOX_DEG and 0.0 < height_deg <= MAX_BOX_DEG):
        raise ValueError(f"the box sides must be in (0, {MAX_BOX_DEG}] degrees")
    box = AreaBox(ra, dec, width_deg / 2.0, height_deg / 2.0)
    hw, hh = box.half_w, box.half_h
    return tuple(box.deproject(x, y) for x, y in ((-hw, -hh), (-hw, hh), (hw, hh), (hw, -hh)))


def _separation_deg(ra1: float, dec1: float, ra2: float, dec2: float) -> float:
    """Great-circle distance in degrees (Vincenty form, exact for small and large angles)."""
    r1, d1, r2, d2 = (math.radians(v) for v in (ra1, dec1, ra2, dec2))
    dr = r2 - r1
    num = math.hypot(
        math.cos(d2) * math.sin(dr),
        math.cos(d1) * math.sin(d2) - math.sin(d1) * math.cos(d2) * math.cos(dr),
    )
    return math.degrees(
        math.atan2(num, math.sin(d1) * math.sin(d2) + math.cos(d1) * math.cos(d2) * math.cos(dr))
    )


def enclosing_circle(
    ra: float, dec: float, corners: Sequence[tuple[float, float]]
) -> tuple[float, float, float]:
    """A circle about the box centre that holds the box: the largest centre-to-corner distance
    plus ``CIRCLE_MARGIN_DEG``. On the gnomonic plane the corners are the farthest points."""
    radius = max(_separation_deg(ra, dec, c_ra, c_dec) for c_ra, c_dec in corners)
    return (ra, dec, radius + config.CIRCLE_MARGIN_DEG)


@cache
def _zero_point_tables() -> Any:
    from zero_point import zpt

    zpt.load_tables()
    return zpt


def zero_points(stars: Sequence[gaia.GaiaSampleStar]) -> list[float | None]:
    """The Lindegren et al. 2021 zero-point in mas for each star, or ``None`` where it cannot be
    computed: a missing input, a solution type it does not cover, or a magnitude or colour outside
    its valid range. The library is called with ``_warnings=False``, which answers NaN outside the
    range; the default would clip to the edge of the range and only warn."""
    out: list[float | None] = [None] * len(stars)
    usable = [
        i
        for i, s in enumerate(stars)
        if s.g_mag is not None
        and s.ecl_lat is not None
        and (
            (s.params_solved == 31 and s.nu_eff is not None)
            or (s.params_solved == 95 and s.pseudocolour is not None)
        )
    ]
    if not usable:
        return out
    picked = [stars[i] for i in usable]
    # Arrays only: the library fails on Python scalars with numpy 2 (checked 10 Dec 2026).
    result = _zero_point_tables().get_zpt(
        np.array([s.g_mag for s in picked], dtype=np.float64),
        np.array([np.nan if s.nu_eff is None else s.nu_eff for s in picked], dtype=np.float64),
        np.array(
            [np.nan if s.pseudocolour is None else s.pseudocolour for s in picked],
            dtype=np.float64,
        ),
        np.array([s.ecl_lat for s in picked], dtype=np.float64),
        np.array([s.params_solved for s in picked], dtype=np.int64),
        _warnings=False,
    )
    for i, value in zip(usable, np.atleast_1d(result), strict=True):
        v = float(value)
        out[i] = v if np.isfinite(v) else None
    return out


def is_bright_blue(g_mag: float | None, bp_rp: float | None) -> bool:
    """G below ``BRIGHT_G_MAX`` and blue, or of unknown colour (then it may be blue)."""
    if g_mag is None or g_mag >= config.BRIGHT_G_MAX:
        return False
    return bp_rp is None or bp_rp < config.BLUE_BP_RP_MAX


def _correct(star: gaia.GaiaSampleStar, zero_point: float | None) -> SampleStar:
    flags: list[str] = []
    parallax = star.parallax_mas
    corrected: float | None = None
    if parallax is None:
        flags.append(FLAG_NO_PARALLAX)
    elif zero_point is None:
        flags.append(FLAG_ZERO_POINT_NOT_APPLIED)
    else:
        corrected = parallax - zero_point
    if is_bright_blue(star.g_mag, star.bp_rp):
        flags.append(FLAG_BRIGHT_BLUE)  # flag only: no sourced factor yet (config.pending())
    return SampleStar(
        source_id=star.source_id,
        ra=star.ra,
        dec=star.dec,
        ref_epoch=star.ref_epoch,
        parallax_mas=parallax,
        parallax_error_mas=star.parallax_error_mas,
        pmra_mas_yr=star.pmra_mas_yr,
        pmra_error_mas_yr=star.pmra_error_mas_yr,
        pmdec_mas_yr=star.pmdec_mas_yr,
        pmdec_error_mas_yr=star.pmdec_error_mas_yr,
        ruwe=star.ruwe,
        excess_noise_mas=star.excess_noise_mas,
        excess_noise_sig=star.excess_noise_sig,
        g_mag=star.g_mag,
        bp_rp=star.bp_rp,
        rv_km_s=star.rv_km_s,
        rv_error_km_s=star.rv_error_km_s,
        zero_point_mas=zero_point,
        parallax_corrected_mas=corrected,
        parallax_error_used_mas=star.parallax_error_mas,
        flags=tuple(flags),
    )


def build_sample(
    ctx: Context,
    ra: float,
    dec: float,
    width_deg: float,
    height_deg: float,
    *,
    refresh: bool = False,
) -> Sample:
    """The H8 sample for one box: count, then query with the cuts, then the zero-point. Never
    raises for an archive failure (A22.4.1): it returns the ``missing`` code."""
    corners = box_corners(ra, dec, width_deg, height_deg)
    circle = enclosing_circle(ra, dec, corners)
    cut_list = config.cuts()
    clauses = [c.adql for c in cut_list]
    base: dict[str, Any] = {
        "hunt_version": config.VERSION,
        "release": gaia.RELEASE,
        "region": {"ra": ra, "dec": dec, "width_deg": width_deg, "height_deg": height_deg},
        "corners": corners,
        "circle": circle,
        "cuts": tuple({"name": c.name, "value": c.value, "adql": c.adql} for c in cut_list),
        "pending_decisions": config.pending(),
        "zero_point_library": f"{ZERO_POINT_PACKAGE} {package_version(ZERO_POINT_PACKAGE)}",
    }
    known: dict[str, Any] = {
        "stars": (),
        "expected_count": None,
        "count_matches": None,
        "table": None,
        "count_table": None,
        "tap_url": None,
        "count_adql": None,
        "sample_adql": None,
        "fetched_at": None,
    }
    limit_code = codes.sample_limited(config.HUNT_ID, config.ROW_LIMIT_CRITERION)
    try:
        expected, counted = gaia.sample_count(ctx, corners, circle, clauses, refresh=refresh)
        known.update(
            expected_count=expected,
            count_table=str(counted.entry.meta.get("table") or gaia.DEFAULT_TABLE),
            count_adql=str(counted.entry.meta["adql"]),
        )
        if expected > config.ROW_LIMIT:
            return Sample(**base, **known, missing=(limit_code,))
        # One more than the limit: a reply that long would mean the count was wrong.
        raw, served = gaia.sample_stars(
            ctx, corners, circle, clauses, max_rows=config.ROW_LIMIT + 1, refresh=refresh
        )
    except (CacheMissOffline, UpstreamUnavailable):
        return Sample(
            **base,
            **{**known, "expected_count": None, "count_table": None, "count_adql": None},
            missing=(codes.archive(config.HUNT_ID, "gaia"),),
        )
    meta = served.entry.meta
    known.update(
        table=str(meta.get("table") or gaia.DEFAULT_TABLE),
        tap_url=served.entry.url,
        sample_adql=str(meta["adql"]),
        fetched_at=served.entry.fetched_at.isoformat(),
    )
    if len(raw) > config.ROW_LIMIT:
        # The reply reached the bound the count said it could not: never return a cut-off list.
        return Sample(**base, **known, missing=(limit_code,))
    zps = zero_points(raw)
    stars = tuple(_correct(s, zp) for s, zp in zip(raw, zps, strict=True))
    matches = len(stars) == expected
    mismatch = codes.sample_limited(config.HUNT_ID, config.COUNT_MISMATCH_CRITERION)
    return Sample(
        **base,
        **{**known, "stars": stars, "count_matches": matches},
        missing=() if matches else (mismatch,),
    )
