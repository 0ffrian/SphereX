"""H8 step 4 (A22.9.8, "Two classes, kept apart"; R-43; issue #229): runaway candidates and fast
stars.

A runaway **candidate** is an upper-main-sequence star whose peculiar speed is above the limit (2D
without a radial velocity, 3D with one) **and** is significant (speed / error). A **fast star** is
any other star whose 2D peculiar speed stands far above the patch's own spread; most are ordinary
halo stars. Neither is a finding: the trace-back and the controls come later (HN-6).

A refused sample gives a refused selection, never an empty one that reads as "no runaways".
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterable
from dataclasses import asdict, dataclass, replace
from typing import Any

import numpy as np

from app.core.hunts.runaways import config
from app.core.hunts.runaways.sample import Sample, SampleStar
from app.core.hunts.runaways.speed import StarSpeed, star_speed

KIND_CANDIDATE = "runaway_candidate"
KIND_FAST = "fast_star"
NEEDS_SPECTROSCOPY = "needs spectroscopy"

STATE_SELECTED = "selected"
STATE_REFUSED = "refused"

FAST_TOO_FEW = "too_few_stars"
FAST_NO_SPREAD = "zero_mad"
FAST_REFUSED = "sample_refused"

# Tags (A22.8.1, Q-521): what rests on the Galaxy model or on 1/parallax is ``model_dependent``.
_MODEL = "model_dependent"
FIELD_TAGS: dict[str, str] = {
    "ra": "measured",
    "dec": "measured",
    "ref_epoch": "measured",
    "parallax_mas": "measured",
    "parallax_error_used_mas": "measured",
    "parallax_corrected_mas": _MODEL,
    "pmra_mas_yr": "measured",
    "pmra_error_mas_yr": "measured",
    "pmdec_mas_yr": "measured",
    "pmdec_error_mas_yr": "measured",
    "ruwe": "measured",
    "g_mag": "measured",
    "bp_rp": "measured",
    "rv_km_s": "measured",
    "rv_error_km_s": "measured",
    "flags": "derived",
    "kind": _MODEL,
    "basis": "derived",
    "abs_g_mag": _MODEL,
    "distance_kpc": _MODEL,
    "distance_lo_kpc": _MODEL,
    "distance_hi_kpc": _MODEL,
    "tangential_km_s": _MODEL,
    "tangential_error_km_s": _MODEL,
    "peculiar_2d_km_s": _MODEL,
    "peculiar_2d_error_km_s": _MODEL,
    "significance_2d": _MODEL,
    "peculiar_3d_km_s": _MODEL,
    "peculiar_3d_error_km_s": _MODEL,
    "significance_3d": _MODEL,
}

_GALAXY = (
    "distance = 1/parallax (zero-point corrected, or published when the star is flagged "
    "zero_point_not_applied); flat Galactic rotation curve and solar motion of Reid et al. 2019 "
    "fit A5; Sun in the plane"
)
_SPEED = f"{_GALAXY}; error = standard deviation of {config.MC_DRAWS} draws, no correlations"
# ``model_dependent`` needs an assumption and ``derived`` a formula.
FIELD_NOTES: dict[str, str] = {
    "parallax_corrected_mas": "parallax zero-point model of Lindegren et al. 2021",
    "flags": "rules applied to the measured values",
    "basis": "3d when a radial velocity and its error exist, else 2d; the speed the candidate "
    "test uses (fast stars are always picked on 2d)",
    "kind": f"upper main sequence without an extinction correction; {_SPEED}",
    "abs_g_mag": "G + 5 log10(parallax in mas) - 10; no extinction correction",
    "distance_kpc": "1/parallax",
    "distance_lo_kpc": "16th percentile of 1/drawn parallax",
    "distance_hi_kpc": "84th percentile of 1/drawn parallax",
    "tangential_km_s": (
        f"{config.KM_S_PER_AU_YR} * proper motion / parallax; distance = 1/parallax"
    ),
    "tangential_error_km_s": _SPEED,
    "peculiar_2d_km_s": _GALAXY,
    "peculiar_2d_error_km_s": _SPEED,
    "significance_2d": _SPEED,
    "peculiar_3d_km_s": _GALAXY,
    "peculiar_3d_error_km_s": _SPEED,
    "significance_3d": _SPEED,
    "fast_threshold_km_s": (
        f"median + {config.FAST_ROBUST_SIGMAS} * {config.MAD_TO_SIGMA} * median absolute "
        f"deviation of the patch's 2D peculiar speeds; {_GALAXY}"
    ),
}

WARNINGS: tuple[str, ...] = (
    "The excess-noise cut removes most bright stars.",
    "The parallax cut removes distant OB stars.",
    "Blue horizontal-branch halo stars can pass as runaway candidates.",
    "No extinction correction: a reddened young star can be left out.",
    "Radial velocities of hot stars are not vetted.",
    "The flat rotation curve is unreliable near the Galactic centre.",
    "Speeds are biased upward when their significance is low.",
    "A noisy radial velocity can drop a star that passes the 2D cuts: with one, only 3D is cut.",
    "Bright blue stars have no widened parallax error, so their significance may be too high.",
)


@dataclass(frozen=True)
class Row:
    kind: str
    source_id: str
    ra: float
    dec: float
    ref_epoch: float
    parallax_mas: float | None
    parallax_error_used_mas: float | None
    parallax_corrected_mas: float | None
    pmra_mas_yr: float | None
    pmra_error_mas_yr: float | None
    pmdec_mas_yr: float | None
    pmdec_error_mas_yr: float | None
    ruwe: float | None
    g_mag: float | None
    bp_rp: float | None
    rv_km_s: float | None
    rv_error_km_s: float | None
    flags: tuple[str, ...]
    basis: str  # "2d" or "3d": the speed the candidate test uses
    needs: str | None  # ``NEEDS_SPECTROSCOPY`` on every 2D row
    abs_g_mag: float | None
    distance_kpc: float
    distance_lo_kpc: float
    distance_hi_kpc: float
    tangential_km_s: float
    tangential_error_km_s: float
    peculiar_2d_km_s: float
    peculiar_2d_error_km_s: float
    significance_2d: float
    peculiar_3d_km_s: float | None
    peculiar_3d_error_km_s: float | None
    significance_3d: float | None

    def to_dict(self) -> dict[str, Any]:
        """Every value with its tag (A22.8.1)."""
        out: dict[str, Any] = {"source_id": self.source_id, "needs": self.needs}
        for name, tag in FIELD_TAGS.items():
            value = getattr(self, name)
            out[name] = {"value": list(value) if name == "flags" else value, "tag": tag}
        return out


@dataclass(frozen=True)
class Selection:
    hunt_version: str
    seed: int
    state: str  # ``selected`` or ``refused``
    release: str
    region: dict[str, float]
    missing: tuple[str, ...]  # hunt codes of the sample (A22.7.4)
    count_matches: bool | None
    sample_cuts: tuple[dict[str, Any], ...]
    pending_decisions: dict[str, str]
    selection_cuts: tuple[dict[str, Any], ...]
    n_stars: int
    n_with_speed: int
    no_speed: dict[str, int]  # reason -> stars without a speed
    n_without_colour: int  # with a speed but no G or BP-RP: cannot be a candidate
    n_passed_2d_failed_3d: int  # upper main sequence, passes the 2D cuts, fails the 3D ones
    fast_threshold_km_s: float | None  # ``model_dependent``, as the speeds it comes from
    fast_unavailable: str | None  # why there is no fast list
    candidates: tuple[Row, ...]
    fast_stars: tuple[Row, ...]
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        out = {k: v for k, v in self.__dict__.items() if k not in ("candidates", "fast_stars")}
        for key in ("missing", "sample_cuts", "selection_cuts", "warnings"):
            out[key] = list(out[key])
        out["fast_threshold_km_s"] = {"value": self.fast_threshold_km_s, "tag": _MODEL}
        out["field_tags"] = FIELD_TAGS
        out["field_notes"] = FIELD_NOTES
        out["candidates"] = [r.to_dict() for r in self.candidates]
        out["fast_stars"] = [r.to_dict() for r in self.fast_stars]
        return out

    def to_json(self) -> str:
        """Same sample and seed, same bytes (A22.4.1)."""
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"), allow_nan=False)


def absolute_g(g_mag: float | None, parallax_mas: float) -> float | None:
    if g_mag is None or not math.isfinite(g_mag):
        return None
    return g_mag + 5.0 * math.log10(parallax_mas) - 10.0


def is_upper_main_sequence(abs_g: float | None, bp_rp: float | None) -> bool:
    """Unknown magnitude or colour is not upper main sequence."""
    if abs_g is None or bp_rp is None:
        return False
    return abs_g < config.UPPER_MS_ABS_G_MAX and bp_rp < config.UPPER_MS_BP_RP_MAX


def passes_runaway_cuts(speed_km_s: float, error_km_s: float, basis: str) -> bool:
    """Speed strictly above the limit for the basis, and significance at or above the minimum."""
    limit = config.RUNAWAY_3D_KM_S if basis == "3d" else config.RUNAWAY_2D_KM_S
    return speed_km_s > limit and speed_km_s / error_km_s >= config.SIGNIFICANCE_MIN


def fast_threshold(speeds_2d: Iterable[float]) -> tuple[float | None, str | None]:
    """``(threshold, None)``, or ``(None, reason)`` when the patch cannot give one."""
    v = np.array(list(speeds_2d), dtype=np.float64)
    if v.size < config.FAST_MIN_STARS:
        return None, FAST_TOO_FEW
    median = float(np.median(v))
    mad = float(np.median(np.abs(v - median)))
    if mad == 0.0:
        return None, FAST_NO_SPREAD
    return median + config.FAST_ROBUST_SIGMAS * config.MAD_TO_SIGMA * mad, None


def _row(kind: str, star: SampleStar, speed: StarSpeed) -> Row:
    basis = "2d" if speed.peculiar_3d_km_s is None else "3d"
    # A speed exists, so one of the two parallaxes does.
    parallax = (
        star.parallax_corrected_mas
        if star.parallax_corrected_mas is not None
        else star.parallax_mas
    )
    assert parallax is not None
    sig_3d = None
    if speed.peculiar_3d_km_s is not None and speed.peculiar_3d_error_km_s is not None:
        sig_3d = speed.peculiar_3d_km_s / speed.peculiar_3d_error_km_s
    copied = (
        "source_id",
        "ra",
        "dec",
        "ref_epoch",
        "parallax_mas",
        "parallax_error_used_mas",
        "parallax_corrected_mas",
        "pmra_mas_yr",
        "pmra_error_mas_yr",
        "pmdec_mas_yr",
        "pmdec_error_mas_yr",
        "ruwe",
        "g_mag",
        "bp_rp",
        "rv_km_s",
        "rv_error_km_s",
        "flags",
    )
    return Row(
        kind=kind,
        basis=basis,
        needs=NEEDS_SPECTROSCOPY if basis == "2d" else None,
        abs_g_mag=absolute_g(star.g_mag, parallax),
        significance_2d=speed.peculiar_2d_km_s / speed.peculiar_2d_error_km_s,
        significance_3d=sig_3d,
        **{name: getattr(star, name) for name in copied},
        **asdict(speed),
    )


def select_runaways(sample: Sample, seed: int) -> Selection:
    """The two lists for a sample. ``seed`` is the run's seed (A22.4.1)."""
    if seed < 0:
        raise ValueError("the seed must not be negative")
    refused = not sample.stars and bool(sample.missing)
    no_speed: dict[str, int] = {}
    moving: list[tuple[SampleStar, StarSpeed]] = []
    for star in sorted(sample.stars, key=lambda s: (s.ra, int(s.source_id))):
        speed = star_speed(star, seed)
        if isinstance(speed, str):
            no_speed[speed] = no_speed.get(speed, 0) + 1
        else:
            moving.append((star, speed))

    threshold, unavailable = fast_threshold(s.peculiar_2d_km_s for _, s in moving)
    if refused:
        unavailable = FAST_REFUSED

    candidates: list[Row] = []
    fast: list[Row] = []
    without_colour = 0
    passed_2d_failed_3d = 0
    for star, speed in moving:
        row = _row(KIND_CANDIDATE, star, speed)
        if row.abs_g_mag is None or row.bp_rp is None:
            without_colour += 1
        if row.basis == "3d":
            assert speed.peculiar_3d_km_s is not None and speed.peculiar_3d_error_km_s is not None
            value, error = speed.peculiar_3d_km_s, speed.peculiar_3d_error_km_s
        else:
            value, error = speed.peculiar_2d_km_s, speed.peculiar_2d_error_km_s
        upper = is_upper_main_sequence(row.abs_g_mag, row.bp_rp)
        passes = passes_runaway_cuts(value, error, row.basis)
        if (
            upper
            and not passes
            and row.basis == "3d"
            and passes_runaway_cuts(speed.peculiar_2d_km_s, speed.peculiar_2d_error_km_s, "2d")
        ):
            passed_2d_failed_3d += 1
        if upper and passes:
            candidates.append(row)
        elif threshold is not None and speed.peculiar_2d_km_s > threshold:
            fast.append(replace(row, kind=KIND_FAST))

    return Selection(
        hunt_version=config.VERSION,
        seed=seed,
        state=STATE_REFUSED if refused else STATE_SELECTED,
        release=sample.release,
        region=sample.region,
        missing=sample.missing,
        count_matches=sample.count_matches,
        sample_cuts=sample.cuts,
        pending_decisions=sample.pending_decisions,
        selection_cuts=config.selection_cuts(),
        n_stars=len(sample.stars),
        n_with_speed=len(moving),
        no_speed=no_speed,
        n_without_colour=without_colour,
        n_passed_2d_failed_3d=passed_2d_failed_3d,
        fast_threshold_km_s=threshold,
        fast_unavailable=unavailable,
        candidates=tuple(candidates),
        fast_stars=tuple(fast),
        warnings=WARNINGS,
    )
