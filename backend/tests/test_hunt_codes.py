"""Hunt refusal codes and API errors (A22.7.1, A22.7.4; issue #222)."""

from __future__ import annotations

import ast
import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import hunts as api
from app.core.card.validate import SCHEMAS_DIR
from app.core.hunts import codes
from app.core.hunts.register import register
from app.errors import ApiError, install_error_handlers

TABLE = json.loads((SCHEMAS_DIR.parent / "hunt-codes.json").read_text(encoding="utf-8"))
HUNTS_DIR = Path(codes.__file__).parent

BUILT = [
    *(codes.not_covered("variables", "square_29", r) for r in codes.NOT_COVERED_REASONS),
    codes.not_covered("cold_worlds", "patch", "outside_footprint"),
    codes.needs_release("dark_companions", "gaia_dr4"),
    codes.not_built("runaways"),
    codes.archive("variables", "tess"),
    codes.known_check("variables", "vsx"),
    *(codes.calibration("variables", s) for s in codes.CALIBRATION_STATES),
    codes.sample_limited("runaways", "r_lt_18"),
    codes.gate_not_passed("asteroids"),
]


def _pattern(template: str) -> str:
    return re.sub(r"<[a-z]+>", "[a-z0-9_]+", template)


def test_hunt_ids_are_the_register_ids() -> None:
    assert sorted(codes.HUNT_IDS) == sorted(h["id"] for h in register())


@pytest.mark.parametrize("code", BUILT)
def test_every_builder_round_trips(code: str) -> None:
    assert str(codes.parse(code)) == code


def test_parse_reads_the_parts() -> None:
    parsed = codes.parse("hunt:variables:not_covered:square_29:no_visit_pair")
    assert parsed == codes.HuntCode("variables", "not_covered", ("square_29", "no_visit_pair"))


def test_the_shared_table_lists_exactly_the_codes_that_can_be_built() -> None:
    rows = [row["code"] for row in TABLE["codes"]]
    for code in BUILT:
        assert sum(bool(re.fullmatch(_pattern(r), code)) for r in rows) == 1, code
    for row in rows:
        assert any(re.fullmatch(_pattern(row), code) for code in BUILT), row
    assert {codes.parse(c).namespace for c in BUILT} == set(codes.NAMESPACES)


@pytest.mark.parametrize(
    "code",
    [
        "",
        "area:bad_box",
        "hunt:variables",
        "hunt:planets:not_built",
        "hunt:variables:truncated",
        "hunt:variables:calibration:old",
        "hunt:variables:not_covered:square_29:cloudy",
        "hunt:variables:not_covered:no_visit_pair",
        "hunt:variables:not_covered:banana:no_visit_pair",
        "hunt:variables:not_covered:square:no_visit_pair",
        "hunt:variables:not_covered:square_:no_visit_pair",
        "hunt:variables:not_covered:patch_2:no_visit_pair",
        "hunt:variables:not_built:extra",
        "hunt:variables:archive",
        "hunt:variables:archive:",
        "hunt:variables:archive:TESS",
    ],
)
def test_parse_refuses_a_bad_code(code: str) -> None:
    with pytest.raises(codes.HuntCodeError):
        codes.parse(code)


def test_a_builder_cannot_smuggle_in_an_extra_segment() -> None:
    with pytest.raises(codes.HuntCodeError):
        codes.archive("variables", "tess:down")


def test_no_code_is_written_by_hand_elsewhere_in_core_hunts() -> None:
    # Catches a literal or f-string that starts with "hunt:". A code put together so that no
    # single piece starts with it (a join, or "hu" + "nt:") gets past.
    for path in HUNTS_DIR.rglob("*.py"):
        if path.name == "codes.py":
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                assert not node.value.startswith("hunt:"), f"{path.name}:{node.lineno}"


ERRORS: dict[str, Callable[[], Any]] = {
    "hunt:unknown": lambda: api.check_hunts(["planets"]),
    "hunt:disabled": lambda: api.check_hunts(["dark_companions"]),
    "hunt:none": lambda: api.check_hunts([]),
    "hunt_not_in_run": lambda: api.hunt_not_in_run("variables", "run-1"),
    "row_not_found": lambda: api.row_not_found("V7"),
    "hunt_not_done": lambda: api.hunt_not_done("variables"),
    "route_not_available": lambda: api.route_not_available("V7"),
}


def test_the_shared_table_lists_every_api_error() -> None:
    assert [e["error"] for e in TABLE["errors"]] == list(ERRORS)


@pytest.mark.parametrize("row", TABLE["errors"], ids=lambda row: row["error"])
def test_each_api_error_has_its_status_and_the_scan_error_body(row: dict[str, Any]) -> None:
    # The routes that raise most of these are not built yet, so a throwaway route stands in.
    app = FastAPI()
    install_error_handlers(app)

    @app.get("/raise")
    def raise_it() -> None:
        result = ERRORS[row["error"]]()  # check_hunts raises; a builder returns
        assert isinstance(result, ApiError)
        raise result

    res = TestClient(app).get("/raise")
    assert res.status_code == row["status"]
    body = res.json()
    assert set(body) == {"error", "detail"}
    assert body["error"] == row["error"]
    assert body["detail"]


@pytest.mark.parametrize(
    ("reason", "why"),
    [
        (codes.needs_release("dark_companions", "gaia_dr4"), "It opens with Gaia DR4."),
        (codes.needs_release("runaways", "gaia_dr5"), "It opens with a later data release."),
        (codes.not_built("runaways"), "It is not available yet."),
    ],
)
def test_disabled_names_the_reason_in_words_not_the_code(reason: str, why: str) -> None:
    error = api.hunt_disabled("A hunt", reason)
    assert error.detail == f"'A hunt' cannot run. {why}"


def test_disabled_does_not_repeat_a_release_the_title_names() -> None:
    reason = codes.needs_release("dark_companions", "gaia_dr4")
    error = api.hunt_disabled("Gaia DR4 dark companions", reason)
    assert error.detail == "'Gaia DR4 dark companions' cannot run. Its data is not out yet."


def test_disabled_with_a_malformed_reason_is_still_a_422() -> None:
    error = api.hunt_disabled("A hunt", "not a hunt code")
    assert error.status == 422
    assert error.code == "hunt:disabled"
    assert error.detail == "'A hunt' cannot run. It is not available yet."


def test_every_needs_release_reason_has_a_readable_name_in_the_register() -> None:
    for hunt in register():
        availability = hunt["availability"]
        if availability["state"] != "disabled":
            continue
        code = codes.parse(availability["reason"])
        if code.namespace == "needs_release":
            assert api.RELEASE_NAMES[code.parts[0]] in hunt["releases"]


def test_check_hunts_refuses_a_disabled_hunt_after_an_available_one() -> None:
    with pytest.raises(ApiError) as info:
        api.check_hunts(["asteroids", "dark_companions"])
    assert info.value.code == "hunt:disabled"
    assert "hunt:" not in info.value.detail


def test_unknown_is_reported_before_disabled() -> None:
    with pytest.raises(ApiError) as info:
        api.check_hunts(["dark_companions", "planets"])
    assert info.value.code == "hunt:unknown"


def test_an_available_hunt_passes() -> None:
    api.check_hunts(["asteroids"])
