"""H8 sample: quality cuts in the query, the parallax zero-point, flags, refusals (issue #228).

No network: a mock transport answers the count and the sample queries. The three rows in ``REAL``
are real IRSA rows from a live sample of a 0.5 deg box at 83.8, -5.4 in Orion (10 Dec 2026), each
one passing the cuts of the query it came from. Every other row is made up to reach an edge case and
is marked as such.
"""

from __future__ import annotations

import csv
import io
import math
from pathlib import Path

import httpx
import pytest

from app.adapters import gaia
from app.cache.store import UpstreamUnavailable
from app.context import make_context
from app.core.hunts import codes
from app.core.hunts.runaways import config, sample
from app.core.hunts.runaways.sample import build_sample
from tests.conftest import make_settings

TAGS = {"measured", "derived", "model_dependent", "inferred_from_analog", "artistic"}
COLUMNS = gaia.SAMPLE_COLUMNS

DEFAULTS: dict[str, str] = {
    "source_id": "1",
    "ra": "83.8",
    "dec": "-5.4",
    "ref_epoch": "2016.0",
    "parallax": "2.0",
    "parallax_error": "0.1",
    "pmra": "1.0",
    "pmra_error": "0.1",
    "pmdec": "-1.0",
    "pmdec_error": "0.1",
    "ruwe": "1.0",
    "astrometric_excess_noise": "0.1",
    "astrometric_excess_noise_sig": "0.5",
    "phot_g_mean_mag": "15.0",
    "bp_rp": "1.0",
    "radial_velocity": "",
    "radial_velocity_error": "",
    "nu_eff_used_in_astrometry": "1.5",
    "pseudocolour": "",
    "ecl_lat": "-28.0",
    "astrometric_params_solved": "31",
}

# Real IRSA rows, as the live query answered them. ``astrometric_excess_noise`` was fetched by
# source_id on 12 Dec 2026 (ESA's gaiadr3.gaia_source gives the same values to IRSA's rounding).
REAL = [
    {  # 5-parameter solution, nu_eff in range: the zero-point is computed
        "source_id": "3017251054139986560",
        "ra": "83.73500611954",
        "dec": "-5.63480021406",
        "ref_epoch": "2016.000",
        "parallax": "2.5210",
        "parallax_error": "0.0415",
        "pmra": "1.360",
        "pmra_error": "0.034",
        "pmdec": "0.962",
        "pmdec_error": "0.030",
        "ruwe": "1.074",
        "astrometric_excess_noise": "0.090",
        "astrometric_excess_noise_sig": "1.1222",
        "phot_g_mean_mag": "15.723380",
        "bp_rp": "2.690523",
        "radial_velocity": "",
        "radial_velocity_error": "",
        "nu_eff_used_in_astrometry": "1.287",
        "pseudocolour": "",
        "ecl_lat": "-28.91921485698",
        "astrometric_params_solved": "31",
    },
    {  # 6-parameter solution, pseudocolour 1.18 is below the 1.24 to 1.72 range: none
        "source_id": "3017264935474273408",
        "ra": "83.76151992995",
        "dec": "-5.53412920286",
        "ref_epoch": "2016.000",
        "parallax": "2.3533",
        "parallax_error": "0.1533",
        "pmra": "1.483",
        "pmra_error": "0.135",
        "pmdec": "-1.147",
        "pmdec_error": "0.107",
        "ruwe": "0.963",
        "astrometric_excess_noise": "0.321",
        "astrometric_excess_noise_sig": "1.3890",
        "phot_g_mean_mag": "17.844366",
        "bp_rp": "2.973742",
        "radial_velocity": "",
        "radial_velocity_error": "",
        "nu_eff_used_in_astrometry": "",
        "pseudocolour": "1.1809",
        "ecl_lat": "-28.81997233052",
        "astrometric_params_solved": "95",
    },
    {  # 6-parameter solution, pseudocolour 1.32 in range: the zero-point is computed
        "source_id": "3017257754288977792",
        "ra": "83.57145411702",
        "dec": "-5.61993612216",
        "ref_epoch": "2016.000",
        "parallax": "3.2451",
        "parallax_error": "0.1577",
        "pmra": "-2.878",
        "pmra_error": "0.156",
        "pmdec": "11.598",
        "pmdec_error": "0.123",
        "ruwe": "0.986",
        "astrometric_excess_noise": "0.053",
        "astrometric_excess_noise_sig": "0.0276",
        "phot_g_mean_mag": "18.226740",
        "bp_rp": "2.261244",
        "radial_velocity": "",
        "radial_velocity_error": "",
        "nu_eff_used_in_astrometry": "",
        "pseudocolour": "1.3226",
        "ecl_lat": "-28.89619370813",
        "astrometric_params_solved": "95",
    },
]


def body(rows: list[dict[str, str]]) -> bytes:
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(COLUMNS)
    for r in rows:
        merged = {**DEFAULTS, **r}
        w.writerow([merged[c] for c in COLUMNS])
    return out.getvalue().encode()


class Archive:
    """A fake Gaia TAP: answers the count query and the sample query, and keeps what was asked."""

    def __init__(self, rows: list[dict[str, str]], count: int | None = None) -> None:
        self.rows = rows
        self.count = len(rows) if count is None else count
        self.queries: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        q = request.url.params["QUERY"]
        self.queries.append(q)
        if "COUNT(*)" in q:
            return httpx.Response(200, content=f"n\n{self.count}\n".encode())
        return httpx.Response(200, content=body(self.rows))


def make_ctx(tmp_path: Path, handler: httpx.MockTransport | None, *, offline: bool = False):  # type: ignore[no-untyped-def]
    settings = make_settings(
        tmp_path,
        offline=offline,
        http_retries=0,
        gaia_tap_mirrors="https://tap.example/sync gaia_dr3_source",
    )
    return make_context(settings, transport=handler)


def run(tmp_path: Path, archive: Archive, **kw: object) -> sample.Sample:
    ctx = make_ctx(tmp_path, httpx.MockTransport(archive))
    return build_sample(ctx, 83.8, -5.4, 0.1, 0.1, **kw)  # type: ignore[arg-type]


# --- the box ---------------------------------------------------------------------------------


def _winding(corners: tuple[tuple[float, float], ...], ra0: float, dec0: float) -> float:
    """Signed area of the corners on the sky as seen from inside the sphere: east is to the left,
    so x = -(ra - ra0) cos(dec0). Positive is counter-clockwise."""
    pts = [(-((ra - ra0 + 180.0) % 360.0 - 180.0), dec - dec0) for ra, dec in corners]
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1], strict=True))


@pytest.mark.parametrize("ra,dec", [(83.8, -5.4), (0.01, 45.0), (200.0, 80.0)])
def test_the_corners_are_counter_clockwise_seen_from_inside(ra: float, dec: float) -> None:
    corners = sample.box_corners(ra, dec, 1.0, 1.0)
    assert _winding(corners, ra, dec) > 0


@pytest.mark.parametrize(
    "ra,dec,w,h", [(83.8, -5.4, 0.1, 0.1), (0.01, 45.0, 1.0, 1.0), (200.0, 85.0, 4.0, 2.0)]
)
def test_the_circle_holds_every_corner(ra: float, dec: float, w: float, h: float) -> None:
    corners = sample.box_corners(ra, dec, w, h)
    cra, cdec, radius = sample.enclosing_circle(ra, dec, corners)
    assert (cra, cdec) == (ra, dec)
    for c_ra, c_dec in corners:
        assert sample._separation_deg(ra, dec, c_ra, c_dec) < radius
    assert radius - max(
        sample._separation_deg(ra, dec, c_ra, c_dec) for c_ra, c_dec in corners
    ) == pytest.approx(config.CIRCLE_MARGIN_DEG)


def test_box_corners_cross_ra_zero() -> None:
    corners = sample.box_corners(0.01, 45.0, 1.0, 1.0)
    assert len(corners) == 4
    ras = sorted(c[0] for c in corners)
    assert ras[0] < 0.8 and ras[-1] > 359.2  # wraps: two corners just east, two just west of 0
    assert all(44.4 < c[1] < 45.6 for c in corners)


@pytest.mark.parametrize("w,h", [(0.0, 1.0), (1.0, -1.0), (12.5, 1.0), (1.0, 13.0)])
def test_box_sides_are_checked(w: float, h: float) -> None:
    with pytest.raises(ValueError, match="box sides"):
        sample.box_corners(10.0, 10.0, w, h)


# --- the cuts are in the query (R-6) -----------------------------------------------------------


def test_the_adql_holds_every_cut_and_a_count_comes_first(tmp_path: Path) -> None:
    archive = Archive([{"source_id": "1"}, {"source_id": "2"}])
    s = run(tmp_path, archive)
    assert "COUNT(*)" in archive.queries[0] and "COUNT(*)" not in archive.queries[1]
    for q in archive.queries:
        assert "POLYGON('ICRS'," in q
        assert "CIRCLE(" not in q  # IRSA refuses two spatial conditions in one query
        for cut in config.cuts():
            assert cut.adql in q
    assert archive.queries[1].endswith("ORDER BY source_id")
    assert s.sample_adql == archive.queries[1] and s.count_adql == archive.queries[0]
    assert [c["adql"] for c in s.cuts] == [c.adql for c in config.cuts()]
    assert {c["name"]: c["value"] for c in s.cuts} == {
        "ruwe_max": 1.4,
        "parallax_over_error_min": 10.0,
    }
    for q in archive.queries:
        assert "excess_noise" not in q.split(" WHERE ")[1]


def test_excess_noise_is_carried_on_the_row_and_is_not_a_cut(tmp_path: Path) -> None:
    row = {"astrometric_excess_noise": "0.8", "astrometric_excess_noise_sig": "250.0"}
    archive = Archive([row])
    (star,) = run(tmp_path, archive).stars
    assert "astrometric_excess_noise, astrometric_excess_noise_sig" in archive.queries[1]
    assert (star.excess_noise_mas, star.excess_noise_sig) == (0.8, 250.0)
    assert star.to_dict()["excess_noise_mas"] == {"value": 0.8, "tag": "measured"}
    assert star.to_dict()["excess_noise_sig"] == {"value": 250.0, "tag": "measured"}


def test_the_circle_goes_to_the_esa_table_only() -> None:
    corners = sample.box_corners(83.8, -5.4, 0.1, 0.1)
    circle = sample.enclosing_circle(83.8, -5.4, corners)
    irsa = gaia.sample_where(corners, circle, ["ruwe < 1.4"], "gaia_dr3_source")
    esa = gaia.sample_where(corners, circle, ["ruwe < 1.4"], "gaiadr3.gaia_source")
    assert "CIRCLE(" not in irsa and "POLYGON('ICRS'," in irsa
    assert esa.startswith("1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',83.8")
    assert "AND 1=CONTAINS(POINT('ICRS',ra,dec),POLYGON('ICRS'," in esa and esa.endswith(
        "ruwe < 1.4"
    )


def test_the_two_queries_can_be_answered_by_different_mirrors(tmp_path: Path) -> None:
    rows = [{"source_id": "1"}]
    seen: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        q = request.url.params["QUERY"]
        seen.append((request.url.host, "count" if "COUNT(*)" in q else "data"))
        if request.url.host == "irsa.example" and "COUNT(*)" in q:
            return httpx.Response(503, content=b"down")  # IRSA fails the count only
        if "COUNT(*)" in q:
            return httpx.Response(200, content=b"n\n1\n")
        return httpx.Response(200, content=body(rows))

    settings = make_settings(
        tmp_path,
        offline=False,
        http_retries=0,
        gaia_tap_mirrors=(
            "https://irsa.example/sync gaia_dr3_source,https://esa.example/sync gaiadr3.gaia_source"
        ),
    )
    ctx = make_context(settings, transport=httpx.MockTransport(handler))
    s = build_sample(ctx, 83.8, -5.4, 0.1, 0.1)
    assert s.count_table == "gaiadr3.gaia_source" and s.table == "gaia_dr3_source"
    assert s.count_adql is not None and "CIRCLE(" in s.count_adql  # ESA's query
    assert s.sample_adql is not None and "CIRCLE(" not in s.sample_adql  # IRSA's query
    assert s.missing == () and s.count_matches is True


def test_the_row_count_matches_the_count_query(tmp_path: Path) -> None:
    s = run(tmp_path, Archive([{"source_id": "1"}, {"source_id": "2"}]))
    assert s.expected_count == 2 and len(s.stars) == 2 and s.count_matches is True
    assert s.missing == ()
    assert s.release == "gaia_dr3" and s.table == s.count_table == "gaia_dr3_source"
    assert s.tap_url is not None and s.tap_url.startswith("https://tap.example/")


def test_a_count_that_disagrees_with_the_rows_is_reported(tmp_path: Path) -> None:
    s = run(tmp_path, Archive([{"source_id": "1"}], count=5))
    assert s.expected_count == 5 and len(s.stars) == 1 and s.count_matches is False
    assert s.missing == ("hunt:runaways:sample_limited:count_mismatch",)
    codes.parse(s.missing[0])


def test_a_reply_that_reaches_the_bound_is_refused_not_returned(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config, "ROW_LIMIT", 2)
    rows = [{"source_id": str(i)} for i in range(3)]  # one more than the limit: cut off
    s = run(tmp_path, Archive(rows, count=2))
    assert s.stars == () and s.missing == ("hunt:runaways:sample_limited:row_limit",)
    assert s.expected_count == 2 and s.sample_adql is not None


def test_no_star_and_a_count_of_zero_is_a_whole_sample(tmp_path: Path) -> None:
    s = run(tmp_path, Archive([]))
    assert s.stars == () and s.expected_count == 0 and s.count_matches is True
    assert s.missing == ()


# --- the zero-point (step 2) -------------------------------------------------------------------


def test_zero_point_is_applied_per_row_in_order(tmp_path: Path) -> None:
    # Synthetic rows. Expected values are what gaiadr3-zeropoint 0.1.0 returns for them
    # (10 Dec 2026), so this checks our wiring: arrays, row order, NaN handling.
    rows = [
        {"source_id": "a", "phot_g_mean_mag": "11.0", "parallax": "1.0"},  # in range
        {"source_id": "b", "phot_g_mean_mag": "5.0"},  # brighter than G = 6: out of range
        {"source_id": "c", "phot_g_mean_mag": "12.0", "parallax": "1.0"},  # in range
        {"source_id": "d", "nu_eff_used_in_astrometry": ""},  # 5-parameter without nu_eff
        {"source_id": "e", "phot_g_mean_mag": "22.0"},  # fainter than G = 21
    ]
    by_id = {s.source_id: s for s in run(tmp_path, Archive(rows)).stars}
    assert by_id["a"].zero_point_mas == pytest.approx(-0.028256, abs=1e-6)
    assert by_id["c"].zero_point_mas == pytest.approx(-0.025116, abs=1e-6)
    assert by_id["a"].parallax_corrected_mas == pytest.approx(1.0 + 0.028256, abs=1e-6)
    for bad in ("b", "d", "e"):
        star = by_id[bad]
        assert star.zero_point_mas is None and star.parallax_corrected_mas is None
        assert sample.FLAG_ZERO_POINT_NOT_APPLIED in star.flags
        assert star.parallax_mas == 2.0  # the published value stays; no zero is filled in


def test_real_rows_are_corrected_where_the_library_covers_them(tmp_path: Path) -> None:
    five, six_out, six_in = run(tmp_path, Archive(REAL)).stars
    assert [s.source_id for s in (five, six_out, six_in)] == [r["source_id"] for r in REAL]
    assert [s.excess_noise_mas for s in (five, six_out, six_in)] == [0.090, 0.321, 0.053]
    for covered in (five, six_in):
        assert covered.zero_point_mas is not None and math.isfinite(covered.zero_point_mas)
        assert covered.flags == ()
        assert covered.parallax_corrected_mas == pytest.approx(
            covered.parallax_mas - covered.zero_point_mas
        )
    # pseudocolour 1.18 is below the 1.24 to 1.72 range: no correction, the published value stays
    assert six_out.zero_point_mas is None and six_out.parallax_corrected_mas is None
    assert six_out.flags == (sample.FLAG_ZERO_POINT_NOT_APPLIED,)
    assert six_out.parallax_mas == 2.3533 and six_out.parallax_error_mas == 0.1533


def test_a_six_parameter_row_in_range_is_corrected(tmp_path: Path) -> None:
    row = {
        "nu_eff_used_in_astrometry": "",
        "pseudocolour": "1.5",
        "astrometric_params_solved": "95",
    }
    (star,) = run(tmp_path, Archive([row])).stars
    assert star.zero_point_mas is not None and math.isfinite(star.zero_point_mas)
    assert star.parallax_corrected_mas == pytest.approx(2.0 - star.zero_point_mas)


# --- bright blue stars: a flag, and no invented factor ------------------------------------------


@pytest.mark.parametrize(
    "g,bp_rp,flagged",
    [
        ("11.0", "-0.2", True),  # bright and blue
        ("12.9", "0.49", True),
        ("13.0", "-0.2", False),  # not brighter than the limit
        ("12.0", "1.5", False),  # bright but red
        ("12.0", "", True),  # bright, colour unknown: may be blue
        ("15.0", "-0.2", False),  # blue but faint
    ],
)
def test_bright_blue_stars_are_flagged_and_their_error_is_the_published_one(
    tmp_path: Path, g: str, bp_rp: str, flagged: bool
) -> None:
    (star,) = run(tmp_path, Archive([{"phot_g_mean_mag": g, "bp_rp": bp_rp}])).stars
    assert (sample.FLAG_BRIGHT_BLUE in star.flags) is flagged
    # No sourced factor is chosen yet (Atish, PR #260): the error is never widened.
    assert star.parallax_error_used_mas == star.parallax_error_mas == 0.1


# --- tags ---------------------------------------------------------------------------------------


def test_every_value_carries_one_known_tag(tmp_path: Path) -> None:
    out = run(tmp_path, Archive([{"source_id": "1"}])).to_dict()
    (star,) = out["stars"]
    assert set(star) == {"source_id", *sample.FIELD_TAGS}
    for name, tag in sample.FIELD_TAGS.items():
        assert tag in TAGS and star[name]["tag"] == tag
    assert out["field_tags"] == sample.FIELD_TAGS
    assert star["parallax_mas"]["tag"] == "measured"
    assert star["parallax_corrected_mas"]["tag"] == "model_dependent"
    assert star["flags"]["tag"] == "derived"
    assert star["parallax_error_used_mas"]["tag"] == "measured"  # the published error


def test_the_undecided_factor_is_stated_in_the_selection_function(tmp_path: Path) -> None:
    out = run(tmp_path, Archive([{"source_id": "1"}])).to_dict()
    assert out["pending_decisions"] == {"bright_blue_error_factor": "not decided"}
    assert not hasattr(config, "BRIGHT_BLUE_ERROR_FACTOR")


# --- refuse rather than invent ----------------------------------------------------------


def test_an_archive_failure_is_a_missing_code_not_an_empty_sample(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, content=b"down")

    ctx = make_ctx(tmp_path, httpx.MockTransport(handler))
    s = build_sample(ctx, 83.8, -5.4, 0.1, 0.1)
    assert s.missing == (codes.archive("runaways", "gaia"),) == ("hunt:runaways:archive:gaia",)
    assert s.stars == () and s.expected_count is None and s.count_matches is None
    codes.parse(s.missing[0])  # a well-formed hunt code


def test_a_tap_error_page_is_a_missing_code(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"<VOTABLE><INFO name='QUERY_STATUS' value='ERROR'/>")

    ctx = make_ctx(tmp_path, httpx.MockTransport(handler))
    assert build_sample(ctx, 83.8, -5.4, 0.1, 0.1).missing == ("hunt:runaways:archive:gaia",)


def test_offline_and_not_cached_is_a_missing_code(tmp_path: Path) -> None:
    ctx = make_ctx(tmp_path, None, offline=True)
    s = build_sample(ctx, 83.8, -5.4, 0.1, 0.1)
    assert s.missing == ("hunt:runaways:archive:gaia",) and s.stars == ()


def test_a_patch_over_the_row_limit_is_refused_not_cut(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config, "ROW_LIMIT", 2)
    archive = Archive([{"source_id": "1"}], count=3)
    s = run(tmp_path, archive)
    assert s.missing == ("hunt:runaways:sample_limited:row_limit",)
    assert s.stars == () and s.expected_count == 3
    assert len(archive.queries) == 1  # the data query was never sent


def test_the_failed_call_is_not_cached(tmp_path: Path) -> None:
    ctx = make_ctx(
        tmp_path,
        httpx.MockTransport(lambda r: httpx.Response(503, content=b"down")),
    )
    corners = sample.box_corners(83.8, -5.4, 0.1, 0.1)
    circle = sample.enclosing_circle(83.8, -5.4, corners)
    with pytest.raises(UpstreamUnavailable):
        gaia.sample_count(ctx, corners, circle, ["ruwe < 1.4"])
    key = gaia.sample_key(corners, circle, ["ruwe < 1.4"], what="h8_count", top=None)
    assert ctx.cache.get(key) is None


# --- determinism and the cache ---------------------------------------------------------


def test_the_same_cached_reply_gives_the_same_bytes_and_no_second_request(
    tmp_path: Path,
) -> None:
    archive = Archive([{"source_id": "2"}, {"source_id": "1", "phot_g_mean_mag": "11.0"}, *REAL])
    ctx = make_ctx(tmp_path, httpx.MockTransport(archive))
    first = build_sample(ctx, 83.8, -5.4, 0.1, 0.1)
    asked = len(archive.queries)
    second = build_sample(ctx, 83.8, -5.4, 0.1, 0.1)
    assert len(archive.queries) == asked == 2
    assert first.to_json().encode() == second.to_json().encode()


def test_a_changed_cut_is_a_different_cache_key() -> None:
    corners = sample.box_corners(83.8, -5.4, 0.1, 0.1)
    circle = sample.enclosing_circle(83.8, -5.4, corners)
    a = gaia.sample_key(corners, circle, ["ruwe < 1.4"], what="h8_sample", top=10)
    b = gaia.sample_key(corners, circle, ["ruwe < 1.2"], what="h8_sample", top=10)
    c = gaia.sample_key(corners, circle, ["ruwe < 1.4"], what="h8_count", top=None)
    assert len({a.digest, b.digest, c.digest}) == 3
