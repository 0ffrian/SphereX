"""Issue #224 (A22.7.3, A22.7.6): the row schemas and the synthetic hunts fixture.

Every fixture file validates against its schema (``jsonschema``, which keeps the if/then rules the
generated models drop), row ids are unique per hunt and follow the letter rule, the list reply
agrees with the rows it lists, and no fixture string makes a claim the hunts must never make
(A22.3.6). Offline."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import pytest
from pydantic import TypeAdapter

from app.contract.hunt_register_schema import HuntRegister
from app.contract.hunt_row_schema import HuntRow
from app.contract.hunt_rows_schema import HuntRows
from tests.test_contract_fixtures import SHARED, VALIDATORS

HUNTS_DIR = SHARED / "fixtures" / "hunts"

# A22.7.3: the letter(s) of each hunt's row ids. H7 (transients) is a context layer with no
# candidates and no letter, so it has no rows.
LETTERS = {
    "variables": "V",
    "cold_worlds": "W",
    "dimmers": "PD",
    "asteroids": "TK",
    "active_asteroids": "A",
    "slow_movers": "M",
    "runaways": "R",
    "ir_excess": "X",
    "dark_companions": "B",
}

# A22.3.6, whole words and case-insensitive; the same rules as frontend/src/test/claimWords.ts,
# which test_claim_rules_match_the_frontend_helper compares them with.
CLAIMS = [r"\bdiscovered\b", r"\bnew\b", r"\bconfirmed\b", r"\bfound\s+an?\b"]
CLAIM_WORDS_TS = SHARED.parent / "frontend" / "src" / "test" / "claimWords.ts"

STATUS_TOTAL = {
    "candidate": "candidates",
    "recovery": "recovered",
    "ruled_out": "ruled_out",
    "unsure": "unsure",
    "unchecked": "unchecked",
}


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


REGISTER = _load(HUNTS_DIR / "register.json")
REPLIES = {p.parent.name: _load(p) for p in sorted(HUNTS_DIR.glob("*/rows.json"))}
ROW_FILES = sorted(HUNTS_DIR.glob("*/rows/*.json"))
ROWS = {(p.parent.parent.name, p.stem): _load(p) for p in ROW_FILES}
DONE = [h for h, reply in REPLIES.items() if reply["state"] == "done"]


def _strings(node: Any) -> list[str]:
    if isinstance(node, str):
        return [node]
    if isinstance(node, list):
        return [s for item in node for s in _strings(item)]
    if isinstance(node, dict):
        return [s for k, v in node.items() for s in [k, *_strings(v)]]
    return []


def _rows_of(hunt: str) -> list[dict[str, Any]]:
    return [row for (h, _), row in ROWS.items() if h == hunt]


def test_register_validates_and_names_every_hunt_state() -> None:
    VALIDATORS["hunt-register"].validate(REGISTER)
    TypeAdapter(HuntRegister).validate_python(REGISTER)
    assert len({h["id"] for h in REGISTER}) == len(REGISTER) == 10
    assert any(h["availability"]["state"] == "disabled" for h in REGISTER)
    assert any(h["level"] == "experimental" for h in REGISTER)
    assert any(h["level"] == "context" for h in REGISTER)


def test_every_fixture_file_validates() -> None:
    assert ROW_FILES and REPLIES
    for hunt, reply in REPLIES.items():
        VALIDATORS["hunt-rows"].validate(reply)
        HuntRows.model_validate(reply)
        assert reply["hunt"] == hunt
    for (hunt, row_id), row in ROWS.items():
        VALIDATORS["hunt-row"].validate(row)
        HuntRow.model_validate(row)
        assert (row["hunt"], row["row_id"]) == (hunt, row_id)


def test_run_has_every_hunt_state_of_a22_7_6() -> None:
    states = {reply["state"] for reply in REPLIES.values()}
    assert {"done", "failed", "not_covered"} <= states
    # done with a coverage gap, and done without one
    gaps = [h for h in DONE if REPLIES[h]["coverage"]["not_covered"]]
    assert gaps and set(DONE) - set(gaps)
    by_id = {h["id"]: h for h in REGISTER}
    # every hunt of the register is in the run, except the two that have no rows by design: a
    # context layer (H7 has no candidates and no row-id letter) and a disabled hunt (A22.7.6)
    assert set(REPLIES) <= set(by_id)
    for hunt in set(by_id) - set(REPLIES):
        entry = by_id[hunt]
        assert entry["level"] == "context" or entry["availability"]["state"] == "disabled", hunt
    # a failed or not covered hunt serves no rows and says why
    for hunt, reply in REPLIES.items():
        if reply["state"] != "done":
            assert reply["rows"] == [] and reply["missing"]
            assert not _rows_of(hunt)
            assert set(reply["totals"].values()) == {None}
    # the register holds the states a run cannot (disabled, experimental)
    experimental = [h["id"] for h in REGISTER if h["level"] == "experimental"]
    assert experimental and all(h in DONE for h in experimental)
    for hunt in experimental:
        assert all(r["rates"] is None for r in _rows_of(hunt))
        assert all(r["status"] != "candidate" for r in _rows_of(hunt))
        assert f"hunt:{hunt}:gate_not_passed" in REPLIES[hunt]["missing"]


def test_versions_agree_with_the_register() -> None:
    by_id = {h["id"]: h for h in REGISTER}
    for hunt, reply in REPLIES.items():
        assert reply["version"] == by_id[hunt]["version"]
    for row in ROWS.values():
        assert row["hunt_version"] == REPLIES[row["hunt"]]["version"]


@pytest.mark.parametrize("hunt", DONE)
def test_row_ids_are_unique_lettered_and_in_right_ascension_order(hunt: str) -> None:
    rows = _rows_of(hunt)
    ids = [r["row_id"] for r in rows]
    assert len(ids) == len(set(ids))
    assert {i[0] for i in ids} <= set(LETTERS[hunt])
    for letter in LETTERS[hunt]:
        mine = sorted((r for r in rows if r["row_id"][0] == letter), key=lambda r: r["row_id"])
        numbers = [int(r["row_id"][1:]) for r in mine]
        assert numbers == list(range(1, len(mine) + 1))
        assert [r["ra"] for r in mine] == sorted(r["ra"] for r in mine)


@pytest.mark.parametrize("hunt", DONE)
def test_list_reply_agrees_with_its_rows(hunt: str) -> None:
    reply, rows = REPLIES[hunt], _rows_of(hunt)
    assert sorted(s["row_id"] for s in reply["rows"]) == sorted(r["row_id"] for r in rows)
    for summary in reply["rows"]:
        row = ROWS[(hunt, summary["row_id"])]
        assert summary == {k: row[k] for k in summary}
    counts = Counter(r["status"] for r in rows)
    assert reply["totals"] == {t: counts[s] for s, t in STATUS_TOTAL.items()}
    for row in rows:
        assert row["hunt"] == hunt


@pytest.mark.parametrize("hunt", DONE)
def test_each_hunt_has_the_statuses_it_makes(hunt: str) -> None:
    statuses = {r["status"] for r in _rows_of(hunt)}
    by_id = {h["id"]: h for h in REGISTER}
    if by_id[hunt]["level"] == "experimental":
        assert statuses == {"recovery"}  # a hunt that has not passed its gate returns known objects
        return
    assert {"recovery", "ruled_out", "unchecked"} <= statuses
    if by_id[hunt]["kind"] == "search":
        assert {"candidate", "unsure"} <= statuses
    else:
        assert {"measurement", "unsure"} <= statuses
    if hunt in {"cold_worlds", "asteroids"}:
        assert {"candidate", "measurement", "unsure"} <= statuses


def test_statuses_have_the_evidence_they_need() -> None:
    for row in ROWS.values():
        status, matches, checks = row["status"], row["matches"], row["checks"]
        if status == "candidate":  # a completed known-object check that found nothing (A22.8.2)
            assert matches and {m["result"] for m in matches} == {"none"}
            assert "fail" not in {c["result"] for c in checks}
        if status == "recovery":
            assert "match" in {m["result"] for m in matches}
        if status == "ruled_out":
            assert "fail" in {c["result"] for c in checks}
        if status == "unchecked":  # not checked is not clean (A22.3.6)
            assert "error" in {m["result"] for m in matches}
            assert any(code.split(":")[2] == "known_check" for code in row["missing"])
        for m in matches:
            assert (m["result"] == "error") == (m["fetched_at"] is None)
            assert ("identifier" in m) == (m["result"] == "match")


def test_every_value_carries_a_tag_that_the_provenance_agrees_with() -> None:
    for row in ROWS.values():
        tagged = {(k, p["tag"]) for p in row["provenance"] for k in p["keys"]}
        for e in row["evidence"]:
            assert (e["key"], e["tag"]) in tagged, (row["row_id"], e["key"])
        for s in row["series"]:
            assert s["tag"] in {"measured", "derived", "model_dependent"}


def test_a_rate_always_carries_its_interval_and_calibration_id() -> None:
    seen = 0
    for row in ROWS.values():
        for rate in (row["rates"] or {}).values():
            seen += 1
            assert rate["calibration_id"]
            assert len(rate.get("band", rate.get("range"))) == 2
    assert seen


def test_fixture_is_marked_synthetic_everywhere() -> None:
    for hunt, reply in REPLIES.items():
        assert "synthetic fixture" in reply["source_line"], hunt
        assert reply["method"].startswith("Synthetic fixture"), hunt
        for p in reply["provenance"]:
            assert p["source"].startswith("synthetic fixture"), hunt
    for key, row in ROWS.items():
        for p in row["provenance"]:
            assert p["source"].startswith("synthetic fixture"), key
        for ident in row["ids"].values():
            for value in [ident] if isinstance(ident, str) else ident:
                assert value.startswith("fixture:"), key
        for m in row["matches"]:
            assert (
                m["version"].endswith("(synthetic fixture)") or "synthetic fixture" in m["version"]
            )
    for entry in REGISTER:
        assert entry["title"].startswith("Synthetic fixture"), entry["id"]


def test_no_fixture_string_makes_a_claim() -> None:
    texts = _strings(REGISTER) + _strings(list(REPLIES.values())) + _strings(list(ROWS.values()))
    assert len(texts) > 500
    for text in texts:
        for pattern in CLAIMS:
            assert not re.search(pattern, text, re.IGNORECASE), f"{pattern!r} in {text!r}"


def test_claim_rules_catch_the_words_and_pass_the_tool_name() -> None:
    def hits(text: str) -> bool:
        return any(re.search(p, text, re.IGNORECASE) for p in CLAIMS)

    for bad in ["Discovered", "a New star", "confirmed", "found a star", "Found  an object"]:
        assert hits(bad), bad
    for good in [
        "24 candidates",
        "Discovery hunts",
        "renew",
        "newly",
        "found 24",
        "Not checked against VSX",
    ]:
        assert not hits(good), good


def test_claim_rules_match_the_frontend_helper() -> None:
    # One list of rules, two copies: this fails when one of them is edited and the other is not.
    source = CLAIM_WORDS_TS.read_text(encoding="utf-8")
    assert re.findall(r"pattern: /(.+?)/gi\b", source) == CLAIMS


def test_not_covered_parts_are_listed_in_missing_and_add_up() -> None:
    for hunt, reply in REPLIES.items():
        coverage = reply["coverage"]
        for part in coverage["not_covered"]:
            assert part["code"] in reply["missing"], (hunt, part)
            where = part["code"].split(":")[3]
            assert where == "patch" or where == f"square_{part['square']}", (hunt, part)
        if "squares_total" in coverage and reply["state"] != "failed":
            squares = [p for p in coverage["not_covered"] if "square" in p]
            assert coverage["squares_covered"] + len(squares) == coverage["squares_total"], hunt
        # a failed service is "not searched", not "not covered" (A22.3.6, A22.7.4)
        assert not any(":archive:" in p["code"] for p in coverage["not_covered"]), hunt


def test_a_completeness_value_lies_inside_its_band() -> None:
    # JSON Schema (draft-07) cannot compare two values, so the fixtures are checked here.
    for key, row in ROWS.items():
        completeness = (row["rates"] or {}).get("completeness")
        if completeness:
            low, high = completeness["band"]
            assert low <= completeness["value"] <= high, key


def test_schema_rejects_the_defects_the_rules_name() -> None:
    row = ROWS[("variables", "V1")]
    validator = VALIDATORS["hunt-row"]
    cases = {
        "row id letter of another hunt": {**row, "row_id": "W1"},
        "candidate with a failed check": {
            **row,
            "checks": [{**row["checks"][0], "result": "fail"}],
        },
        "candidate with no known-object check": {**row, "matches": []},
        "recovery with no match": {**row, "status": "recovery"},
        "an untagged value": {
            **row,
            "evidence": [{k: v for k, v in row["evidence"][0].items() if k != "tag"}],
        },
        "an artistic value": {**row, "evidence": [{**row["evidence"][0], "tag": "artistic"}]},
        "an unknown field": {**row, "claim": "discovered"},
        "a match with no tag": {
            **row,
            "matches": [{k: v for k, v in row["matches"][0].items() if k != "tag"}],
        },
        "a finished query with no fetch time": {
            **row,
            "matches": [{**row["matches"][0], "fetched_at": None}],
        },
        "a failed query with a fetch time": {
            **row,
            "matches": [{**row["matches"][0], "result": "error"}],
        },
        "a not covered code with no where": {
            **row,
            "missing": ["hunt:variables:not_covered:outside_footprint"],
        },
        "a code of no known kind": {**row, "missing": ["hunt:variables:whatever"]},
    }
    for label, bad in cases.items():
        assert not validator.is_valid(bad), label
