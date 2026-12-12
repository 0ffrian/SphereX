"""H8 selection: runaway candidates and fast stars, kept apart (issue #229).

Every star here is made up; no network. The refused and mismatched samples go through
``build_sample`` with the fake archive of the sample tests.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import replace
from pathlib import Path
from typing import Any

import httpx
import pytest

from app.core.hunts.runaways import config, select
from app.core.hunts.runaways.sample import Sample, SampleStar, build_sample
from app.core.hunts.runaways.select import (
    KIND_CANDIDATE,
    KIND_FAST,
    NEEDS_SPECTROSCOPY,
    Selection,
    select_runaways,
)
from tests.test_hunt_runaways_sample import Archive, make_ctx, run
from tests.test_hunt_runaways_speed import star_with_peculiar

TAGS = {"measured", "derived", "model_dependent", "inferred_from_analog", "artistic"}
RED_FAINT: dict[str, Any] = {"g_mag": 17.0, "bp_rp": 1.3}
EXPECTED_TAGS = {
    "ra": "measured",
    "dec": "measured",
    "ref_epoch": "measured",
    "parallax_mas": "measured",
    "parallax_error_used_mas": "measured",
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
    "flags": "derived",
    "basis": "derived",
    "parallax_corrected_mas": "model_dependent",
    "kind": "model_dependent",
    "abs_g_mag": "model_dependent",
    "distance_kpc": "model_dependent",
    "distance_lo_kpc": "model_dependent",
    "distance_hi_kpc": "model_dependent",
    "tangential_km_s": "model_dependent",
    "tangential_error_km_s": "model_dependent",
    "peculiar_2d_km_s": "model_dependent",
    "peculiar_2d_error_km_s": "model_dependent",
    "significance_2d": "model_dependent",
    "peculiar_3d_km_s": "model_dependent",
    "peculiar_3d_error_km_s": "model_dependent",
    "significance_3d": "model_dependent",
    "passed_2d_failed_3d": "model_dependent",
}
EXPECTED_WARNINGS = [
    "The parallax cut removes distant OB stars.",
    "Blue horizontal-branch halo stars can pass as runaway candidates.",
    "No extinction correction: the magnitude and colour box also excludes reddened OB stars "
    "near the plane, where most runaways are.",
    "Radial velocities of hot stars are not vetted.",
    "The flat rotation curve is unreliable near the Galactic centre.",
    "Speeds are biased upward when their significance is low.",
    "A star marked passed_2d_failed_3d passes the 2D cuts only: with its radial velocity, the "
    "3D speed fails them.",
    "Bright blue stars have no widened parallax error, so their significance may be too high.",
]


def sample_of(*stars: SampleStar, missing: tuple[str, ...] = ()) -> Sample:
    return Sample(
        hunt_version=config.VERSION,
        release="gaia_dr3",
        region={"ra": 300.0, "dec": 40.0, "width_deg": 1.0, "height_deg": 1.0},
        corners=(),
        circle=(300.0, 40.0, 1.0),
        cuts=({"name": "ruwe_max", "value": 1.4, "adql": "ruwe < 1.4"},),
        pending_decisions=config.pending(),
        stars=stars,
        expected_count=len(stars),
        count_matches=True,
        table=None,
        count_table=None,
        tap_url=None,
        count_adql=None,
        sample_adql=None,
        fetched_at=None,
        zero_point_library="test",
        missing=missing,
    )


def field(n: int = 30) -> list[SampleStar]:
    """Ordinary red stars with peculiar speeds from 5 to about 15 km/s."""
    return [
        star_with_peculiar(
            75.0 + 0.001 * i, 2.0, 5.0 + i / 3.0, source_id=str(1000 + i), **RED_FAINT
        )
        for i in range(n)
    ]


def young(source_id: str, speed: float, **kw: Any) -> SampleStar:
    """Parallax 1 mas and G = 10 give absolute G = 0; BP-RP = 0."""
    return star_with_peculiar(75.0, 2.0, speed, source_id=source_id, **kw)


def ids(rows: tuple[select.Row, ...]) -> list[str]:
    return [r.source_id for r in rows]


@pytest.mark.parametrize(
    "speed,error,basis,passes",
    [
        (25.0, 1.0, "2d", False),  # not above the limit
        (25.001, 1.0, "2d", True),
        (30.0, 10.0, "2d", True),  # significance exactly 3
        (29.999, 10.0, "2d", False),
        (24.0, 1.0, "2d", False),
        (30.0, 1.0, "3d", False),
        (30.001, 1.0, "3d", True),
        (28.0, 1.0, "3d", False),  # passes in 2D, not in 3D
        (60.0, 20.0, "3d", True),
        (60.0, 20.001, "3d", False),
    ],
)
def test_a_candidate_needs_both_the_speed_and_the_significance(
    speed: float, error: float, basis: str, passes: bool
) -> None:
    assert select.passes_runaway_cuts(speed, error, basis) is passes


@pytest.mark.parametrize(
    "abs_g,bp_rp,upper",
    [
        (0.99, 0.49, True),
        (1.0, 0.0, False),
        (0.0, 0.5, False),
        (None, 0.0, False),
        (0.0, None, False),
    ],
)
def test_the_upper_main_sequence_edges(
    abs_g: float | None, bp_rp: float | None, upper: bool
) -> None:
    assert select.is_upper_main_sequence(abs_g, bp_rp) is upper


def test_2d_and_3d_candidates_and_the_spectroscopy_note() -> None:
    out = select_runaways(
        sample_of(
            young("1", 60.0),
            young("2", 60.0, rv_excess=80.0),
            young("3", 10.0),  # too slow
            young("4", 60.0, pmra_error_mas_yr=20.0),  # not significant
            young("5", 60.0, g_mag=15.0),  # not upper main sequence
        ),
        seed=1,
    )
    assert sorted(ids(out.candidates)) == ["1", "2"]
    by_id = {r.source_id: r for r in out.candidates}
    assert by_id["1"].basis == "2d" and by_id["1"].needs == NEEDS_SPECTROSCOPY
    assert by_id["2"].basis == "3d" and by_id["2"].needs is None
    assert by_id["2"].peculiar_3d_km_s == pytest.approx(100.0)
    assert by_id["2"].significance_3d is not None
    assert all(r.kind == KIND_CANDIDATE for r in out.candidates)
    for r in out.candidates:
        sig = r.significance_2d if r.basis == "2d" else r.significance_3d
        assert sig is not None and sig >= config.SIGNIFICANCE_MIN


def test_a_star_that_passes_2d_and_fails_3d_is_a_candidate_with_the_flag() -> None:
    star = young("1", 60.0, rv_excess=20.0, rv_error_km_s=200.0)
    (row,) = select_runaways(sample_of(star), 1).candidates
    assert row.basis == "3d" and row.needs is None and row.passed_2d_failed_3d
    assert row.significance_3d is not None and row.significance_3d < config.SIGNIFICANCE_MIN
    assert row.significance_2d >= config.SIGNIFICANCE_MIN
    assert row.to_dict()["passed_2d_failed_3d"] == {"value": True, "tag": "model_dependent"}


def test_a_precise_radial_velocity_below_the_3d_limit_keeps_a_2d_candidate() -> None:
    # 2D 27 km/s passes 25; 3D is also 27, below 30 on speed, not on noise
    out = select_runaways(sample_of(young("1", 27.0, rv_excess=0.0)), 1)
    (row,) = out.candidates
    assert row.significance_3d is not None and row.significance_3d >= config.SIGNIFICANCE_MIN
    assert row.passed_2d_failed_3d and out.n_passed_2d_failed_3d == 1


def test_a_star_that_fails_2d_and_3d_is_not_a_candidate() -> None:
    star = young("1", 20.0, rv_excess=20.0, rv_error_km_s=200.0)
    out = select_runaways(sample_of(star), 1)
    assert out.candidates == () and out.n_passed_2d_failed_3d == 0 and out.n_with_speed == 1


def test_candidates_that_pass_only_in_2d_are_flagged_and_counted() -> None:
    noisy: dict[str, Any] = {"rv_excess": 0.0, "rv_error_km_s": 200.0}
    out = select_runaways(
        sample_of(
            young("1", 60.0, **noisy),  # 2D only: flagged and counted
            young("2", 60.0),  # 2D candidate, no radial velocity
            young("3", 60.0, rv_excess=80.0),  # passes both
            young("4", 20.0, **noisy),  # fails both
            young("5", 60.0, g_mag=15.0, **noisy),  # not upper main sequence
        ),
        seed=1,
    )
    assert sorted(ids(out.candidates)) == ["1", "2", "3"]
    assert {r.source_id: r.passed_2d_failed_3d for r in out.candidates} == {
        "1": True,
        "2": False,
        "3": False,
    }
    assert out.n_passed_2d_failed_3d == 1
    assert json.loads(out.to_json())["n_passed_2d_failed_3d"] == 1
    assert any("passed_2d_failed_3d" in w for w in out.warnings)


@pytest.mark.parametrize("speed_3d,passes", [(29.0, False), (31.0, True)])
def test_a_star_below_the_2d_limit_is_judged_with_the_3d_limit(
    speed_3d: float, passes: bool
) -> None:
    star = young("1", 20.0, rv_excess=(speed_3d**2 - 20.0**2) ** 0.5)
    out = select_runaways(sample_of(star), 1)
    assert ids(out.candidates) == (["1"] if passes else [])
    if passes:
        assert out.candidates[0].basis == "3d"
        assert out.candidates[0].peculiar_3d_km_s == pytest.approx(speed_3d)


def red(source_id: str, speed: float, **kw: Any) -> SampleStar:
    return star_with_peculiar(75.0, 2.0, speed, source_id=source_id, **RED_FAINT, **kw)


def test_the_fast_threshold_of_a_known_list() -> None:
    # 1..21: median 11, median absolute deviation 5
    threshold, reason = select.fast_threshold(float(v) for v in range(1, 22))
    assert reason is None and threshold == pytest.approx(11.0 + 5.0 * 1.4826 * 5.0)
    assert select.fast_threshold(float(v) for v in range(20))[0] is not None
    assert select.fast_threshold(float(v) for v in range(19)) == (None, "too_few_stars")


def test_the_fast_list_uses_the_2d_speed_of_every_star() -> None:
    # 2D speeds 1..25: median 13, median absolute deviation 6; some have a radial velocity
    stars = [
        red(str(100 + v), float(v), **({"rv_excess": 500.0} if v % 3 == 0 else {}))
        for v in range(1, 26)
    ]
    plain = select_runaways(sample_of(*stars), 1)
    assert plain.fast_threshold_km_s == pytest.approx(13.0 + 5.0 * 1.4826 * 6.0, abs=1e-6)
    assert plain.fast_stars == ()  # a large 3D speed does not make a fast star
    out = select_runaways(sample_of(*stars, red("1", 300.0, rv_excess=1.0)), 1)
    assert ids(out.fast_stars) == ["1"] and out.fast_stars[0].basis == "3d"


@pytest.mark.parametrize("below,listed", [(False, False), (True, True)])
def test_a_fast_star_is_strictly_above_the_threshold(
    monkeypatch: pytest.MonkeyPatch, below: bool, listed: bool
) -> None:
    star = red("1", 100.0)
    speed = select.star_speed(star, 1)
    assert isinstance(speed, select.StarSpeed)
    at = speed.peculiar_2d_km_s
    threshold = math.nextafter(at, 0.0) if below else at
    monkeypatch.setattr(select, "fast_threshold", lambda _: (threshold, None))
    assert bool(select_runaways(sample_of(star), 1).fast_stars) is listed


def test_absolute_magnitude_and_the_3d_significance_values() -> None:
    assert select.absolute_g(12.0, 2.0) == pytest.approx(3.505149978)
    star = young("1", 60.0, rv_excess=80.0, ruwe=1.23)
    (row,) = select_runaways(sample_of(star), 1).candidates
    assert row.abs_g_mag == pytest.approx(0.0)
    assert row.ruwe == 1.23 and row.to_dict()["ruwe"] == {"value": 1.23, "tag": "measured"}
    assert row.peculiar_3d_km_s is not None and row.peculiar_3d_error_km_s is not None
    assert row.significance_3d == row.peculiar_3d_km_s / row.peculiar_3d_error_km_s
    assert row.significance_2d == row.peculiar_2d_km_s / row.peculiar_2d_error_km_s


def test_a_halo_star_is_a_fast_star_and_not_a_candidate() -> None:
    halo = star_with_peculiar(75.0, 2.0, 300.0, source_id="9", flags=("x",), **RED_FAINT)
    out = select_runaways(sample_of(*field(), halo), 1)
    assert out.candidates == () and ids(out.fast_stars) == ["9"]
    (row,) = out.fast_stars
    assert row.kind == KIND_FAST and row.needs == NEEDS_SPECTROSCOPY and row.flags == ("x",)
    assert row.significance_2d > 0
    assert out.fast_threshold_km_s is not None and out.fast_unavailable is None
    assert 15.0 < out.fast_threshold_km_s < 300.0


def test_a_blue_horizontal_branch_like_star_passes_and_the_output_warns() -> None:
    star = young("1", 250.0, g_mag=10.6, bp_rp=0.1, flags=("bright_blue",))
    out = select_runaways(sample_of(star), 1)
    assert ids(out.candidates) == ["1"] and out.candidates[0].flags == ("bright_blue",)
    assert any("horizontal-branch" in w for w in out.warnings)


def test_a_candidate_is_not_also_a_fast_star() -> None:
    out = select_runaways(sample_of(*field(), young("1", 300.0)), 1)
    assert ids(out.candidates) == ["1"] and out.fast_stars == ()


def test_a_fast_motion_across_the_sky_from_rotation_alone_is_not_a_candidate() -> None:
    star = star_with_peculiar(45.0, 0.0, 5.0, parallax=0.25, source_id="1", g_mag=12.0)
    out = select_runaways(sample_of(star), 1)
    assert out.candidates == () and out.n_with_speed == 1
    row = select.star_speed(star, 1)
    assert isinstance(row, select.StarSpeed) and row.tangential_km_s > config.RUNAWAY_2D_KM_S


def test_stars_without_a_speed_are_counted_with_their_reason() -> None:
    out = select_runaways(
        sample_of(young("1", 60.0, pmra_mas_yr=None), young("2", 60.0, parallax=-1.0)), 1
    )
    assert out.n_stars == 2 and out.n_with_speed == 0 and out.candidates == ()
    assert out.no_speed == {"missing_input": 1, "non_positive_parallax": 1}


def test_a_star_without_a_colour_is_counted_and_cannot_be_a_candidate() -> None:
    out = select_runaways(sample_of(young("1", 60.0, bp_rp=None)), 1)
    assert out.candidates == () and out.n_without_colour == 1


def test_a_small_patch_has_no_fast_list() -> None:
    out = select_runaways(sample_of(*field(config.FAST_MIN_STARS - 1)), 1)
    assert out.fast_stars == () and out.fast_threshold_km_s is None
    assert out.fast_unavailable == "too_few_stars" and out.state == "selected"


def test_a_patch_with_no_spread_has_no_fast_list() -> None:
    same = [young(str(i), 10.0, **RED_FAINT) for i in range(25)]
    out = select_runaways(sample_of(*same), 1)
    assert out.fast_unavailable == "zero_mad" and out.fast_stars == ()


def test_rows_are_ordered_by_ra_then_source_id() -> None:
    a, b, c = young("10", 60.0), young("9", 60.0), young("1", 60.0)
    c = replace(c, ra=c.ra + 0.001)
    assert ids(select_runaways(sample_of(c, a, b), 1).candidates) == ["9", "10", "1"]


def mixed() -> list[SampleStar]:
    return [*field(), young("1", 60.0), young("2", 80.0, rv_excess=50.0)]


def test_the_same_inputs_give_the_same_bytes_in_any_order() -> None:
    stars = mixed()
    first = select_runaways(sample_of(*stars), 3).to_json().encode()
    assert select_runaways(sample_of(*stars), 3).to_json().encode() == first
    assert select_runaways(sample_of(*reversed(stars)), 3).to_json().encode() == first


def test_adding_a_star_changes_no_other_row() -> None:
    before = select_runaways(sample_of(*mixed()), 3)
    after = select_runaways(sample_of(*mixed(), young("7", 90.0)), 3)
    old = {r.source_id: r for r in before.candidates}
    new = {r.source_id: r for r in after.candidates}
    assert set(new) == set(old) | {"7"}
    assert all(new[i] == old[i] for i in old)


def test_a_new_seed_changes_the_errors_only() -> None:
    a = select_runaways(sample_of(young("1", 60.0)), 3).candidates[0]
    b = select_runaways(sample_of(young("1", 60.0)), 4).candidates[0]
    assert a.peculiar_2d_km_s == b.peculiar_2d_km_s
    assert a.peculiar_2d_error_km_s != b.peculiar_2d_error_km_s


def test_a_negative_seed_is_rejected_even_without_stars() -> None:
    with pytest.raises(ValueError, match="seed"):
        select_runaways(sample_of(), -1)


def test_a_failed_archive_gives_a_refused_selection(tmp_path: Path) -> None:
    ctx = make_ctx(tmp_path, httpx.MockTransport(lambda r: httpx.Response(503, content=b"down")))
    out = select_runaways(build_sample(ctx, 83.8, -5.4, 0.1, 0.1), 1)
    assert out.state == "refused" and out.missing == ("hunt:runaways:archive:gaia",)
    assert out.candidates == () and out.fast_stars == ()
    assert out.fast_unavailable == "sample_refused"


@pytest.mark.parametrize("rows,state", [([{"source_id": "1"}], "selected"), ([], "refused")])
def test_a_count_mismatch_is_carried(
    tmp_path: Path, rows: list[dict[str, str]], state: str
) -> None:
    out = select_runaways(run(tmp_path, Archive(rows, count=5)), 1)
    assert out.state == state and out.count_matches is False
    assert out.missing == ("hunt:runaways:sample_limited:count_mismatch",)


def test_an_empty_patch_is_selected_not_refused() -> None:
    out = select_runaways(sample_of(), 1)
    assert out.state == "selected" and out.n_stars == 0 and out.candidates == ()


def full_output() -> tuple[Selection, dict[str, Any]]:
    out = select_runaways(
        sample_of(*field(), young("1", 60.0), young("2", 60.0, rv_excess=80.0)), 5
    )
    return out, json.loads(out.to_json())


def test_every_value_is_tagged_and_the_run_is_described() -> None:
    out, doc = full_output()
    assert len(doc["candidates"]) == 2
    for row in doc["candidates"]:
        assert set(row) == {"source_id", "needs", *select.FIELD_TAGS}
        for name, tag in select.FIELD_TAGS.items():
            assert tag in TAGS and row[name]["tag"] == tag
    for name, tag in select.FIELD_TAGS.items():
        if tag in ("derived", "model_dependent"):
            assert select.FIELD_NOTES[name]
    assert doc["field_tags"] == EXPECTED_TAGS
    note = doc["field_notes"]["fast_threshold_km_s"]
    assert note.startswith("median + 5.0 * 1.4826 * median absolute deviation of the patch's 2D")
    assert "flat Galactic rotation curve" in note and "Reid et al. 2019" in note
    assert doc["fast_threshold_km_s"]["tag"] == "model_dependent"
    assert doc["field_notes"]["tangential_km_s"].endswith("distance = 1/parallax")
    assert doc["seed"] == 5 and doc["hunt_version"] == config.VERSION == "0.2.0"
    assert doc["sample_cuts"] and doc["pending_decisions"] == config.pending()
    assert {c["name"] for c in doc["selection_cuts"]} >= {
        "runaway_2d_km_s_above",
        "significance_min",
        "r0_kpc",
    }
    assert doc["warnings"] == list(out.warnings) == EXPECTED_WARNINGS


def test_no_row_is_called_a_finding() -> None:
    _, doc = full_output()
    assert not re.search(r"\b(discover\w*|new|confirm\w*)\b", json.dumps(doc), re.IGNORECASE)
    assert "status" not in doc["candidates"][0]
