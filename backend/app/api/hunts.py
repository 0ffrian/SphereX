"""``GET /v1/hunts`` (A22.7.1, issue #221): the register of the Discovery hunts. Static data, no
network; the reply is checked against its schema before it is sent (Q-40).

The hunt errors of A22.7.1 (issue #222) are built here, in the ``{error, detail}`` body of the
scan routes. Only the register route exists so far; the routes that raise the others come with
the hunt engine."""

from __future__ import annotations

import json
from collections.abc import Sequence

from fastapi import APIRouter
from fastapi.responses import Response

from app.core.card.validate import check
from app.core.hunts import codes
from app.core.hunts.register import SCHEMA, register
from app.errors import ApiError

router = APIRouter(prefix="/v1", tags=["hunts"])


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


@router.get("/hunts")
def get_hunts() -> Response:
    body = register()
    check(body, SCHEMA)
    return Response(
        content=json.dumps(body, sort_keys=True, separators=(",", ":")).encode(),
        media_type="application/json",
    )
