"""The ``hunt:`` refusal and ``missing`` codes (A22.7.4, issue #222): one builder per namespace
and a parser that reads a code back. No other module in ``core/hunts/`` writes a code by hand.
Codes are never shown raw (Q-477): their words are in ``shared/hunt-codes.json``.

Every segment is lowercase ``a-z``, digits and ``_``, as ``hunt-register.schema.json`` requires
(Q-531).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import cache
from typing import get_args

from app.contract.hunt_register_schema import HuntId
from app.core.card.validate import SCHEMAS_DIR

PREFIX = "hunt"
# Relies on the generated type being Annotated[Literal[...], Field];
# test_hunt_ids_are_the_register_ids fails if a regeneration changes that shape.
_ID_LITERAL = get_args(HuntId.__value__)[0]
HUNT_IDS: tuple[str, ...] = get_args(_ID_LITERAL)

NOT_COVERED_REASONS = ("no_sector", "south_of_ztf", "outside_footprint", "no_visit_pair")
CALIBRATION_STATES = ("none", "outside")
# ``<where>``: one square of a pixel hunt, or the whole patch of a catalogue hunt (Q-531).
WHERE = re.compile(r"square_[0-9]+|patch")

# Namespace -> the segments after it. A tuple lists the only values allowed, a pattern the form
# they take; None takes any well-formed segment, which the hunt that raises the code chooses.
NAMESPACES: dict[str, tuple[tuple[str, ...] | re.Pattern[str] | None, ...]] = {
    "not_covered": (WHERE, NOT_COVERED_REASONS),  # where, reason
    "needs_release": (None,),  # release
    "not_built": (),
    "archive": (None,),  # service
    "known_check": (None,),  # catalogue
    "calibration": (CALIBRATION_STATES,),
    "sample_limited": (None,),  # criterion
    "gate_not_passed": (),
}

_SEGMENT = re.compile(r"[a-z0-9_]+")


class HuntCodeError(ValueError):
    """An unknown hunt, namespace or suffix, or a code with the wrong shape."""


@dataclass(frozen=True)
class HuntCode:
    hunt_id: str
    namespace: str
    parts: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.hunt_id not in HUNT_IDS:
            raise HuntCodeError(f"unknown hunt {self.hunt_id!r}")
        allowed = NAMESPACES.get(self.namespace)
        if allowed is None:
            raise HuntCodeError(f"unknown namespace {self.namespace!r}")
        if len(self.parts) != len(allowed):
            raise HuntCodeError(
                f"{self.namespace!r} takes {len(allowed)} segment(s), got {len(self.parts)}"
            )
        for part, rule in zip(self.parts, allowed, strict=True):
            form = rule if isinstance(rule, re.Pattern) else _SEGMENT
            if not form.fullmatch(part):
                raise HuntCodeError(f"bad segment {part!r} for {self.namespace!r}")
            if isinstance(rule, tuple) and part not in rule:
                raise HuntCodeError(f"unknown suffix {part!r} for {self.namespace!r}")

    def __str__(self) -> str:
        return ":".join((PREFIX, self.hunt_id, self.namespace, *self.parts))


@cache
def _words() -> dict[str, str | None]:
    path = SCHEMAS_DIR.parent / "hunt-codes.json"
    table = json.loads(path.read_text(encoding="utf-8"))
    return {c["code"]: c["words"] for c in table["codes"]}


def words(code: str) -> str:
    """The words of ``code`` from ``shared/hunt-codes.json``, the only place they are written.
    Raises ``HuntCodeError`` when the file has no words for it (a ``null`` row)."""
    parsed = parse(code)
    pattern = ":".join((PREFIX, "<id>", parsed.namespace, *parsed.parts))
    found = _words().get(pattern)
    if found is None:
        raise HuntCodeError(f"no words for {pattern!r}")
    return found


def parse(code: str) -> HuntCode:
    """The parts of ``code``. Raises ``HuntCodeError`` when it is not a well-formed hunt code."""
    segments = code.split(":")
    if len(segments) < 3 or segments[0] != PREFIX:
        raise HuntCodeError(f"not a hunt code: {code!r}")
    return HuntCode(segments[1], segments[2], tuple(segments[3:]))


def _build(hunt_id: str, namespace: str, *parts: str) -> str:
    return str(HuntCode(hunt_id, namespace, parts))


def not_covered(hunt_id: str, where: str, reason: str) -> str:
    return _build(hunt_id, "not_covered", where, reason)


def needs_release(hunt_id: str, release: str) -> str:
    return _build(hunt_id, "needs_release", release)


def not_built(hunt_id: str) -> str:
    return _build(hunt_id, "not_built")


def archive(hunt_id: str, service: str) -> str:
    return _build(hunt_id, "archive", service)


def known_check(hunt_id: str, catalogue: str) -> str:
    return _build(hunt_id, "known_check", catalogue)


def calibration(hunt_id: str, state: str) -> str:
    return _build(hunt_id, "calibration", state)


def sample_limited(hunt_id: str, criterion: str) -> str:
    return _build(hunt_id, "sample_limited", criterion)


def gate_not_passed(hunt_id: str) -> str:
    return _build(hunt_id, "gate_not_passed")
