"""Issue #221 (A22.7.1): the hunt register and ``GET /v1/hunts``. Offline; the autouse guard in
conftest blocks the network."""

from __future__ import annotations

from typing import get_args

import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter

from app.api import hunts as hunts_api
from app.contract.hunt_register_schema import HuntId, HuntRegister
from app.core.card.validate import ContractViolation, check, errors
from app.core.hunts.register import SCHEMA, register
from app.main import create_app
from app.settings import Settings


def test_reply_validates_and_holds_every_hunt(client: TestClient) -> None:
    reply = client.get("/v1/hunts")
    assert reply.status_code == 200
    body = reply.json()
    check(body, SCHEMA)
    TypeAdapter(HuntRegister).validate_python(body)
    ids = [h["id"] for h in body]
    assert len(ids) == len(set(ids))
    assert set(ids) == set(get_args(get_args(HuntId.__value__)[0]))
    assert body == register()


def test_only_asteroids_is_available_and_the_rest_say_why() -> None:
    for hunt in register():
        availability = hunt["availability"]
        if hunt["id"] == "asteroids":
            assert availability == {"state": "available"}
        else:
            assert availability["state"] == "disabled"
            assert availability["reason"].startswith(f"hunt:{hunt['id']}:")
        assert hunt["calibration"] is None


# id: kind, level, weight, version (A22.2, A22.4.2, Q-529).
EXPECTED = {
    "variables": ("search", "off", "light", "0.0.0"),
    "cold_worlds": ("search", "off", "light", "0.0.0"),
    "asteroids": ("characterisation", "characterisation", "heavy", "1.0.0"),
    "runaways": ("search", "off", "light", "0.0.0"),
    "ir_excess": ("characterisation", "off", "light", "0.0.0"),
    "dimmers": ("search", "off", "light", "0.0.0"),
    "active_asteroids": ("search", "off", "heavy", "0.0.0"),
    "slow_movers": ("search", "off", "heavy", "0.0.0"),
    "transients": ("context", "off", "light", "0.0.0"),
    "dark_companions": ("context", "off", "light", "0.0.0"),
}


def test_values_are_the_ones_of_the_spec_and_q529() -> None:
    hunts = register()
    got = {h["id"]: (h["kind"], h["level"], h["weight"], h["version"]) for h in hunts}
    assert got == EXPECTED
    for hunt in hunts:
        if hunt["id"] not in ("asteroids", "dark_companions"):
            assert hunt["availability"]["reason"] == f"hunt:{hunt['id']}:not_built"
        assert [r["id"] for r in hunt["routes"]] == (["vsx"] if hunt["id"] == "variables" else [])


def test_a_disabled_hunt_is_off() -> None:
    # A22.10.1: every other level requires merged code.
    for hunt in register():
        assert (hunt["level"] == "off") == (hunt["availability"]["state"] == "disabled")


def test_an_available_hunt_with_a_reason_is_rejected() -> None:
    body = register()
    body[2]["availability"] = {"state": "available", "reason": "hunt:asteroids:not_built"}
    assert errors(body, SCHEMA)


def test_dark_companions_waits_for_gaia_dr4() -> None:
    hunts = {h["id"]: h for h in register()}
    reason = hunts["dark_companions"]["availability"]["reason"]
    assert reason == "hunt:dark_companions:needs_release:gaia_dr4"


def test_no_search_hunt_is_validated_without_a_calibration() -> None:
    assert not [h for h in register() if h["level"] == "validated"]


def test_a_disabled_hunt_without_a_reason_is_rejected() -> None:
    body = register()
    body[0]["availability"] = {"state": "disabled"}
    assert errors(body, SCHEMA)
    with pytest.raises(ContractViolation):
        check(body, SCHEMA)


def test_an_invalid_register_is_not_served(
    offline_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Q-40: a reply that fails its schema is a server error, never sent.
    body = register()
    body[0]["availability"] = {"state": "disabled"}
    monkeypatch.setattr(hunts_api, "register", lambda: body)
    app = create_app(offline_settings)
    with TestClient(app, raise_server_exceptions=False) as client:
        reply = client.get("/v1/hunts")
    assert reply.status_code == 500
    assert "variables" not in reply.text


def test_callers_cannot_change_the_register() -> None:
    register()[0]["releases"].append("changed")
    assert "changed" not in register()[0]["releases"]
