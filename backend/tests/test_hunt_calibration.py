"""Issue #251 (A22.7.1, A22.10.4): the calibration schema, route and synthetic table. Offline."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter

from app.contract.hunt_calibration_schema import HuntCalibration
from app.core.hunts import calibration, codes
from app.core.hunts.register import register
from app.main import create_app
from app.settings import BACKEND_DIR
from tests.conftest import make_settings
from tests.test_contract_fixtures import SHARED, VALIDATORS

HUNTS_DIR = SHARED / "fixtures" / "hunts"
FIXTURE = json.loads((HUNTS_DIR / "variables" / "calibration.json").read_text(encoding="utf-8"))
# The synthetic table is for version 1.0.0; the real "variables" hunt is not built (0.0.0), so
# the route tests ship it as the table of "asteroids", the one hunt at 1.0.0.
SHIPPED = {**FIXTURE, "calibration_id": "asteroids-1.0.0-fixture", "hunt": "asteroids"}


@pytest.fixture
def assets(tmp_path: Path) -> Path:
    return tmp_path / "assets"


@pytest.fixture
def api(fixture_cache: Path, assets: Path) -> Iterator[TestClient]:
    app = create_app(make_settings(fixture_cache))
    app.state.ctx.settings.assets_dir = assets
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


def _ship(assets: Path, table: dict[str, Any], version: str = "1.0.0") -> None:
    path = calibration.table_path(assets, "asteroids", version)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(table), encoding="utf-8")


def test_the_fixture_validates_and_agrees_with_the_register_and_rows() -> None:
    VALIDATORS["hunt-calibration"].validate(FIXTURE)
    TypeAdapter(HuntCalibration).validate_python(FIXTURE)
    assert calibration._defects(FIXTURE) == []
    entries = json.loads((HUNTS_DIR / "register.json").read_text(encoding="utf-8"))
    entry = next(h for h in entries if h["id"] == FIXTURE["hunt"])
    assert entry["version"] == FIXTURE["hunt_version"]
    assert entry["calibration"] == {
        "id": FIXTURE["calibration_id"],
        "measured_at": FIXTURE["measured_at"],
    }
    row = json.loads((HUNTS_DIR / "variables/rows/V1.json").read_text(encoding="utf-8"))
    false = row["rates"]["false_candidates"]
    assert row["rates"]["completeness"]["calibration_id"] == FIXTURE["calibration_id"]
    assert false["calibration_id"] == FIXTURE["calibration_id"]
    assert false["range"] == FIXTURE["purity"]["false_rate_range"]
    assert false["controls"] == [c["name"] for c in FIXTURE["purity"]["controls"]]
    assert FIXTURE["provenance"]["assumption"].startswith("synthetic fixture")


def test_the_route_serves_the_table_and_the_register_names_it(
    api: TestClient, assets: Path
) -> None:
    _ship(assets, SHIPPED)
    reply = api.get("/v1/hunts/asteroids/calibration")
    assert reply.status_code == 200
    assert reply.json() == SHIPPED
    entries = {h["id"]: h for h in api.get("/v1/hunts").json()}
    assert entries["asteroids"]["calibration"] == {
        "id": SHIPPED["calibration_id"],
        "measured_at": SHIPPED["measured_at"],
    }
    assert entries["variables"]["calibration"] is None


@pytest.mark.parametrize("hunt_id", [h["id"] for h in register()])
def test_no_table_is_a_refusal(api: TestClient, hunt_id: str) -> None:
    reply = api.get(f"/v1/hunts/{hunt_id}/calibration")
    assert reply.status_code == 404
    assert reply.json() == {
        "error": codes.calibration(hunt_id, "none"),
        "detail": "Completeness not measured for this hunt yet.",
    }


def test_the_route_reads_its_words_from_the_shared_file(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(codes._words(), "hunt:<id>:calibration:none", "words from the file")
    assert api.get("/v1/hunts/asteroids/calibration").json()["detail"] == "words from the file"


def test_the_refusal_words_are_the_shared_ones() -> None:
    table = json.loads((SHARED / "hunt-codes.json").read_text(encoding="utf-8"))
    words = {c["code"]: c["words"] for c in table["codes"]}
    assert words["hunt:<id>:calibration:none"] == "Completeness not measured for this hunt yet."


def test_a_table_of_another_version_is_not_served(api: TestClient, assets: Path) -> None:
    _ship(assets, {**SHIPPED, "hunt_version": "0.9.0"}, version="0.9.0")
    assert api.get("/v1/hunts/asteroids/calibration").status_code == 404


def test_an_unknown_hunt(api: TestClient) -> None:
    reply = api.get("/v1/hunts/planets/calibration")
    assert reply.status_code == 422
    assert reply.json()["error"] == "hunt:unknown"


def _edit(change: Callable[[dict[str, Any]], None]) -> dict[str, Any]:
    table = deepcopy(SHIPPED)
    change(table)
    return table


BAD = {
    "another hunt": _edit(lambda t: t.update(hunt="variables")),
    "another version": _edit(lambda t: t.update(hunt_version="2.0.0")),
    "a patch table": _edit(lambda t: t.update(scope="patch")),
    "no purity": _edit(lambda t: t.pop("purity")),
    "no assumption": _edit(lambda t: t["provenance"].pop("assumption")),
    "measured tag": _edit(lambda t: t["provenance"].update(tag="measured")),
    "rate outside ci": _edit(lambda t: t["completeness"][0].update(rate=0.99)),
    "more recovered than injected": _edit(lambda t: t["completeness"][0].update(n_recovered=999)),
    "bin off the axes": _edit(lambda t: t["completeness"][0].update(bin=[4, 0])),
    "reversed range": _edit(lambda t: t["purity"].update(false_rate_range=[0.2, 0.1])),
    "not a number": _edit(lambda t: t["curve"]["params"].update(x50=float("nan"))),
    "edges not increasing": _edit(lambda t: t["axes"][0].update(edges=[5, 100, 20, 50, 200])),
    "reversed covariate": _edit(lambda t: t["covariates"][0].update(range=[100, 0.05])),
    "more false than searched": _edit(lambda t: t["purity"]["controls"][0].update(n_false=10**9)),
    "one control, two ends": _edit(lambda t: t["purity"]["controls"].pop()),
    "held out over": _edit(lambda t: t["purity"]["held_out"].update(n_later_catalogued=101)),
    "gate over": _edit(lambda t: t["gate"].update(n_recovered=301)),
    "rate is not recovered over injected": _edit(lambda t: t["completeness"][0].update(rate=0.31)),
    "range end is not the controls' rate": _edit(
        lambda t: t["purity"].update(false_rate_range=[0.0019, 0.0030])
    ),
    "epochs out of order": _edit(
        lambda t: t["fields"][0].update(epochs=["2025-01-01", "2018-01-01"])
    ),
    "axis key twice": _edit(lambda t: t["axes"][1].update(key="expected_snr")),
    "covariate key twice": _edit(lambda t: t["covariates"][1].update(key="period_d")),
}


@pytest.mark.parametrize("name", BAD)
def test_a_defective_table_is_never_sent_and_keeps_the_register(
    api: TestClient, assets: Path, name: str
) -> None:
    _ship(assets, BAD[name])
    reply = api.get("/v1/hunts/asteroids/calibration")
    assert reply.status_code == 500
    assert reply.json()["error"] == "internal"
    listed = api.get("/v1/hunts")
    assert listed.status_code == 200
    assert all(h["calibration"] is None for h in listed.json())


def test_every_committed_table_loads() -> None:
    # Guards the first table HN-4 commits: it passes while no table is committed, and fails
    # the day a committed table is wrong, in schema, hunt, version or consistency.
    assets = BACKEND_DIR / "assets"
    versions = {h["id"]: h["version"] for h in register()}
    for path in (assets / "hunts").glob("*/calibration-*.json"):
        version = path.stem.removeprefix("calibration-")
        assert path.parent.name in versions
        assert calibration.load_shipped(assets, path.parent.name, version) is not None
