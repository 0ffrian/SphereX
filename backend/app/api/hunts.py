"""``GET /v1/hunts`` (A22.7.1, issue #221): the register of the Discovery hunts, and
``GET /v1/hunts/{hunt_id}/calibration`` (issue #251): the shipped table of the running version.
Files in the repo only, no network; replies are checked against their schema before they are sent
(Q-40).

The hunt errors of A22.7.1 (issue #222) are built here, in the ``{error, detail}`` body of the
scan routes. The routes that raise the ones not used here come with the hunt engine."""

from __future__ import annotations

import json
import logging
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import Response

from app.api.deps import get_ctx
from app.core.card.validate import ContractViolation, check
from app.core.hunts import calibration, codes
from app.core.hunts.register import SCHEMA, register
from app.errors import ApiError

router = APIRouter(prefix="/v1", tags=["hunts"])
log = logging.getLogger("shift_spectrum")


def hunt_unknown(hunt_id: str) -> ApiError:
    return ApiError(422, "hunt:unknown", f"No hunt '{hunt_id}'.")


# The readable name of a ``needs_release`` segment. A test keeps it in step with the register.
RELEASE_NAMES = {"gaia_dr4": "Gaia DR4"}


def hunt_disabled(title: str, reason: str) -> ApiError:
    """``reason`` is the register's ``availability.reason`` code (A22.7.4). The detail words
    it, as a code is never shown raw (Q-477)."""
    why = "It is not available yet."
    try:
        code = codes.parse(reason)
    except codes.HuntCodeError:
        code = None  # a malformed reason still gives the 422, never a 500
    if code is not None and code.namespace == "needs_release":
        release = RELEASE_NAMES.get(code.parts[0], "a later data release")
        # A title that already names the release (Q-531) would say it twice.
        why = "Its data is not out yet." if release in title else f"It opens with {release}."
    return ApiError(422, "hunt:disabled", f"'{title}' cannot run. {why}")


def hunt_none() -> ApiError:
    return ApiError(422, "hunt:none", "Choose at least one hunt.")


def hunt_not_in_run(hunt_id: str, run_id: str) -> ApiError:
    return ApiError(404, "hunt_not_in_run", f"Run '{run_id}' has no hunt '{hunt_id}'.")


def row_not_found(row_id: str) -> ApiError:
    return ApiError(404, "row_not_found", f"No row '{row_id}'.")


def hunt_not_done(hunt_id: str) -> ApiError:
    return ApiError(409, "hunt_not_done", f"Hunt '{hunt_id}' is not done yet.")


def route_not_available(row_id: str) -> ApiError:
    return ApiError(404, "route_not_available", f"Row '{row_id}' has no submission route.")


def calibration_none(hunt_id: str) -> ApiError:
    """No table ships for the running version. The error is the A22.7.4 code and the detail its
    words in ``shared/hunt-codes.json`` (Q-534)."""
    code = codes.calibration(hunt_id, "none")
    return ApiError(404, code, codes.words(code))


def check_hunts(hunt_ids: Sequence[str]) -> None:
    """Raise 422 unless ``hunt_ids`` names at least one hunt and every one of them can run. An
    unknown id is reported before a disabled one (Q-531)."""
    if not hunt_ids:
        raise hunt_none()
    entries = {h["id"]: h for h in register()}
    for hunt_id in hunt_ids:
        if hunt_id not in entries:
            raise hunt_unknown(hunt_id)
    for hunt_id in hunt_ids:
        availability = entries[hunt_id]["availability"]
        if availability["state"] == "disabled":
            raise hunt_disabled(entries[hunt_id]["title"], availability["reason"])


def _json(body: Any) -> Response:
    return Response(
        content=json.dumps(body, sort_keys=True, separators=(",", ":")).encode(),
        media_type="application/json",
    )


def _calibration_ref(assets_dir: Path, hunt: dict[str, Any]) -> dict[str, str] | None:
    try:
        table = calibration.load_shipped(assets_dir, hunt["id"], hunt["version"])
    except (ContractViolation, ValueError, OSError):
        # A defective table hides its own reference only, never the whole register.
        log.error("bad calibration table for %s", hunt["id"], exc_info=True)
        return None
    if table is None:
        return None
    return {"id": table["calibration_id"], "measured_at": table["measured_at"]}


@router.get("/hunts")
def get_hunts(request: Request) -> Response:
    assets_dir = get_ctx(request).settings.assets_dir
    body = register()
    for hunt in body:
        hunt["calibration"] = _calibration_ref(assets_dir, hunt)
    check(body, SCHEMA)
    return _json(body)


@router.get("/hunts/{hunt_id}/calibration")
def get_calibration(hunt_id: str, request: Request) -> Response:
    entry = next((h for h in register() if h["id"] == hunt_id), None)
    if entry is None:
        raise hunt_unknown(hunt_id)
    assets_dir = get_ctx(request).settings.assets_dir
    table = calibration.load_shipped(assets_dir, entry["id"], entry["version"])
    if table is None:
        raise calibration_none(entry["id"])
    return _json(table)
