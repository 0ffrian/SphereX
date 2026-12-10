"""H8 sample: quality cuts in the query, the parallax zero-point, flags, refusals (issue #228).

No network: a mock transport answers the count and the sample queries. Three rows are real IRSA
answers (recorded 10 Dec 2026, a 0.1 deg box at 83.8, -5.4 in Orion); their motions and RV
columns, and every other row, are made up to reach the edge cases and are marked as such.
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

# Real IRSA rows (6-parameter solutions; their pseudocolour is outside the zero-point's range).
REAL = [
    {
        "source_id": "3017363616641707136",
        "ra": "83.78551981360",
        "dec": "-5.41154692379",
        "parallax": "2.3953",
        "parallax_error": "0.1032",
        "ruwe": "0.535",
        "astrometric_excess_noise_sig": "5.3087",
        "phot_g_mean_mag": "16.636408",
        "bp_rp": "0.682782",
        "nu_eff_used_in_astrometry": "",
        "pseudocolour": "1.1547",
        "ecl_lat": "-28.69871430062",
        "astrometric_params_solved": "95",
    },
    {
        "source_id": "3017363616646996480",
        "ra": "83.78190700225",
        "dec": "-5.40023063889",
        "parallax": "3.0267",
        "parallax_error": "0.2564",
        "ruwe": "0.998",
        "astrometric_excess_noise_sig": "16.4549",
        "phot_g_mean_mag": "16.888769",
        "bp_rp": "0.825741",
        "nu_eff_used_in_astrometry": "",
        "pseudocolour": "1.2037",
        "ecl_lat": "-28.68723506047",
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
        for cut in config.cuts():
            assert cut.adql in q
    assert archive.queries[1].endswith("ORDER BY source_id")
    assert s.sample_adql == archive.queries[1] and s.count_adql == archive.queries[0]
    assert [c["adql"] for c in s.cuts] == [c.adql for c in config.cuts()]
    assert {c["name"]: c["value"] for c in s.cuts} == {
        "ruwe_max": 1.4,
        "parallax_over_error_min": 10.0,
        "astrometric_excess_noise_sig_max": 2.0,
    }


def test_the_row_count_matches_the_count_query(tmp_path: Path) -> None:
    s = run(tmp_path, Archive([{"source_id": "1"}, {"source_id": "2"}]))
    assert s.expected_count == 2 and len(s.stars) == 2 and s.count_matches is True
    assert s.missing == ()
    assert s.release == "gaia_dr3" and s.table == "gaia_dr3_source"
    assert s.tap_url is not None and s.tap_url.startswith("https://tap.example/")


def test_a_count_that_disagrees_with_the_rows_is_reported(tmp_path: Path) -> None:
    s = run(tmp_path, Archive([{"source_id": "1"}], count=5))
    assert s.expected_count == 5 and len(s.stars) == 1 and s.count_matches is False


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


def test_real_six_parameter_rows_outside_the_colour_range_get_no_correction(
    tmp_path: Path,
) -> None:
    stars = run(tmp_path, Archive(REAL)).stars
    assert [s.source_id for s in stars] == [r["source_id"] for r in REAL]
    for s in stars:  # pseudocolour 1.15 and 1.20, below the 1.24 to 1.72 range
        assert s.zero_point_mas is None and s.parallax_corrected_mas is None
        assert sample.FLAG_ZERO_POINT_NOT_APPLIED in s.flags
    assert stars[0].parallax_mas == 2.3953 and stars[0].parallax_error_mas == 0.1032


def test_a_six_parameter_row_in_range_is_corrected(tmp_path: Path) -> None:
    row = {
        "nu_eff_used_in_astrometry": "",
        "pseudocolour": "1.5",
        "astrometric_params_solved": "95",
    }
    (star,) = run(tmp_path, Archive([row])).stars
    assert star.zero_point_mas is not None and math.isfinite(star.zero_point_mas)
    assert star.parallax_corrected_mas == pytest.approx(2.0 - star.zero_point_mas)


# --- bright blue stars: flag and widened error -------------------------------------------------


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
def test_bright_blue_stars_are_flagged_and_their_error_widened(
    tmp_path: Path, g: str, bp_rp: str, flagged: bool
) -> None:
    (star,) = run(tmp_path, Archive([{"phot_g_mean_mag": g, "bp_rp": bp_rp}])).stars
    assert (sample.FLAG_BRIGHT_BLUE in star.flags) is flagged
    expected = 0.1 * config.BRIGHT_BLUE_ERROR_FACTOR if flagged else 0.1
    assert star.parallax_error_used_mas == pytest.approx(expected)
    assert star.parallax_error_mas == 0.1  # the published error is kept beside it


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
    with pytest.raises(UpstreamUnavailable):
        gaia.sample_count(ctx, sample.box_corners(83.8, -5.4, 0.1, 0.1), ["ruwe < 1.4"])
    corners = sample.box_corners(83.8, -5.4, 0.1, 0.1)
    key = gaia.sample_key(corners, ["ruwe < 1.4"], what="h8_count", top=None)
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
    a = gaia.sample_key(corners, ["ruwe < 1.4"], what="h8_sample", top=10)
    b = gaia.sample_key(corners, ["ruwe < 1.2"], what="h8_sample", top=10)
    c = gaia.sample_key(corners, ["ruwe < 1.4"], what="h8_count", top=None)
    assert len({a.digest, b.digest, c.digest}) == 3
