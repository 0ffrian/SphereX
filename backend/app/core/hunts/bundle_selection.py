"""The bundle's selection.json and coverage.moc.fits (A22.7.5, A22.5; issue #247, Q-539).

One hunt of one run gives two files, byte for byte the same for the same inputs:

* ``selection.json``: every cut with its value, the exact ADQL with its TAP URL and release where
  one was given, the magnitude and signal-to-noise limits, the required quality flags, the input
  releases, the calibration id and whether a published selection function was applied.
* ``coverage.moc.fits``: the area searched, as a MOC.

This module writes what it is given. It computes no coverage from archives, reads no clock and
makes no network call. What is not known is null or empty and has its own line in ``missing``;
where no honest MOC can be written, none is, and ``missing`` says why.

The MOC (Q-497, A22.5 step 1): a pixel hunt (its coverage counts squares) searched the union of
its covered squares; a catalogue hunt searched the whole patch, so its MOC is the run's
``region`` box, not the padded squares that reach past it.
"""

from __future__ import annotations

import io
import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import astropy.units as u
from mocpy import MOC

from app.core.card.validate import check
from app.core.hunts import codes
from app.core.hunts.bundle_provenance import _is_synthetic
from app.core.hunts.runaways import config
from app.core.hunts.runaways.sample import Sample, box_corners

SELECTION_SCHEMA = "hunt-selection/1"
SELECTION_SCHEMA_FILE = "hunt-selection.schema.json"
SELECTION_FILE = "selection.json"
MOC_FILE = "coverage.moc.fits"

# ASSUMPTION (Q-539): the spec gives no depth. A depth-14 cell is about 13 arcsec across, small
# against a square (1.6 deg). Every cell an edge touches is included, so the MOC can reach past the
# box by up to one cell.
MOC_MAX_DEPTH = 14

# Which cut limits a magnitude, a signal-to-noise or a quality flag. An explicit table, never a
# guess from the name; a cut that is not here is listed in ``missing``.
# ASSUMPTION (Q-539): the classes of these keys (the fixture run's and the H8 config's).
CUT_KINDS: Mapping[str, str] = {
    "r_mag": "magnitude",
    "tmag": "magnitude",
    "parallax_over_error": "snr",
    "parallax_over_error_min": "snr",
    "ruwe_max": "quality",
    "n_epochs": "other",
    "abs_b_deg": "other",
    "w1_w2": "other",
    "motion_mas_yr": "other",
    "visits": "other",
    "excess": "other",
    "significance_min": "snr",
    "runaway_2d_km_s_above": "other",
    "runaway_3d_km_s_above": "other",
    "upper_ms_abs_g_below": "other",
    "upper_ms_bp_rp_below": "other",
    "fast_robust_sigmas_above": "other",
    "fast_min_stars": "other",
    "monte_carlo_draws": "other",
    "r0_kpc": "other",
    "theta0_km_s": "other",
    "sun_u_km_s": "other",
    "sun_v_km_s": "other",
    "sun_w_km_s": "other",
}
# The operator of each H8 speed and selection threshold (``config.selection_cuts()``, which holds
# names and values only). ``eq`` is a fixed value of the method, not a limit.
_SELECTION_OPS: Mapping[str, str] = {
    "runaway_2d_km_s_above": "gt",
    "runaway_3d_km_s_above": "gt",
    "significance_min": "gte",
    "upper_ms_abs_g_below": "lt",
    "upper_ms_bp_rp_below": "lt",
    "fast_robust_sigmas_above": "gt",
    "fast_min_stars": "gte",
    "monte_carlo_draws": "eq",
    "r0_kpc": "eq",
    "theta0_km_s": "eq",
    "sun_u_km_s": "eq",
    "sun_v_km_s": "eq",
    "sun_w_km_s": "eq",
}
# A run record's cut and a sample's cut are the same cut when the names match with these endings.
_SAMPLE_ENDINGS = ("", "_min", "_max")
# Which side of the value an operator bounds: a run record's words and the signs in an ADQL clause.
_BOUNDS: Mapping[str, str] = {
    "gt": "lower",
    "gte": "lower",
    ">": "lower",
    ">=": "lower",
    "lt": "upper",
    "lte": "upper",
    "<": "upper",
    "<=": "upper",
}
# The hunts that work square by square (A22.9); their coverage must count the squares.
_PIXEL_HUNTS = ("asteroids", "ir_excess", "active_asteroids", "slow_movers")
# The sample_limited criteria that leave a sample incomplete; any other one is a stated limit on an
# area that was searched.
_INCOMPLETE_SAMPLE = (config.ROW_LIMIT_CRITERION, config.COUNT_MISMATCH_CRITERION)

Polygon = tuple[tuple[float, float], ...]  # (ra, dec) in degrees, ICRS


class BundleSelectionError(ValueError):
    """Inputs that do not belong together, or that hold a value no file may carry."""


# ---------------------------------------------------------------------------------- inputs


def _dumps(obj: Any, **kw: Any) -> str:
    try:
        return json.dumps(obj, allow_nan=False, **kw)
    except ValueError as exc:
        raise BundleSelectionError(f"a value is not finite: {exc}") from exc


def _hunt(run: Mapping[str, Any], hunt_id: str, sample: Sample | None) -> Mapping[str, Any]:
    """The run's entry for ``hunt_id``, after the checks every public function needs."""
    _dumps(run)
    check(run, "run.schema.json")
    entry = next((h for h in run.get("hunts") or [] if h["id"] == hunt_id), None)
    if entry is None:
        raise BundleSelectionError(f"hunt {hunt_id!r} is not in run {run['run_id']}")
    if sample is not None:
        if hunt_id != config.HUNT_ID:
            raise BundleSelectionError(f"a Sample is for {config.HUNT_ID!r}, not {hunt_id!r}")
        if sample.region != run["region"]:
            raise BundleSelectionError("the Sample is for another region than the run")
        if sample.hunt_version != entry["version"]:
            raise BundleSelectionError("the Sample is for another hunt version than the run")
        # The selection thresholds are read from the current config, so they must be its version.
        if sample.hunt_version != config.VERSION:
            raise BundleSelectionError("the Sample is for a hunt version this code no longer holds")
    return entry  # type: ignore[no-any-return]


def _all_codes(entry: Mapping[str, Any], sample: Sample | None) -> set[str]:
    found = set(entry["missing"])
    found.update(part["code"] for part in entry["coverage"]["not_covered"])
    if sample is not None:
        found.update(sample.missing)
    return found


# ---------------------------------------------------------------------------------- the area


def _box(box: Mapping[str, float]) -> Polygon:
    return box_corners(box["ra"], box["dec"], box["width_deg"], box["height_deg"])


def _gap(run: Mapping[str, Any], entry: Mapping[str, Any], sample: Sample | None) -> str | None:
    """Why no honest MOC can be written whatever the geometry, or None."""
    if entry["state"] != "done":
        return f"the hunt's state is {entry['state']}, not done"
    for code in sorted(_all_codes(entry, sample)):
        parsed = codes.parse(code)
        if parsed.namespace == "not_covered" and parsed.parts[0] == "patch":
            return f"part of the patch was not covered and its shape is not known ({code})"
        if parsed.namespace == "archive":
            return f"a service failed, so what was searched is not known ({code})"
        if parsed.namespace == "sample_limited" and parsed.parts[0] in _INCOMPLETE_SAMPLE:
            return f"the sample is incomplete ({code})"
    if sample is not None and sample.missing:
        return f"the sample is incomplete ({', '.join(sorted(sample.missing))})"
    return None


def _pixel_polygons(
    run: Mapping[str, Any], entry: Mapping[str, Any]
) -> tuple[list[Polygon], str | None]:
    coverage = entry["coverage"]
    squares = {s["index"]: s for s in run["squares"]}
    uncovered: set[int] = set()
    for part in coverage["not_covered"]:
        where = codes.parse(part["code"]).parts[0]  # "patch" never reaches here (_gap)
        uncovered.add(part.get("square", int(where.removeprefix("square_"))))
    for code in entry["missing"]:
        parsed = codes.parse(code)
        if parsed.namespace == "not_covered":
            uncovered.add(int(parsed.parts[0].removeprefix("square_")))
    if not uncovered <= squares.keys():
        return [], f"not covered squares {sorted(uncovered - squares.keys())} are not in the run"
    total, covered = coverage["squares_total"], coverage.get("squares_covered")
    if total != len(run["squares"]) or len(squares) != len(run["squares"]):
        return [], f"the coverage counts {total} squares, the run has {len(run['squares'])}"
    if covered != total - len(uncovered):
        return [], (
            f"the coverage counts {covered} squares covered, but {len(uncovered)} of {total}"
            " are listed as not covered"
        )
    # ASSUMPTION (Q-539): only asteroids (H4) works the run's own squares, so only there does a
    # square the run did not finish mean the hunt did not search it.
    if entry["id"] == "asteroids":
        unfinished = sorted(
            i for i, s in squares.items() if s["state"] != "done" and i not in uncovered
        )
        if unfinished:
            return [], f"squares {unfinished} were not finished and are not listed as not covered"
    polygons = [_box(squares[i]["box"]) for i in sorted(squares) if i not in uncovered]
    return polygons, None if polygons else "no square was covered"


def searched_polygons(
    run: Mapping[str, Any], hunt_id: str, *, sample: Sample | None = None
) -> tuple[list[Polygon], str | None]:
    """The polygons the hunt searched, or ``([], reason)`` when no honest MOC can be written."""
    entry = _hunt(run, hunt_id, sample)
    reason = _gap(run, entry, sample)
    if reason:
        return [], reason
    if "squares_total" in entry["coverage"]:
        return _pixel_polygons(run, entry)
    if hunt_id in _PIXEL_HUNTS:
        return [], "the coverage of this pixel hunt does not count its squares"
    if entry["coverage"]["not_covered"]:
        return [], "part of the patch was not covered and the hunt counts no squares"
    region = _box(run["region"])
    if sample is not None and sample.corners != region:
        raise BundleSelectionError("the Sample's corners are not the corners of its region")
    return [region], None


def write_moc_bytes(polygons: Sequence[Polygon]) -> bytes:
    """The union of the polygons as a FITS MOC (no timestamp in it). An empty list raises."""
    if not polygons:
        raise BundleSelectionError("no polygon: an empty MOC would read as nothing searched")
    mocs = [
        MOC.from_polygon(
            [ra for ra, _ in polygon] * u.deg,
            [dec for _, dec in polygon] * u.deg,
            max_depth=MOC_MAX_DEPTH,
        )
        for polygon in polygons
    ]
    union = mocs[0].union(*mocs[1:]) if len(mocs) > 1 else mocs[0]
    out = io.BytesIO()
    union.serialize(format="fits").writeto(out)
    return out.getvalue()


# ---------------------------------------------------------------------------------- the cuts


def _formula(name: str, op: str | None, value: Any, adql: str | None) -> str:
    """The rule a ``derived`` cut applies to measured values."""
    if adql:
        return adql
    return f"{name} {op} {_dumps(value)}" if op else f"{name} {_dumps(value)}"


def _cut(
    name: str,
    op: str | None,
    value: Any,
    source: str,
    *,
    adql: str | None = None,
    tap_url: str | None = None,
    release: str | None = None,
) -> dict[str, Any]:
    return {
        "name": name,
        "op": op,
        "value": value,
        "adql": adql or None,
        "tap_url": tap_url or None,
        "release": release or None,
        "tag": "derived",
        "formula": _formula(name, op, value, adql),
        "source": source,
    }


def _same_bound(op: str, adql: str) -> bool:
    """Whether a run record's operator bounds the same side as the sample's ADQL clause. An
    operator that bounds no side (``eq``, ``between``) cannot be shown to be the same cut."""
    sign = re.search(r"<>|<=|>=|<|>|=", adql)
    bound = _BOUNDS.get(op)
    return bound is not None and sign is not None and _BOUNDS.get(sign.group()) == bound


def _cuts(
    entry: Mapping[str, Any], sample: Sample | None, synthetic: bool, sent: bool
) -> list[dict[str, Any]]:
    """The sample's cuts and, with them, the speed and selection thresholds, then the run record's
    cuts the sample does not hold. ``sent`` is whether a query of the sample is known to have been
    sent."""
    prefix = "synthetic fixture: " if synthetic else ""
    from_sample: dict[str, dict[str, Any]] = {}
    if sample is not None:
        kind = "query" if sent else "definition"
        source = f"{prefix}H8 sample {kind} ({config.HUNT_ID} {sample.hunt_version})"
        from_sample = {
            c["name"]: _cut(
                c["name"],
                None,
                c["value"],
                source,
                adql=c["adql"],
                tap_url=sample.tap_url,
                release=sample.release,
            )
            for c in sample.cuts
        }
    out = list(from_sample.values())
    if sample is not None:
        source = f"{prefix}H8 selection thresholds ({config.HUNT_ID} {sample.hunt_version})"
        out += [
            _cut(c["name"], _SELECTION_OPS[c["name"]], c["value"], source)
            for c in config.selection_cuts()
        ]
    source = f"{prefix}run record selection (hunt {entry['id']} {entry['version']})"
    for cut in entry["selection"]:
        key = cut["key"]
        matches = [from_sample[key + e] for e in _SAMPLE_ENDINGS if key + e in from_sample]
        if not matches:
            out.append(_cut(key, cut["op"], cut["value"], source))
        elif any(m["value"] != cut["value"] for m in matches):
            raise BundleSelectionError(
                f"cut {key!r}: the run record and the sample have different values"
            )
        elif not all(_same_bound(cut["op"], m["adql"] or "") for m in matches):
            raise BundleSelectionError(
                f"cut {key!r}: the run record and the sample bound different sides"
            )
    return out


def _queries(sample: Sample | None) -> list[dict[str, Any]]:
    """The queries known to have been sent. A ``Sample`` keeps the count query's ADQL and table but
    not its URL or time."""
    if sample is None:
        return []
    out: list[dict[str, Any]] = []
    if sample.count_adql:
        out.append(
            {
                "kind": "count",
                "adql": sample.count_adql,
                "tap_url": None,
                "table": sample.count_table,
                "fetched_at": None,
            }
        )
    if sample.sample_adql:
        out.append(
            {
                "kind": "sample",
                "adql": sample.sample_adql,
                "tap_url": sample.tap_url,
                "table": sample.table,
                "fetched_at": sample.fetched_at,
            }
        )
    return out


# ---------------------------------------------------------------------------------- selection.json


def build_selection(
    run: Mapping[str, Any],
    register: Sequence[Mapping[str, Any]],
    hunt_id: str,
    *,
    sample: Sample | None = None,
    published_selection_function: str | None = None,
    moc_gap: str | None,
) -> dict[str, Any]:
    """selection.json of one hunt. ``moc_gap`` is why no MOC is written beside it (the second value
    of :func:`searched_polygons`), or None when one is. ``published_selection_function`` names
    the published selection function that was applied; None means that none was."""
    entry = _hunt(run, hunt_id, sample)
    registered = next((h for h in register if h["id"] == hunt_id), None)
    if registered is None:
        raise BundleSelectionError(f"hunt {hunt_id!r} is not in the register")
    synthetic = _is_synthetic(run, registered)
    releases = sorted({str(r) for r in registered["releases"]})
    queries = _queries(sample)
    cuts = _cuts(entry, sample, synthetic, bool(queries))
    kinds = {c["name"]: CUT_KINDS.get(c["name"]) for c in cuts}
    magnitude = sorted(n for n, k in kinds.items() if k == "magnitude")
    snr = sorted(n for n, k in kinds.items() if k == "snr")
    flags = sorted(n for n, k in kinds.items() if k == "quality") if sample is not None else None
    expected = sample.expected_count if sample is not None else None
    pending = dict(sample.pending_decisions) if sample is not None else {}
    calibration = entry["calibration_id"]
    coverage = entry["coverage"]

    gaps: list[str] = []
    if not releases:
        gaps.append("no input release is recorded")
    if not cuts:
        gaps.append("no cut is recorded")
    # The selection thresholds are applied after the query, so they have no ADQL, URL or release.
    local = {c["name"] for c in config.selection_cuts()} if sample is not None else set()
    if local:
        gaps.append(
            "no ADQL, TAP URL or release for the H8 selection thresholds, which are applied after"
            f" the query and not sent to the archive: {', '.join(sorted(local))}"
        )
    for cut in cuts:
        name = cut["name"]
        if kinds[name] is None:
            gaps.append(
                f"cut {name} is not classified, so it is in no limit or quality-flag list here"
            )
        if name in local:
            continue
        if cut["op"] is None and cut["adql"] is None:
            gaps.append(f"no operator and no ADQL was given for cut {name}")
        for field, label in (("adql", "ADQL"), ("tap_url", "TAP URL"), ("release", "release")):
            if cut[field] is None:
                gaps.append(f"no {label} was given for cut {name}")
    if not queries:
        gaps.append("no query was given")
    for query in queries:
        for field, label in (("tap_url", "TAP URL"), ("table", "table"), ("fetched_at", "time")):
            if query[field] is None:
                gaps.append(f"no {label} was given for the {query['kind']} query")
    if expected is None:
        gaps.append("no expected count was given")
    if not magnitude:
        gaps.append("no magnitude limit is among the cuts")
    if not snr:
        gaps.append("no signal-to-noise limit is among the cuts")
    if flags is None:
        gaps.append("the required quality flags were not given")
    if calibration is None:
        gaps.append("no calibration id was given")
    if sample is None:
        gaps.append("no record of pending decisions was given")

    missing = [f"{SELECTION_FILE}: {g}" for g in gaps]
    if moc_gap:
        missing.append(f"{MOC_FILE}: {moc_gap}")
    hunt_codes = set(entry["missing"]) | set(sample.missing if sample is not None else ())

    doc = {
        "schema": SELECTION_SCHEMA,
        "run_id": run["run_id"],
        "hunt": hunt_id,
        "hunt_version": entry["version"],
        "state": entry["state"],
        "synthetic": synthetic,
        "region": dict(run["region"]),
        "input_releases": releases,
        "cuts": cuts,
        "queries": queries,
        "expected_count": expected,
        "magnitude_limits": magnitude,
        "snr_limits": snr,
        "required_quality_flags": flags,
        "calibration_id": calibration,
        "published_selection_function": {
            "applied": published_selection_function is not None,
            "name": published_selection_function,
        },
        "coverage": {
            "moc": None if moc_gap else MOC_FILE,
            "max_depth": MOC_MAX_DEPTH,
            "squares_covered": coverage.get("squares_covered"),
            "squares_total": coverage.get("squares_total"),
            "not_covered": sorted(
                (dict(p) for p in coverage["not_covered"]),
                key=lambda p: (p.get("square", -1), p["code"]),
            ),
        },
        "pending_decisions": pending,
        "missing": sorted(hunt_codes) + sorted(set(missing)),
    }
    _dumps(doc)
    check(doc, SELECTION_SCHEMA_FILE)
    return doc


# ---------------------------------------------------------------------------------- public


def build_selection_files(
    run: Mapping[str, Any],
    register: Sequence[Mapping[str, Any]],
    hunt_id: str,
    *,
    sample: Sample | None = None,
    published_selection_function: str | None = None,
) -> dict[str, bytes]:
    """``selection.json`` and, where one can honestly be written, ``coverage.moc.fits``."""
    polygons, moc_gap = searched_polygons(run, hunt_id, sample=sample)
    doc = build_selection(
        run,
        register,
        hunt_id,
        sample=sample,
        published_selection_function=published_selection_function,
        moc_gap=moc_gap,
    )
    text = _dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    files = {SELECTION_FILE: text.encode("utf-8")}
    if polygons:
        files[MOC_FILE] = write_moc_bytes(polygons)
    return files


def write_selection_files(
    run: Mapping[str, Any],
    register: Sequence[Mapping[str, Any]],
    hunt_id: str,
    out_dir: Path,
    *,
    sample: Sample | None = None,
    published_selection_function: str | None = None,
) -> list[Path]:
    """Write the files into ``out_dir`` (``<hunt>/bundle/``, created if absent) and return their
    paths. A MOC left there by an earlier call is removed when this one writes none."""
    files = build_selection_files(
        run,
        register,
        hunt_id,
        sample=sample,
        published_selection_function=published_selection_function,
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    if MOC_FILE not in files:
        (out_dir / MOC_FILE).unlink(missing_ok=True)
    paths = []
    for name, data in files.items():
        path = out_dir / name
        path.write_bytes(data)
        paths.append(path)
    return paths
