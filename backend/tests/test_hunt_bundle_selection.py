"""Issue #247 (A22.7.5, A22.5): selection.json and coverage.moc.fits of the bundle.

Built offline from the synthetic fixture run and its register; the H8 ``Sample`` comes from the
fake Gaia TAP of ``test_hunt_runaways_sample``. The MOC is checked by reading the written bytes
back."""

from __future__ import annotations

import copy
import dataclasses
import json
import math
import re
from pathlib import Path
from typing import Any

import astropy.units as u
import httpx
import pytest
from mocpy import MOC

from app.core.area.geometry import AreaBox
from app.core.card.validate import check
from app.core.hunts import codes
from app.core.hunts.bundle_provenance import pinned_version
from app.core.hunts.bundle_selection import (
    CUT_KINDS,
    MOC_FILE,
    SELECTION_FILE,
    SELECTION_SCHEMA_FILE,
    BundleSelectionError,
    build_selection_files,
    searched_polygons,
    write_moc_bytes,
    write_selection_files,
)
from app.core.hunts.register import register as app_register
from app.core.hunts.runaways import config
from app.core.hunts.runaways.sample import Sample, box_corners, build_sample
from tests.test_hunt_fixtures import CLAIMS, HUNTS_DIR, REGISTER, _load
from tests.test_hunt_runaways_sample import REAL, Archive, make_ctx
from tests.test_hunt_runaways_sample import run as sample_run

RUN = _load(HUNTS_DIR / "run.json")
HUNTS = [h["id"] for h in RUN["hunts"]]
WITH_MOC = {"variables", "runaways", "dimmers", "asteroids", "ir_excess"}
ARCSEC = 1.0 / 3600.0


def _entry(run: dict[str, Any], hunt_id: str) -> dict[str, Any]:
    return next(h for h in run["hunts"] if h["id"] == hunt_id)


def _run_copy() -> dict[str, Any]:
    return copy.deepcopy(RUN)


def _doc(files: dict[str, bytes]) -> dict[str, Any]:
    return json.loads(files[SELECTION_FILE])  # type: ignore[no-any-return]


def _moc(files: dict[str, bytes], tmp_path: Path) -> MOC:
    path = tmp_path / "read_back.moc.fits"
    path.write_bytes(files[MOC_FILE])
    return MOC.from_fits(path)


def _inside(moc: MOC, ra: float, dec: float) -> bool:
    return bool(moc.contains_lonlat([ra] * u.deg, [dec] * u.deg)[0])


def _at(box: dict[str, float], x: float, y: float) -> tuple[float, float]:
    """(ra, dec) of the point ``(x, y)`` degrees from the box centre on its tangent plane."""
    plane = AreaBox(box["ra"], box["dec"], box["width_deg"] / 2, box["height_deg"] / 2)
    return plane.deproject(x, y)


def _uncover(run: dict[str, Any], hunt_id: str, *squares: int) -> dict[str, Any]:
    entry = _entry(run, hunt_id)
    parts = [
        {"square": i, "code": codes.not_covered(hunt_id, f"square_{i}", "outside_footprint")}
        for i in squares
    ]
    entry["coverage"]["not_covered"] = parts
    entry["coverage"]["squares_covered"] = entry["coverage"]["squares_total"] - len(squares)
    entry["missing"] = [p["code"] for p in parts]
    return run


def _sample_inputs(sample: Sample) -> dict[str, Any]:
    """The fixture run made to match a Sample: its region and version, and no cuts of its own."""
    run = _run_copy()
    run["region"] = dict(sample.region)
    entry = _entry(run, "runaways")
    entry["version"] = sample.hunt_version
    entry["selection"] = []
    return run


def _sampled(tmp_path: Path, archive: Archive) -> tuple[Sample, dict[str, Any]]:
    sample = sample_run(tmp_path, archive)
    return sample, _sample_inputs(sample)


# ------------------------------------------------------------------- both files from the fixture


def test_mocpy_is_pinned() -> None:
    assert pinned_version("mocpy") == "0.21.0"


@pytest.mark.parametrize("hunt", HUNTS)
def test_each_hunt_yields_its_files_and_the_json_validates(hunt: str) -> None:
    files = build_selection_files(RUN, REGISTER, hunt)
    assert set(files) == ({SELECTION_FILE, MOC_FILE} if hunt in WITH_MOC else {SELECTION_FILE})
    doc = _doc(files)
    check(doc, SELECTION_SCHEMA_FILE)
    assert doc["hunt"] == hunt and doc["synthetic"] is True
    assert doc["coverage"]["moc"] == (MOC_FILE if hunt in WITH_MOC else None)
    assert set(_entry(RUN, hunt)["missing"]) <= set(doc["missing"])
    assert doc["input_releases"]


@pytest.mark.parametrize("hunt", HUNTS)
def test_shipped_samples_are_the_writers_bytes(hunt: str) -> None:
    bundle = HUNTS_DIR / hunt / "bundle"
    files = build_selection_files(RUN, REGISTER, hunt)
    for name, data in files.items():
        assert (bundle / name).read_bytes() == data, name
    assert {p.name for p in bundle.glob("*.fits")} == {n for n in files if n.endswith(".fits")}


@pytest.mark.parametrize("hunt", HUNTS)
def test_selection_json_makes_no_claim(hunt: str) -> None:
    text = build_selection_files(RUN, REGISTER, hunt)[SELECTION_FILE].decode("utf-8")
    for pattern in CLAIMS:
        assert not re.search(pattern, text, re.IGNORECASE), pattern


def test_cuts_carry_value_tag_formula_and_source() -> None:
    doc = _doc(build_selection_files(RUN, REGISTER, "runaways"))
    (cut,) = doc["cuts"]
    assert (cut["name"], cut["op"], cut["value"]) == ("parallax_over_error", "gte", 5)
    assert cut["tag"] == "derived" and cut["formula"] == "parallax_over_error gte 5"
    assert cut["source"] == "synthetic fixture: run record selection (hunt runaways 1.0.0)"
    assert doc["snr_limits"] == ["parallax_over_error"] and doc["magnitude_limits"] == []
    assert doc["calibration_id"] == "runaways-1.0.0-fixture"
    assert doc["published_selection_function"] == {"applied": False, "name": None}


def test_an_applied_selection_function_is_stated() -> None:
    files = build_selection_files(RUN, REGISTER, "runaways", published_selection_function="X")
    assert _doc(files)["published_selection_function"] == {"applied": True, "name": "X"}


@pytest.mark.parametrize("hunt", HUNTS)
def test_every_unknown_has_its_own_missing_line(hunt: str) -> None:
    doc = _doc(build_selection_files(RUN, REGISTER, hunt))
    lines = [m.removeprefix("selection.json: ") for m in doc["missing"]]
    for cut in doc["cuts"]:
        for field, label in (("adql", "ADQL"), ("tap_url", "TAP URL"), ("release", "release")):
            assert cut[field] is not None or f"no {label} was given for cut {cut['name']}" in lines
    needed = {
        "no query was given": not doc["queries"],
        "no expected count was given": doc["expected_count"] is None,
        "no magnitude limit is among the cuts": not doc["magnitude_limits"],
        "no signal-to-noise limit is among the cuts": not doc["snr_limits"],
        "the required quality flags were not given": doc["required_quality_flags"] is None,
        "no calibration id was given": doc["calibration_id"] is None,
        "no record of pending decisions was given": not doc["pending_decisions"],
        "no cut is recorded": not doc["cuts"],
        "no input release is recorded": not doc["input_releases"],
    }
    for line, unknown in needed.items():
        assert (line in lines) == unknown, line
    assert (doc["coverage"]["moc"] is None) == any(
        m.startswith("coverage.moc.fits: ") for m in doc["missing"]
    )


def test_every_known_cut_key_is_classified() -> None:
    keys = {c["key"] for h in RUN["hunts"] for c in h["selection"]}
    for path in HUNTS_DIR.glob("*/rows.json"):
        keys |= {c["key"] for c in _load(path)["selection"]}
    keys |= {c.name for c in config.cuts()}
    keys |= {c["name"] for c in config.selection_cuts()}
    assert keys <= set(CUT_KINDS)
    assert set(CUT_KINDS.values()) == {"magnitude", "snr", "quality", "other"}


def test_an_unclassified_cut_is_listed() -> None:
    run = _run_copy()
    _entry(run, "runaways")["selection"] = [{"key": "zzz", "op": "gte", "value": 1}]
    doc = _doc(build_selection_files(run, REGISTER, "runaways"))
    assert any("cut zzz is not classified" in m for m in doc["missing"])
    assert doc["snr_limits"] == doc["magnitude_limits"] == []


def test_a_run_that_is_not_synthetic_says_so() -> None:
    run = _run_copy()
    run["release"] = "QR3"
    doc = _doc(build_selection_files(run, app_register(), "runaways"))
    assert doc["synthetic"] is False
    assert doc["cuts"][0]["source"].startswith("run record selection")


# ------------------------------------------------------------------------------------- the MOC


def test_moc_holds_the_covered_squares_and_stops_at_their_edges(tmp_path: Path) -> None:
    moc = _moc(build_selection_files(RUN, REGISTER, "asteroids"), tmp_path)
    for square in RUN["squares"]:
        assert _inside(moc, square["box"]["ra"], square["box"]["dec"])
    box = RUN["squares"][0]["box"]  # its east and north edges are outer edges of the union
    half = box["width_deg"] / 2
    assert _inside(moc, *_at(box, half - 15 * ARCSEC, 0.0))
    assert not _inside(moc, *_at(box, half + 60 * ARCSEC, 0.0))
    assert _inside(moc, *_at(box, 0.0, half - 15 * ARCSEC))
    assert not _inside(moc, *_at(box, 0.0, half + 60 * ARCSEC))


def test_moc_leaves_out_the_square_that_was_not_covered(tmp_path: Path) -> None:
    run = _uncover(_run_copy(), "asteroids", 1)
    files = build_selection_files(run, REGISTER, "asteroids")
    moc = _moc(files, tmp_path)
    assert not _inside(moc, 150.75, 2.75)  # only square 1 held it
    assert _inside(moc, 150.0, 2.75)  # the strip square 2 also holds stays
    for square in run["squares"][1:]:
        assert _inside(moc, square["box"]["ra"], square["box"]["dec"])
    assert _doc(files)["coverage"]["squares_covered"] == 3


@pytest.mark.parametrize("only", ["not_covered", "missing"])
def test_either_source_alone_leaves_the_square_out(only: str, tmp_path: Path) -> None:
    run = _uncover(_run_copy(), "asteroids", 1)
    entry = _entry(run, "asteroids")
    if only == "not_covered":
        entry["missing"] = []
    else:
        entry["coverage"]["not_covered"] = []
    moc = _moc(build_selection_files(run, REGISTER, "asteroids"), tmp_path)
    assert not _inside(moc, 150.75, 2.75)


def test_a_catalogue_moc_is_the_region_not_the_padded_squares(tmp_path: Path) -> None:
    files = build_selection_files(RUN, REGISTER, "runaways")
    assert files[MOC_FILE] == write_moc_bytes([box_corners(**RUN["region"])])
    point = (151.53, 2.75)  # in square 1, east of the 3 degree region
    assert not _inside(_moc(files, tmp_path), *point)
    squares = _moc(build_selection_files(RUN, REGISTER, "asteroids"), tmp_path)
    assert _inside(squares, *point)


@pytest.mark.parametrize("ra,dec", [(0.0, 0.0), (0.01, 45.0), (10.0, 89.5), (200.0, -90.0)])
def test_moc_across_ra_zero_and_near_the_poles(ra: float, dec: float, tmp_path: Path) -> None:
    run = _run_copy()
    box = {"ra": ra, "dec": dec, "width_deg": 2.0, "height_deg": 2.0}
    run["region"] = box
    moc = _moc(build_selection_files(run, REGISTER, "runaways"), tmp_path)
    for x, y in ((0.0, 0.0), (0.9, 0.9), (-0.9, -0.9)):
        assert _inside(moc, *_at(box, x, y))
    for x, y in ((1.1, 0.0), (-1.1, 0.0), (0.0, 1.1), (0.0, -1.1)):
        assert not _inside(moc, *_at(box, x, y))
    assert moc.sky_fraction * 41252.96 == pytest.approx(4.02, rel=0.02)


def test_two_builds_are_byte_identical_whatever_the_input_order() -> None:
    run = _uncover(_run_copy(), "asteroids", 1, 4)
    shuffled = copy.deepcopy(run)
    shuffled["squares"].reverse()
    _entry(shuffled, "asteroids")["coverage"]["not_covered"].reverse()
    _entry(shuffled, "asteroids")["missing"].reverse()
    first = build_selection_files(run, REGISTER, "asteroids")
    assert first == build_selection_files(run, REGISTER, "asteroids")
    assert first == build_selection_files(shuffled, REGISTER, "asteroids")
    assert len(first[MOC_FILE]) % 2880 == 0
    assert first[SELECTION_FILE].endswith(b"\n") and b"\r" not in first[SELECTION_FILE]


def test_written_files_match_and_a_stale_moc_is_removed(tmp_path: Path) -> None:
    out = tmp_path / "bundle"
    paths = write_selection_files(RUN, REGISTER, "runaways", out)
    built = build_selection_files(RUN, REGISTER, "runaways")
    assert {p.name: p.read_bytes() for p in paths} == built
    run = _run_copy()
    _entry(run, "runaways")["missing"] = [codes.archive("runaways", "gaia")]
    write_selection_files(run, REGISTER, "runaways", out)
    assert [p.name for p in out.iterdir()] == [SELECTION_FILE]


def test_an_empty_polygon_list_raises() -> None:
    with pytest.raises(BundleSelectionError):
        write_moc_bytes([])


# ------------------------------------------------------------------------------------ refusals


def _no_moc(run: dict[str, Any], hunt: str, words: str, **kw: Any) -> dict[str, Any]:
    polygons, reason = searched_polygons(run, hunt, **kw)
    assert polygons == [] and reason and words in reason
    files = build_selection_files(run, REGISTER, hunt, **kw)
    assert MOC_FILE not in files
    doc = _doc(files)
    assert doc["coverage"]["moc"] is None and f"{MOC_FILE}: {reason}" in doc["missing"]
    return doc


@pytest.mark.parametrize(
    "hunt,words",
    [
        ("cold_worlds", "shape is not known"),
        ("slow_movers", "state is failed"),
        ("active_asteroids", "state is not_covered"),
    ],
)
def test_fixture_hunts_without_an_honest_moc(hunt: str, words: str) -> None:
    _no_moc(RUN, hunt, words)


@pytest.mark.parametrize("hunt", ["runaways", "asteroids"])
def test_an_archive_code_means_no_moc(hunt: str) -> None:
    run = _run_copy()
    _entry(run, hunt)["missing"] = [codes.archive(hunt, "gaia")]
    _no_moc(run, hunt, "a service failed")


@pytest.mark.parametrize("criterion", ["row_limit", "count_mismatch"])
def test_an_incomplete_sample_code_means_no_moc(criterion: str) -> None:
    run = _run_copy()
    _entry(run, "runaways")["missing"] = [codes.sample_limited("runaways", criterion)]
    _no_moc(run, "runaways", "incomplete")


@pytest.mark.parametrize("criterion", ["row_limit", "count_mismatch"])
def test_an_incomplete_code_in_the_run_blocks_the_moc_with_a_whole_sample(
    criterion: str, tmp_path: Path
) -> None:
    sample, run = _sampled(tmp_path, Archive(REAL))
    assert sample.missing == ()
    code = codes.sample_limited("runaways", criterion)
    _entry(run, "runaways")["missing"] = [code]
    _no_moc(run, "runaways", code, sample=sample)


def test_a_pixel_hunt_without_square_counts_never_gets_the_region() -> None:
    run = _run_copy()
    run["squares"][0]["state"] = "failed"
    coverage = _entry(run, "asteroids")["coverage"]
    del coverage["squares_total"]
    del coverage["squares_covered"]
    _no_moc(run, "asteroids", "does not count its squares")


def test_a_stated_sample_limit_keeps_the_moc() -> None:
    run = _run_copy()
    _entry(run, "runaways")["missing"] = [codes.sample_limited("runaways", "r_below_18")]
    assert searched_polygons(run, "runaways")[1] is None


def test_all_squares_uncovered_means_no_moc() -> None:
    run = _uncover(_run_copy(), "asteroids", 1, 2, 3, 4)
    _no_moc(run, "asteroids", "no square was covered")


@pytest.mark.parametrize("field,value", [("squares_total", 5), ("squares_covered", 3)])
def test_inconsistent_square_counts_mean_no_moc(field: str, value: int) -> None:
    run = _run_copy()
    _entry(run, "asteroids")["coverage"][field] = value
    _no_moc(run, "asteroids", "the coverage counts")


def test_an_unknown_square_means_no_moc() -> None:
    run = _uncover(_run_copy(), "asteroids", 9)
    _no_moc(run, "asteroids", "are not in the run")


@pytest.mark.parametrize("state", ["failed", "skipped", "todo"])
def test_an_unfinished_asteroid_square_means_no_moc_unless_listed(state: str) -> None:
    run = _run_copy()
    run["squares"][0]["state"] = state
    _no_moc(run, "asteroids", "were not finished")
    assert searched_polygons(run, "ir_excess")[1] is None
    listed = _uncover(run, "asteroids", 1)
    polygons, reason = searched_polygons(listed, "asteroids")
    assert reason is None and len(polygons) == 3


def test_refused_inputs() -> None:
    with pytest.raises(BundleSelectionError, match="not in run"):
        build_selection_files(RUN, REGISTER, "transients")
    with pytest.raises(BundleSelectionError, match="not in the register"):
        build_selection_files(RUN, [], "runaways")
    for where in ("region", "cut"):
        run = _run_copy()
        if where == "region":
            run["region"]["ra"] = math.nan
        else:
            _entry(run, "runaways")["selection"][0]["value"] = math.inf
        with pytest.raises(BundleSelectionError, match="not finite"):
            build_selection_files(run, REGISTER, "runaways")


# ------------------------------------------------------------------------------- with a Sample


def test_a_sample_gives_the_exact_adql_and_both_queries(tmp_path: Path) -> None:
    sample, run = _sampled(tmp_path, Archive(REAL))
    files = build_selection_files(run, REGISTER, "runaways", sample=sample)
    doc = _doc(files)
    n = len(config.cuts())
    assert [c["name"] for c in doc["cuts"][:n]] == [c.name for c in config.cuts()]
    for cut in doc["cuts"][:n]:
        assert sample.sample_adql and cut["adql"] in sample.sample_adql
        assert cut["formula"] == cut["adql"] and cut["op"] is None
        assert cut["tap_url"] == sample.tap_url and cut["release"] == sample.release
        assert cut["source"] == f"synthetic fixture: H8 sample query (runaways {config.VERSION})"
    assert [(q["kind"], q["adql"]) for q in doc["queries"]] == [
        ("count", sample.count_adql),
        ("sample", sample.sample_adql),
    ]
    assert doc["expected_count"] == len(REAL)
    assert doc["required_quality_flags"] == ["ruwe_max"]
    assert doc["snr_limits"] == ["parallax_over_error_min", "significance_min"]
    assert doc["pending_decisions"] == config.pending()
    assert any("no TAP URL was given for the count query" in m for m in doc["missing"])
    assert doc["coverage"]["moc"] == MOC_FILE
    assert files[MOC_FILE] == write_moc_bytes([sample.corners])


def test_a_run_record_cut_the_sample_does_not_hold_is_kept(tmp_path: Path) -> None:
    sample, run = _sampled(tmp_path, Archive(REAL))
    _entry(run, "runaways")["selection"] = [
        {"key": "ruwe", "op": "lt", "value": config.RUWE_MAX},
        {"key": "n_epochs", "op": "gte", "value": 40},
    ]
    doc = _doc(build_selection_files(run, REGISTER, "runaways", sample=sample))
    assert [c["name"] for c in doc["cuts"]] == [
        *(c.name for c in config.cuts()),
        *(c["name"] for c in config.selection_cuts()),
        "n_epochs",
    ]


def test_a_sample_records_every_speed_and_selection_threshold(tmp_path: Path) -> None:
    sample, run = _sampled(tmp_path, Archive(REAL))
    doc = _doc(build_selection_files(run, REGISTER, "runaways", sample=sample))
    by_name = {c["name"]: c for c in doc["cuts"]}
    local = [c["name"] for c in config.selection_cuts()]
    for threshold in config.selection_cuts():
        cut = by_name[threshold["name"]]
        assert cut["value"] == threshold["value"] and cut["op"] is not None
        assert cut["adql"] is None and cut["tap_url"] is None and cut["release"] is None
        assert cut["source"] == (
            f"synthetic fixture: H8 selection thresholds (runaways {config.VERSION})"
        )
    assert (by_name["runaway_2d_km_s_above"]["op"], by_name["upper_ms_bp_rp_below"]["op"]) == (
        "gt",
        "lt",
    )
    (line,) = [m for m in doc["missing"] if "applied after the query" in m]
    assert all(name in line for name in local)
    assert "astrometric_excess_noise_sig_max" not in by_name


def test_a_sample_of_an_old_hunt_version_is_refused(tmp_path: Path) -> None:
    sample, run = _sampled(tmp_path, Archive(REAL))
    old = dataclasses.replace(sample, hunt_version="0.0.1")
    _entry(run, "runaways")["version"] = "0.0.1"
    with pytest.raises(BundleSelectionError, match="no longer holds"):
        build_selection_files(run, REGISTER, "runaways", sample=old)


def test_a_different_value_for_the_same_cut_is_refused(tmp_path: Path) -> None:
    sample, run = _sampled(tmp_path, Archive(REAL))
    _entry(run, "runaways")["selection"] = [{"key": "parallax_over_error", "op": "gte", "value": 5}]
    with pytest.raises(BundleSelectionError, match="different values"):
        build_selection_files(run, REGISTER, "runaways", sample=sample)


@pytest.mark.parametrize(
    "key,op,value",
    [
        ("ruwe", "gt", config.RUWE_MAX),
        ("ruwe", "between", config.RUWE_MAX),
        ("parallax_over_error", "lte", config.PARALLAX_OVER_ERROR_MIN),
    ],
)
def test_a_cut_that_bounds_the_other_side_is_refused(
    key: str, op: str, value: float, tmp_path: Path
) -> None:
    sample, run = _sampled(tmp_path, Archive(REAL))
    _entry(run, "runaways")["selection"] = [{"key": key, "op": op, "value": value}]
    with pytest.raises(BundleSelectionError, match="different sides"):
        build_selection_files(run, REGISTER, "runaways", sample=sample)


def test_a_row_limit_sample_lists_the_count_query_only(tmp_path: Path) -> None:
    sample, run = _sampled(tmp_path, Archive(REAL, count=config.ROW_LIMIT + 1))
    doc = _no_moc(run, "runaways", "incomplete", sample=sample)
    assert [q["kind"] for q in doc["queries"]] == ["count"]
    assert codes.sample_limited("runaways", "row_limit") in doc["missing"]


def test_a_count_mismatch_sample_means_no_moc(tmp_path: Path) -> None:
    sample, run = _sampled(tmp_path, Archive(REAL, count=len(REAL) + 1))
    _no_moc(run, "runaways", "incomplete", sample=sample)


def test_a_failed_archive_lists_no_query(tmp_path: Path) -> None:
    ctx = make_ctx(tmp_path, httpx.MockTransport(lambda _: httpx.Response(500)))
    sample = build_sample(ctx, 83.8, -5.4, 0.1, 0.1)
    doc = _no_moc(_sample_inputs(sample), "runaways", "a service failed", sample=sample)
    assert doc["queries"] == [] and doc["expected_count"] is None
    for cut in doc["cuts"][: len(config.cuts())]:
        assert (
            cut["source"] == f"synthetic fixture: H8 sample definition (runaways {config.VERSION})"
        )
        assert cut["adql"] and cut["tap_url"] is None
    assert "selection.json: no query was given" in doc["missing"]


def test_a_sample_that_does_not_belong_is_refused(tmp_path: Path) -> None:
    sample, run = _sampled(tmp_path, Archive(REAL))
    with pytest.raises(BundleSelectionError, match="not 'variables'"):
        build_selection_files(run, REGISTER, "variables", sample=sample)
    with pytest.raises(BundleSelectionError, match="another region"):
        build_selection_files(RUN, REGISTER, "runaways", sample=sample)
    other = dataclasses.replace(sample, hunt_version="9.9.9")
    with pytest.raises(BundleSelectionError, match="another hunt version"):
        build_selection_files(run, REGISTER, "runaways", sample=other)
    moved = dataclasses.replace(sample, corners=sample.corners[::-1])
    with pytest.raises(BundleSelectionError, match="corners"):
        build_selection_files(run, REGISTER, "runaways", sample=moved)
