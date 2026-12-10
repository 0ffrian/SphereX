"""H8 steps 1 and 2 (A22.9.8; issue #228): the quality-cut Gaia DR3 sample for a patch, each star
with its parallax zero-point correction and its flags.

Step 1 is done by the archive: the cuts are in the ADQL (R-6), after a count query. Step 2 is done
here: the Lindegren et al. 2021 zero-point (``gaiadr3-zeropoint``) per star, and a flag and a
widened error for bright blue stars, where the correction leaves residuals. Distances and speeds
are not here (#229, HN-6).

Refuse rather than invent (A22.4.1): a failed archive call or a patch above the row limit gives a
``Sample`` with no stars and a ``missing`` code, never an empty sample that reads as "no stars".
A star the zero-point cannot be computed for keeps its published parallax, has no corrected
parallax and carries ``zero_point_not_applied``; the zero is never filled in.
"""

from __future__ import annotations

import json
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
    "g_mag": "measured",
    "bp_rp": "measured",
    "rv_km_s": "measured",
    "rv_error_km_s": "measured",
    "zero_point_mas": "model_dependent",
    "parallax_corrected_mas": "model_dependent",
    "parallax_error_used_mas": "derived",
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
    g_mag: float | None
    bp_rp: float | None
    rv_km_s: float | None
    rv_error_km_s: float | None
    zero_point_mas: float | None  # Lindegren et al. 2021; ``None`` when it cannot be computed
    parallax_corrected_mas: float | None  # parallax - zero point
    parallax_error_used_mas: float | None  # widened for bright blue stars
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
    cuts: tuple[dict[str, Any], ...]  # name, value, adql: the selection function (A22.5)
    stars: tuple[SampleStar, ...]
    expected_count: int | None  # the count query's answer; ``None`` when it failed
    count_matches: bool | None  # stars == expected_count; ``None`` when there are no stars
    table: str | None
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
            "cuts": list(self.cuts),
            "expected_count": self.expected_count,
            "count_matches": self.count_matches,
            "table": self.table,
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
    """The area box's corners, south-west first. The box is a rectangle on the gnomonic plane about
    ``(ra, dec)`` with ``width_deg`` along RA (Q-400 (1)); its edges are great circles."""
    if not (0.0 < width_deg <= MAX_BOX_DEG and 0.0 < height_deg <= MAX_BOX_DEG):
        raise ValueError(f"the box sides must be in (0, {MAX_BOX_DEG}] degrees")
    box = AreaBox(ra, dec, width_deg / 2.0, height_deg / 2.0)
    hw, hh = box.half_w, box.half_h
    return tuple(box.deproject(x, y) for x, y in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)))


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
    error = star.parallax_error_mas
    if is_bright_blue(star.g_mag, star.bp_rp):
        flags.append(FLAG_BRIGHT_BLUE)
        if error is not None:
            error = error * config.BRIGHT_BLUE_ERROR_FACTOR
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
        g_mag=star.g_mag,
        bp_rp=star.bp_rp,
        rv_km_s=star.rv_km_s,
        rv_error_km_s=star.rv_error_km_s,
        zero_point_mas=zero_point,
        parallax_corrected_mas=corrected,
        parallax_error_used_mas=error,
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
    cut_list = config.cuts()
    clauses = [c.adql for c in cut_list]
    base: dict[str, Any] = {
        "hunt_version": config.VERSION,
        "release": gaia.RELEASE,
        "region": {"ra": ra, "dec": dec, "width_deg": width_deg, "height_deg": height_deg},
        "corners": corners,
        "cuts": tuple({"name": c.name, "value": c.value, "adql": c.adql} for c in cut_list),
        "zero_point_library": f"{ZERO_POINT_PACKAGE} {package_version(ZERO_POINT_PACKAGE)}",
    }
    empty: dict[str, Any] = {
        "stars": (),
        "expected_count": None,
        "count_matches": None,
        "table": None,
        "tap_url": None,
        "count_adql": None,
        "sample_adql": None,
        "fetched_at": None,
    }
    try:
        expected, counted = gaia.sample_count(ctx, corners, clauses, refresh=refresh)
        if expected > config.ROW_LIMIT:
            code = codes.sample_limited(config.HUNT_ID, config.ROW_LIMIT_CRITERION)
            return Sample(
                **base,
                **{**empty, "expected_count": expected, "count_adql": counted.entry.meta["adql"]},
                missing=(code,),
            )
        # One more than the limit: a reply that long would mean the count was wrong.
        raw, served = gaia.sample_stars(
            ctx, corners, clauses, max_rows=config.ROW_LIMIT + 1, refresh=refresh
        )
    except (CacheMissOffline, UpstreamUnavailable):
        return Sample(**base, **empty, missing=(codes.archive(config.HUNT_ID, "gaia"),))
    zps = zero_points(raw)
    stars = tuple(_correct(s, zp) for s, zp in zip(raw, zps, strict=True))
    meta = served.entry.meta
    return Sample(
        **base,
        stars=stars,
        expected_count=expected,
        count_matches=len(stars) == expected,
        table=str(meta.get("table") or gaia.DEFAULT_TABLE),
        tap_url=served.entry.url,
        count_adql=str(counted.entry.meta["adql"]),
        sample_adql=str(meta["adql"]),
        fetched_at=served.entry.fetched_at.isoformat(),
        missing=(),
    )
