"""Issue #245 (A22.7.1, A22.7.2, A22.7.6): the run record and the scan plan with hunts.

The synthetic run and plan validate against their schemas, agree with the rows fixtures of #224,
and a record without hunts is still valid. Offline."""

from __future__ import annotations

import re
from typing import Any

from app.contract.run_schema import Run
from app.contract.scan_plan_schema import ScanPlan
from tests.test_contract_fixtures import VALIDATORS
from tests.test_hunt_fixtures import CLAIMS, HUNTS_DIR, REGISTER, REPLIES, _load, _strings

RUN = _load(HUNTS_DIR / "run.json")
PLAN = _load(HUNTS_DIR / "plan.json")
BY_ID = {h["id"]: h for h in REGISTER}
HUNTS = {h["id"]: h for h in RUN["hunts"]}


def _older() -> dict[str, Any]:
    """The fixture run as it was recorded before hunts: none of the A22.7.2 additions."""
    added = {"hunts_done", "hunts_failed", "candidates"}
    old = {k: v for k, v in RUN.items() if k not in {"hunts", "seed", "software"}}
    old["totals"] = {k: v for k, v in RUN["totals"].items() if k not in added}
    old["events"] = [e for e in RUN["events"] if "hunt" not in e]
    return old


def test_the_run_and_the_plan_validate() -> None:
    VALIDATORS["run"].validate(RUN)
    Run.model_validate(RUN)
    VALIDATORS["scan-plan"].validate(PLAN)
    ScanPlan.model_validate(PLAN)


def test_a_record_and_a_plan_without_hunts_still_validate() -> None:
    old = _older()
    VALIDATORS["run"].validate(old)
    Run.model_validate(old)
    # an older record keeps either kind; only a run with hunts must be a discovery run
    VALIDATORS["run"].validate({**old, "kind": "known"})
    plan = {k: v for k, v in PLAN.items() if k != "hunts"}
    VALIDATORS["scan-plan"].validate({**plan, "kind": "known"})
    ScanPlan.model_validate(plan)


def test_the_run_agrees_with_the_rows_fixtures() -> None:
    assert set(HUNTS) == set(REPLIES)
    for hunt, entry in HUNTS.items():
        reply = REPLIES[hunt]
        for key in ("version", "state", "totals", "coverage", "selection", "missing"):
            assert entry[key] == reply[key], (hunt, key)
        assert entry["level"] == BY_ID[hunt]["level"]
    states = {h["state"] for h in HUNTS.values()}
    assert {"done", "failed", "not_covered"} <= states
    assert any(h["state"] == "done" and h["coverage"]["not_covered"] for h in HUNTS.values())
    assert any(h["level"] == "experimental" for h in HUNTS.values())


def test_not_covered_squares_are_squares_of_the_run_and_the_plan() -> None:
    for record, indexes in ((RUN, RUN["squares"]), (PLAN, PLAN["squares"])):
        known = {s["index"] for s in indexes}
        for entry in record["hunts"]:
            parts = (entry["coverage"] or {}).get("not_covered", [])
            assert {p["square"] for p in parts if "square" in p} <= known, entry["id"]


def test_rows_ready_lists_the_ids_of_the_rows_fixtures_once_per_done_hunt() -> None:
    ready = [e for e in RUN["events"] if e["type"] == "rows_ready"]
    done = [h for h, r in REPLIES.items() if r["state"] == "done"]
    assert sorted(e["hunt"] for e in ready) == sorted(done)
    for event in ready:
        keys = ("row_id", "status", "ra", "dec")
        expected = [{k: s[k] for k in keys} for s in REPLIES[event["hunt"]]["rows"]]
        assert event["rows"] == expected, event["hunt"]
    times = [e["t"] for e in RUN["events"]]
    assert times == sorted(times)


def test_a_hunt_over_squares_has_one_unit_event_per_square_counted_from_0() -> None:
    for entry in RUN["hunts"]:
        units = [
            e["unit"]
            for e in RUN["events"]
            if e["type"] == "hunt_unit_done" and e["hunt"] == entry["id"]
        ]
        if entry["state"] != "done":
            assert units == [], entry["id"]
        elif entry["progress"]["unit"] == "squares":
            assert units == list(range(entry["progress"]["total"])), entry["id"]
        else:
            assert units == [0], entry["id"]  # one chunk


def test_the_square_events_replay_the_squares_inside_the_asteroids_window() -> None:
    events = RUN["events"]
    window = next(
        e["t"] for e in events if e["type"] == "hunt_started" and e["hunt"] == "asteroids"
    )
    end = next(e["t"] for e in events if e["type"] == "hunt_done" and e["hunt"] == "asteroids")
    for square in RUN["squares"]:
        started, done = (
            next(e["t"] for e in events if e["type"] == kind and e.get("square") == square["index"])
            for kind in ("square_started", "square_done")
        )
        assert window < started < done < end, square["index"]
        assert square["state"] == "done"


def test_the_square_hunts_cover_the_same_squares_in_the_run_the_plan_and_the_rows() -> None:
    plan = {h["id"]: h for h in PLAN["hunts"]}
    for hunt in ("asteroids", "ir_excess"):
        total = len(RUN["squares"])
        entry = HUNTS[hunt]
        assert entry["progress"] == {"done": total, "total": total, "unit": "squares"}
        for coverage in (entry["coverage"], plan[hunt]["coverage"], REPLIES[hunt]["coverage"]):
            assert (coverage["squares_covered"], coverage["squares_total"]) == (total, total), hunt


def test_the_plan_estimate_is_more_than_the_longest_hunt() -> None:
    longest = max(h["estimate_s"] for h in PLAN["hunts"] if h["estimate_s"] is not None)
    assert PLAN["estimate_s"] > longest


def test_the_coverage_percentage_comes_from_covered_fraction() -> None:
    mocs = [h for h in PLAN["hunts"] if h["coverage"] and "moc_url" in h["coverage"]]
    assert mocs
    for entry in mocs:
        fraction = entry["coverage"]["covered_fraction"]
        assert 0 <= fraction <= 1
        assert (fraction < 1) == (entry["state"] == "partial"), entry["id"]


def test_run_totals_count_the_hunts() -> None:
    done = [h for h in HUNTS.values() if h["state"] == "done"]
    assert RUN["totals"]["hunts_done"] == len(done)
    assert RUN["totals"]["hunts_failed"] == sum(h["state"] == "failed" for h in HUNTS.values())
    assert RUN["totals"]["candidates"] == sum(
        h["totals"]["candidates"] for h in done if h["id"] != "asteroids"
    )


def test_the_plan_shows_every_plan_state_and_says_why() -> None:
    states = {h["state"] for h in PLAN["hunts"]}
    assert states == {"ready", "partial", "not_covered", "disabled"}
    assert len({h["id"] for h in PLAN["hunts"]}) == len(PLAN["hunts"])
    assert set(HUNTS) <= {h["id"] for h in PLAN["hunts"]}
    for entry in PLAN["hunts"]:
        assert entry["version"] == BY_ID[entry["id"]]["version"]
        assert (entry["state"] != "ready") == ("reason" in entry), entry["id"]


def test_the_run_and_the_plan_are_marked_synthetic_and_claim_nothing() -> None:
    assert RUN["release"] == PLAN["release"] == "synthetic_fixture"
    for text in _strings(RUN) + _strings(PLAN):
        for pattern in CLAIMS:
            assert not re.search(pattern, text, re.IGNORECASE), f"{pattern!r} in {text!r}"


def test_schema_rejects_the_defects_the_rules_name() -> None:
    hunt = RUN["hunts"][0]
    event = {"t": 1, "type": "rows_ready", "hunt": "variables", "rows": []}
    runs = {
        "hunts on a Known objects run": {**RUN, "kind": "known"},
        "totals of a hunt that is not done": {**RUN, "hunts": [{**hunt, "state": "running"}]},
        "a done hunt without totals": {
            **RUN,
            "hunts": [{**hunt, "totals": dict.fromkeys(hunt["totals"])}],
        },
        "a hunt that is off": {**RUN, "hunts": [{**hunt, "level": "off"}]},
        "a hunt event with no hunt": {**RUN, "events": [{"t": 1, "type": "hunt_done"}]},
        "a square event with a hunt": {
            **RUN,
            "events": [{"t": 1, "type": "run_done", "hunt": "variables"}],
        },
        "rows_ready with no rows": {
            **RUN,
            "events": [{k: v for k, v in event.items() if k != "rows"}],
        },
        "rows on another event": {**RUN, "events": [{**event, "type": "hunt_done"}]},
        "a unit event with no row count": {
            **RUN,
            "events": [{"t": 1, "type": "hunt_unit_done", "hunt": "variables", "unit": 1}],
        },
    }
    for label, bad in runs.items():
        assert not VALIDATORS["run"].is_valid(bad), label
    entry = PLAN["hunts"][-1]  # the disabled hunt
    plans = {
        "hunts on a Known objects plan": {**PLAN, "kind": "known"},
        "a disabled hunt with no reason": {
            **PLAN,
            "hunts": [{k: v for k, v in entry.items() if k != "reason"}],
        },
        "a covered fraction over 1": {
            **PLAN,
            "hunts": [{**PLAN["hunts"][0], "coverage": {"moc_url": "x", "covered_fraction": 1.5}}],
        },
        "both coverage shapes at once": {
            **PLAN,
            "hunts": [{**PLAN["hunts"][0], "coverage": {"moc_url": "x", "squares_total": 4}}],
        },
    }
    for label, bad in plans.items():
        assert not VALIDATORS["scan-plan"].is_valid(bad), label
