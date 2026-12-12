"""Gaia DR3 cone search for catalogue overlays (issue #12, A3.2).

Checked 6 Nov 2026: IRSA TAP ``gaia_dr3_source`` answered a 0.05 deg cone in about 20 s; the
ESA archive ``gaiadr3.gaia_source`` took about 60 s (one attempt timed out at 90 s). IRSA is
tried first, ESA second; both serve the same columns. Positions are ICRS at ``ref_epoch``
(J2016.0 in DR3), ``pmra`` is mu_alpha*cos(dec) in mas/yr.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.adapters import tap
from app.cache.keys import CacheKey, norm_dec, norm_float, norm_ra
from app.cache.store import LiveResponse, Served
from app.context import Context

SOURCE = "gaia"
RELEASE = "gaia_dr3"
DEFAULT_TABLE = "gaia_dr3_source"  # IRSA's name; ESA serves the same data as gaiadr3.gaia_source
# Gaia DR3 reference epoch for every source (Gaia DR3 documentation, ``ref_epoch``).
DR3_EPOCH_JYEAR = 2016.0
# ASSUMPTION (Q-52): a display cut, not a physical value. Fainter sources are invisible at
# SPHEREx depth and would only crowd the overlay.
MAG_LIMIT_G = 20.0
# ASSUMPTION: row cap for one cone; brightest first, so a capped answer keeps the bright ones and
# is reported as ``overlay:gaia:truncated``.
MAX_ROWS = 5000
COLUMNS = (
    "source_id",
    "ra",
    "dec",
    "ref_epoch",
    "pmra",
    "pmdec",
    "parallax",
    "phot_g_mean_mag",
)


@dataclass(frozen=True)
class GaiaSource:
    source_id: str
    ra: float  # deg, ICRS at ref_epoch
    dec: float
    ref_epoch: float  # Julian year
    pmra_mas_yr: float | None  # mu_alpha*cos(dec)
    pmdec_mas_yr: float | None
    parallax_mas: float | None
    g_mag: float | None


@dataclass(frozen=True)
class GaiaCone:
    sources: list[GaiaSource]
    truncated: bool
    table: str
    served: Served


def gaia_key(
    ra: float,
    dec: float,
    radius_deg: float,
    mag_limit: float = MAG_LIMIT_G,
    max_rows: int = MAX_ROWS,
) -> CacheKey:
    """The defaults give the key every recorded cone was stored under (issue #95 keeps them)."""
    return CacheKey.make(
        SOURCE,
        RELEASE,
        ra=norm_ra(ra),
        dec=norm_dec(dec),
        radius=norm_float(radius_deg, 5),
        g_lt=norm_float(mag_limit, 2),
        top=str(max_rows),
    )


def parse(body: bytes) -> list[GaiaSource]:
    out: list[GaiaSource] = []
    for r in tap.read_csv(body, COLUMNS):
        epoch = tap.opt_float(r["ref_epoch"])
        out.append(
            GaiaSource(
                source_id=r["source_id"],
                ra=float(r["ra"]),
                dec=float(r["dec"]),
                ref_epoch=DR3_EPOCH_JYEAR if epoch is None else epoch,
                pmra_mas_yr=tap.opt_float(r["pmra"]),
                pmdec_mas_yr=tap.opt_float(r["pmdec"]),
                parallax_mas=tap.opt_float(r["parallax"]),
                g_mag=tap.opt_float(r["phot_g_mean_mag"]),
            )
        )
    return out


def cone(
    ctx: Context,
    ra: float,
    dec: float,
    radius_deg: float,
    *,
    refresh: bool = False,
    max_rows: int = MAX_ROWS,
) -> GaiaCone:
    """One cone, through the cache. Raises ``CacheMissOffline`` / ``UpstreamUnavailable``.
    ``max_rows`` is the row cap (part of the key); an answer that reaches it is truncated."""
    key = gaia_key(ra, dec, radius_deg, max_rows=max_rows)
    q = dict(key.query)

    def adql(table: str) -> str:
        return tap.cone_adql(
            table,
            COLUMNS,
            q["ra"],
            q["dec"],
            q["radius"],
            where=f"phot_g_mean_mag < {q['g_lt']}",
            order_by="phot_g_mean_mag, source_id",
            top=max_rows,
        )

    def live() -> LiveResponse:
        return tap.query_csv(
            ctx,
            ctx.settings.gaia_mirrors,
            adql,
            COLUMNS,
            read_timeout_s=ctx.settings.catalog_read_timeout_s,
            parse=parse,
        )

    served = ctx.cache.fetch(key, live, refresh=refresh)
    sources = parse(served.entry.body)
    table = str(served.entry.meta.get("table") or DEFAULT_TABLE)
    return GaiaCone(sources, len(sources) >= max_rows, table, served)


# --- astrophysical parameters of one star (issue #68 Part 8c, Q-152) ---------------------------
# IRSA serves the table as ``gaia_dr3_astrophys_param`` (not ``astrophysical_parameters``); the ESA
# archive as ``gaiadr3.astrophysical_parameters``. Both join ``gaia_source`` on ``source_id``
# (checked 2026-11-09). Each mirror's source table maps to its own astrophysical table.
ASTRO_TABLE = {
    "gaia_dr3_source": "gaia_dr3_astrophys_param",
    "gaiadr3.gaia_source": "gaiadr3.astrophysical_parameters",
}
# ASSUMPTION: match radius. Gaia DR3 positions are at J2016.0, so the SIMBAD position is first
# moved there with the SIMBAD proper motion; the nearest source within this radius is taken.
STAR_MATCH_RADIUS_ARCSEC = 3.0
STAR_MAX_ROWS = 10
ASTRO_COLUMNS = (
    "source_id",
    "ra",
    "dec",
    "phot_g_mean_mag",
    "teff_gspphot",
    "teff_gspphot_lower",
    "teff_gspphot_upper",
    "radius_flame",
    "radius_flame_lower",
    "radius_flame_upper",
    # FLAME luminosity (L_sun) and mass (M_sun), with their 16th and 84th percentiles in
    # ``_lower`` / ``_upper`` (Gaia DR3 astrophysical_parameters datamodel). Issue #93 B.
    "lum_flame",
    "lum_flame_lower",
    "lum_flame_upper",
    "mass_flame",
    "mass_flame_lower",
    "mass_flame_upper",
    # Multiple Star Classifier (MSC): the Teff of the primary when the source is modelled as an
    # unresolved binary. ``_lower`` / ``_upper`` are the 16th and 84th percentiles (Gaia DR3
    # astrophysical_parameters datamodel). Issue #71 stream B, Q-220.
    "teff_msc1",
    "teff_msc1_lower",
    "teff_msc1_upper",
)
# Issue #93 A4: the IRSA CSV writes lum_flame with 3 decimals, so Barnard's Star (0.0034 L_sun) came
# back as 0.003 with its 16th and 84th percentiles rounded to the same number, and any star below
# 0.0005 L_sun as 0 (refused). The query selects these columns times LUM_FLAME_SCALE (micro solar
# luminosities, 3 decimals = 1e-9 L_sun) and parse_astro divides it back out.
LUM_FLAME_SCALE = 1_000_000
LUM_FLAME_COLUMNS = frozenset({"lum_flame", "lum_flame_lower", "lum_flame_upper"})


@dataclass(frozen=True)
class GaiaAstro:
    source_id: str
    ra: float
    dec: float
    g_mag: float | None
    teff_gspphot_k: float | None
    teff_gspphot_lower_k: float | None
    teff_gspphot_upper_k: float | None
    radius_flame_rsun: float | None
    radius_flame_lower_rsun: float | None
    radius_flame_upper_rsun: float | None
    teff_msc1_k: float | None = None
    teff_msc1_lower_k: float | None = None
    teff_msc1_upper_k: float | None = None
    lum_flame_lsun: float | None = None
    lum_flame_lower_lsun: float | None = None
    lum_flame_upper_lsun: float | None = None
    mass_flame_msun: float | None = None
    mass_flame_lower_msun: float | None = None
    mass_flame_upper_msun: float | None = None


def astro_key(ra: float, dec: float) -> CacheKey:
    return CacheKey.make(
        SOURCE,
        RELEASE,
        what="astrophysical_parameters",
        # The column set changed (Q-220: teff_msc1; issue #93 B: lum_flame, mass_flame), so an
        # older cached body is never read for it. Changing this re-keys every star: re-warm the
        # A15 cache (A10).
        # "msc1-flame3": lum_flame and its percentiles are selected scaled by 1e6 (#93 A4).
        cols="msc1-flame3",
        ra=norm_ra(ra),
        dec=norm_dec(dec),
        radius=norm_float(STAR_MATCH_RADIUS_ARCSEC / 3600.0, 5),
    )


def _lum(r: dict[str, str], column: str) -> float | None:
    """A ``lum_flame`` column back in L_sun. A scaled value of 0 is below the CSV precision floor
    (1e-9 L_sun): unknown, not zero."""
    v = tap.opt_float(r[column])
    if v is None or v == 0:
        return None
    # Shift the decimal point in the text, so 3398.05347 comes back as 0.00339805347 and not as
    # 0.0033980534699999997 (the binary rounding of a division).
    return float(f"{v!r}e-6") if LUM_FLAME_SCALE == 1_000_000 else v / LUM_FLAME_SCALE


def parse_astro(body: bytes) -> list[GaiaAstro]:
    out: list[GaiaAstro] = []
    for r in tap.read_csv(body, ASTRO_COLUMNS):
        out.append(
            GaiaAstro(
                source_id=r["source_id"],
                ra=float(r["ra"]),
                dec=float(r["dec"]),
                g_mag=tap.opt_float(r["phot_g_mean_mag"]),
                teff_gspphot_k=tap.opt_float(r["teff_gspphot"]),
                teff_gspphot_lower_k=tap.opt_float(r["teff_gspphot_lower"]),
                teff_gspphot_upper_k=tap.opt_float(r["teff_gspphot_upper"]),
                radius_flame_rsun=tap.opt_float(r["radius_flame"]),
                radius_flame_lower_rsun=tap.opt_float(r["radius_flame_lower"]),
                radius_flame_upper_rsun=tap.opt_float(r["radius_flame_upper"]),
                teff_msc1_k=tap.opt_float(r["teff_msc1"]),
                teff_msc1_lower_k=tap.opt_float(r["teff_msc1_lower"]),
                teff_msc1_upper_k=tap.opt_float(r["teff_msc1_upper"]),
                lum_flame_lsun=_lum(r, "lum_flame"),
                lum_flame_lower_lsun=_lum(r, "lum_flame_lower"),
                lum_flame_upper_lsun=_lum(r, "lum_flame_upper"),
                mass_flame_msun=tap.opt_float(r["mass_flame"]),
                mass_flame_lower_msun=tap.opt_float(r["mass_flame_lower"]),
                mass_flame_upper_msun=tap.opt_float(r["mass_flame_upper"]),
            )
        )
    return out


def astro_adql(source_table: str, ra: str, dec: str, radius_deg: str) -> str:
    astro = ASTRO_TABLE[source_table]
    cols = ", ".join(
        f"s.{c}"
        if c in ("source_id", "ra", "dec", "phot_g_mean_mag")
        else f"a.{c}*{LUM_FLAME_SCALE} AS {c}"
        if c in LUM_FLAME_COLUMNS
        else f"a.{c}"
        for c in ASTRO_COLUMNS
    )
    return (
        f"SELECT TOP {STAR_MAX_ROWS} {cols} FROM {source_table} AS s "
        f"LEFT OUTER JOIN {astro} AS a ON s.source_id = a.source_id "
        f"WHERE 1=CONTAINS(POINT('ICRS',s.ra,s.dec),CIRCLE('ICRS',{ra},{dec},{radius_deg})) "
        "ORDER BY s.phot_g_mean_mag, s.source_id"
    )


def astro_near(
    ctx: Context, ra: float, dec: float, *, refresh: bool = False
) -> tuple[list[GaiaAstro], Served]:
    """Gaia DR3 sources (with their GSP-Phot, FLAME radius, luminosity and mass, and MSC values)
    within ``STAR_MATCH_RADIUS_ARCSEC`` of an ICRS position at epoch J2016.0, through the cache.
    Raises ``CacheMissOffline`` / ``UpstreamUnavailable``."""
    key = astro_key(ra, dec)
    q = dict(key.query)
    mirrors = [(url, table) for url, table in ctx.settings.gaia_mirrors if table in ASTRO_TABLE]

    def live() -> LiveResponse:
        return tap.query_csv(
            ctx,
            mirrors,
            lambda table: astro_adql(table, q["ra"], q["dec"], q["radius"]),
            ASTRO_COLUMNS,
            read_timeout_s=ctx.settings.catalog_read_timeout_s,
            parse=parse_astro,
        )

    served = ctx.cache.fetch(key, live, refresh=refresh)
    return parse_astro(served.entry.body), served


# --- the H8 sample: quality cuts in the query, a count first (issue #228, A22.5 step 2, R-6) ---
# The area box has great-circle edges (Q-400 (1)), so its four corners as an ADQL POLYGON select
# exactly the box and need no special case at RA = 0. Checked 10 Dec 2026: IRSA answered a 0.1 deg
# box and a 1 deg box across RA = 0 within seconds, but it refuses a query with two spatial
# conditions ("Invalid or unsupported ADQL"). The ESA archive timed out on a bare POLYGON (about
# 100 s, in either winding order) but answered a CIRCLE in 3 s, and a CIRCLE that holds the box in
# front of the POLYGON in 4 s with the same count as IRSA. So the circle goes to ESA's table only.
SAMPLE_COLUMNS = (
    "source_id",
    "ra",
    "dec",
    "ref_epoch",
    "parallax",
    "parallax_error",
    "pmra",
    "pmra_error",
    "pmdec",
    "pmdec_error",
    "ruwe",
    "astrometric_excess_noise",
    "astrometric_excess_noise_sig",
    "phot_g_mean_mag",
    "bp_rp",
    "radial_velocity",
    "radial_velocity_error",
    # The inputs of the Lindegren et al. 2021 zero-point: 5-parameter solutions carry
    # ``nu_eff_used_in_astrometry``, 6-parameter ones ``pseudocolour``.
    "nu_eff_used_in_astrometry",
    "pseudocolour",
    "ecl_lat",
    "astrometric_params_solved",
)
# Bump when SAMPLE_COLUMNS or the query shape changes, so an older cached body is never read.
SAMPLE_COLS_TAG = "h8-3"
COUNT_COLUMNS = ("n",)
# A circle as (ra, dec, radius_deg), holding the polygon.
Circle = tuple[float, float, float]
# The tables whose archive needs the circle (see above); the others get the polygon alone.
CIRCLE_TABLES = frozenset({"gaiadr3.gaia_source"})


@dataclass(frozen=True)
class GaiaSampleStar:
    source_id: str
    ra: float  # deg, ICRS at ref_epoch
    dec: float
    ref_epoch: float
    parallax_mas: float | None  # as published, before the zero-point
    parallax_error_mas: float | None
    pmra_mas_yr: float | None
    pmra_error_mas_yr: float | None
    pmdec_mas_yr: float | None
    pmdec_error_mas_yr: float | None
    ruwe: float | None
    excess_noise_mas: float | None
    excess_noise_sig: float | None
    g_mag: float | None
    bp_rp: float | None
    rv_km_s: float | None
    rv_error_km_s: float | None
    nu_eff: float | None  # um^-1, 5-parameter solutions
    pseudocolour: float | None  # um^-1, 6-parameter solutions
    ecl_lat: float | None  # deg
    params_solved: int | None  # 31 (5 parameters) or 95 (6 parameters)


def parse_sample(body: bytes) -> list[GaiaSampleStar]:
    out: list[GaiaSampleStar] = []
    for r in tap.read_csv(body, SAMPLE_COLUMNS):
        epoch = tap.opt_float(r["ref_epoch"])
        solved = tap.opt_float(r["astrometric_params_solved"])
        out.append(
            GaiaSampleStar(
                source_id=r["source_id"],
                ra=float(r["ra"]),
                dec=float(r["dec"]),
                ref_epoch=DR3_EPOCH_JYEAR if epoch is None else epoch,
                parallax_mas=tap.opt_float(r["parallax"]),
                parallax_error_mas=tap.opt_float(r["parallax_error"]),
                pmra_mas_yr=tap.opt_float(r["pmra"]),
                pmra_error_mas_yr=tap.opt_float(r["pmra_error"]),
                pmdec_mas_yr=tap.opt_float(r["pmdec"]),
                pmdec_error_mas_yr=tap.opt_float(r["pmdec_error"]),
                ruwe=tap.opt_float(r["ruwe"]),
                excess_noise_mas=tap.opt_float(r["astrometric_excess_noise"]),
                excess_noise_sig=tap.opt_float(r["astrometric_excess_noise_sig"]),
                g_mag=tap.opt_float(r["phot_g_mean_mag"]),
                bp_rp=tap.opt_float(r["bp_rp"]),
                rv_km_s=tap.opt_float(r["radial_velocity"]),
                rv_error_km_s=tap.opt_float(r["radial_velocity_error"]),
                nu_eff=tap.opt_float(r["nu_eff_used_in_astrometry"]),
                pseudocolour=tap.opt_float(r["pseudocolour"]),
                ecl_lat=tap.opt_float(r["ecl_lat"]),
                params_solved=None if solved is None else int(solved),
            )
        )
    return out


def parse_count(body: bytes) -> int:
    rows = tap.read_csv(body, COUNT_COLUMNS)
    if len(rows) != 1:
        raise ValueError(f"a count query answers one row, got {len(rows)}")
    return int(rows[0]["n"])


def polygon_text(corners: Sequence[tuple[float, float]]) -> str:
    """``(ra, dec)`` corners as the ADQL POLYGON argument list, at the cache's precision."""
    return ",".join(f"{norm_ra(ra)},{norm_dec(dec)}" for ra, dec in corners)


def circle_text(circle: Circle) -> str:
    ra, dec, radius = circle
    return f"{norm_ra(ra)},{norm_dec(dec)},{norm_float(radius, 5)}"


def sample_where(
    corners: Sequence[tuple[float, float]], circle: Circle, clauses: Sequence[str], table: str
) -> str:
    inside = f"1=CONTAINS(POINT('ICRS',ra,dec),POLYGON('ICRS',{polygon_text(corners)}))"
    if table in CIRCLE_TABLES:
        inside = (
            f"1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{circle_text(circle)})) AND {inside}"
        )
    return " AND ".join([inside, *clauses])


def sample_key(
    corners: Sequence[tuple[float, float]],
    circle: Circle,
    clauses: Sequence[str],
    *,
    what: str,
    top: int | None,
) -> CacheKey:
    return CacheKey.make(
        SOURCE,
        RELEASE,
        what=what,
        cols=SAMPLE_COLS_TAG,
        poly=polygon_text(corners),
        circle=circle_text(circle),
        where=" AND ".join(clauses),
        top="-" if top is None else str(top),
    )


def sample_count(
    ctx: Context,
    corners: Sequence[tuple[float, float]],
    circle: Circle,
    clauses: Sequence[str],
    *,
    refresh: bool = False,
) -> tuple[int, Served]:
    """How many sources the cuts select inside the polygon, from a count query through the cache
    (R-6). Raises ``CacheMissOffline`` / ``UpstreamUnavailable``."""
    key = sample_key(corners, circle, clauses, what="h8_count", top=None)

    def adql(table: str) -> str:
        where = sample_where(corners, circle, clauses, table)
        return f"SELECT COUNT(*) AS n FROM {table} WHERE {where}"

    def live() -> LiveResponse:
        return tap.query_csv(
            ctx,
            ctx.settings.gaia_mirrors,
            adql,
            COUNT_COLUMNS,
            read_timeout_s=ctx.settings.catalog_read_timeout_s,
            parse=parse_count,
        )

    served = ctx.cache.fetch(key, live, refresh=refresh)
    return parse_count(served.entry.body), served


def sample_stars(
    ctx: Context,
    corners: Sequence[tuple[float, float]],
    circle: Circle,
    clauses: Sequence[str],
    *,
    max_rows: int,
    refresh: bool = False,
) -> tuple[list[GaiaSampleStar], Served]:
    """The sources the cuts select inside the polygon, ordered by ``source_id``. ``max_rows`` is
    a safety bound only: the caller counts first and refuses a larger patch (R-6), so a reply
    that reaches it is one more than the count allowed. Raises ``CacheMissOffline`` /
    ``UpstreamUnavailable``."""
    key = sample_key(corners, circle, clauses, what="h8_sample", top=max_rows)

    def adql(table: str) -> str:
        return (
            f"SELECT TOP {max_rows} {', '.join(SAMPLE_COLUMNS)} FROM {table} "
            f"WHERE {sample_where(corners, circle, clauses, table)} ORDER BY source_id"
        )

    def live() -> LiveResponse:
        return tap.query_csv(
            ctx,
            ctx.settings.gaia_mirrors,
            adql,
            SAMPLE_COLUMNS,
            read_timeout_s=ctx.settings.catalog_read_timeout_s,
            parse=parse_sample,
        )

    served = ctx.cache.fetch(key, live, refresh=refresh)
    return parse_sample(served.entry.body), served
