"""The two tables of a hunt's export bundle: ``rows.vot`` and ``rows.ecsv`` (A22.7.5, issue #227).

One table per hunt: a line per row (candidates, recoveries, measurements, ruled out with the
reason, unsure, unchecked), a column per evidence key, and the catalogue matches. Every column
carries its provenance tag (A22.8.1): in the VOTable as the FIELD's DESCRIPTION and as a GROUP
holding a FIELDref and ``PARAM name="provenance"`` (a FIELD allows no INFO and no custom
attributes, so the tag is never in the UCD), and in the ECSV column ``meta``.

Same rows in, same bytes out: no timestamp (the row's own ``fetched_at`` is data, not a write
time), rows in the caller's order, columns in a fixed order, astropy's own version stamp (pinned).
A row that breaks the schema, or a column whose rows disagree on tag, unit or type, is refused
with :class:`BundleTableError`; nothing is repaired or guessed.
"""

from __future__ import annotations

import io
import re
import warnings
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
from astropy import units as u
from astropy.io import votable
from astropy.io.votable import tree
from astropy.table import MaskedColumn, Table

from app.core.card.validate import check

ROW_SCHEMA = "hunt-row.schema.json"
TAGS = ("measured", "derived", "model_dependent")  # HuntTag: nothing in a hunt is artistic

# [verify] UCD list (A22.7.5 asks for it to be checked). Only keys whose UCD is in the IVOA
# UCD1+ list that astropy ships (checked by a test) are mapped; an unmapped key gets no UCD
# rather than a guessed one. The evidence keys come from the synthetic fixtures; a real hunt
# adds its keys here when its sheet fixes them.
UCD_BY_KEY: dict[str, str] = {
    "period_d": "time.period",
    "motion_mas_yr": "pos.pm",
    "pm_mas_yr": "pos.pm",
    "motion_arcsec_h": "pos.pm",
    "parallax_mas": "pos.parallax",
    "speed_km_s": "phys.veloc",
    "spectral_type": "src.spType",
    "class": "src.class",
    "type": "src.class",
    "w1_w2": "phot.color",
    "flux_22um": "phot.flux.density",
    "visits": "meta.number",
}

# ASSUMPTION: the row schema gives no tag for these row-level fields, so each is tagged as
# A22.8.1 says for its kind: positions and epochs are the survey's own astrometry (measured);
# names, statuses and cross-identifications are bookkeeping the hunt derives.
_BOOKKEEPING = "assigned by the hunt from the row's checks and matches (A22.7.3)"
_FIXED: tuple[tuple[str, str, str | None, str | None, str, str], ...] = (
    # name, tag, method, unit, ucd, description
    ("row_id", "derived", _BOOKKEEPING, None, "meta.id;meta.main", "Row id"),
    ("hunt", "derived", _BOOKKEEPING, None, "meta.id", "Hunt id"),
    ("hunt_version", "derived", _BOOKKEEPING, None, "meta.version", "Hunt version"),
    ("status", "derived", _BOOKKEEPING, None, "meta.code.status", "Row status"),
    ("title", "derived", _BOOKKEEPING, None, "meta.title", "Row title"),
    ("ra", "measured", None, "deg", "pos.eq.ra;meta.main", "Right ascension"),
    ("dec", "measured", None, "deg", "pos.eq.dec;meta.main", "Declination"),
    ("epoch", "measured", None, None, "time.epoch", "Epoch of the position"),
    ("squares", "derived", _BOOKKEEPING, None, "meta.id", "Patch squares holding the row"),
)
_FIXED_NAMES = {f[0] for f in _FIXED}
_RESERVED = _FIXED_NAMES | {"failed_checks", "ruled_out_reason"}
_REASON_METHOD = "the failed checks of the row, as labelled by the hunt (A22.5 step 5)"
# R-20 (A22.8.1): H4's known-object match keeps `model_dependent` because it uses orbit positions.
_MATCH_ASSUMPTION = "the known-object position is predicted from an orbit, not measured (R-20)"
_ID_METHOD = "identifier from the named catalogue, cross-matched by position (A22.5)"


class BundleTableError(ValueError):
    """The rows cannot be written as one honest table. Never repaired."""


class _Col:
    """One output column, filled row by row."""

    def __init__(
        self,
        name: str,
        tag: str,
        *,
        description: str,
        unit: str | None = None,
        ucd: str | None = None,
        method: str | None = None,
        assumption: str | None = None,
    ) -> None:
        self.name, self.tag, self.description = name, tag, description
        self.unit, self.ucd, self.method, self.assumption = unit, ucd, method, assumption
        self.values: list[Any] = []

    def meta(self) -> dict[str, str]:
        meta = {"provenance": self.tag}
        for k in ("method", "assumption"):
            if v := getattr(self, k):
                meta[k] = v
        if self.unit_as_given:
            meta["unit_as_given"] = self.unit_as_given
        return meta

    unit_as_given: str | None = None


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def _vo_unit(unit: str | None) -> tuple[u.UnitBase | None, str | None]:
    """The unit as astropy knows it, or None with the text kept: "fraction" and "x" are not
    VOUnits, and a unit that is not one is never written as one."""
    if not unit:
        return None, None
    try:
        return u.Unit(unit, format="vounit"), None
    except ValueError:
        return None, unit


def _unique(values: list[str]) -> str | None:
    seen = sorted(set(values))
    return " | ".join(seen) if seen else None


def _evidence_columns(rows: Sequence[Mapping[str, Any]]) -> list[_Col]:
    by_key: dict[str, list[tuple[int, Mapping[str, Any]]]] = {}
    for i, row in enumerate(rows):
        seen: set[str] = set()
        for ev in row["evidence"]:
            if ev["key"] in seen:
                raise BundleTableError(f"row {row['row_id']}: evidence key {ev['key']} twice")
            seen.add(ev["key"])
            by_key.setdefault(ev["key"], []).append((i, ev))
    cols: list[_Col] = []
    for key in sorted(by_key):
        entries = by_key[key]
        if key in _RESERVED or key.startswith(("id_", "match_")):
            raise BundleTableError(f"evidence key {key!r} collides with a fixed column")
        evs = [e for _, e in entries]
        tags = {e["tag"] for e in evs}
        units = {e.get("unit") for e in evs}
        # Only str against non-str is told apart: int-only and float rows share one float column
        # (the integers are written as doubles), which is deterministic.
        kinds = {isinstance(e["value"], str) for e in evs}
        if len(tags) > 1 or len(units) > 1 or len(kinds) > 1:
            raise BundleTableError(f"evidence key {key!r}: rows disagree on tag, unit or type")
        (tag,), (unit,) = tags, units
        label = _unique([e["label"] for e in evs]) or key
        method = _unique([e["method"] for e in evs if "method" in e])
        assumption = _unique([e["assumption"] for e in evs if "assumption" in e])
        base = dict(method=method, assumption=assumption, unit=unit, ucd=UCD_BY_KEY.get(key))
        main = _Col(key, tag, description=label, **base)
        main.values = [None] * len(rows)
        for i, e in entries:
            main.values[i] = e["value"]
        cols.append(main)
        for suffix, field, text in (
            ("err", "uncertainty", f"{label}: uncertainty"),
            ("prob", "probability", f"{label}: probability"),
        ):
            have = [(i, e[field]) for i, e in entries if field in e]
            if not have:
                continue
            extra = _Col(
                f"{key}_{suffix}",
                tag,
                description=text,
                unit=unit if suffix == "err" else None,
                method=method,
                assumption=assumption,
            )
            extra.values = [None] * len(rows)
            for i, v in have:
                extra.values[i] = v
            cols.append(extra)
    return cols


def _match_columns(rows: Sequence[Mapping[str, Any]]) -> list[_Col]:
    per: dict[str, dict[int, Mapping[str, Any]]] = {}
    names: dict[str, str] = {}
    for i, row in enumerate(rows):
        for m in row["matches"]:
            slug = _slug(m["catalogue"])
            if names.setdefault(slug, m["catalogue"]) != m["catalogue"] or i in per.get(slug, {}):
                raise BundleTableError(f"row {row['row_id']}: catalogue {slug!r} twice or clashing")
            per.setdefault(slug, {})[i] = m
    cols: list[_Col] = []
    for slug in sorted(per):
        found = per[slug]
        tags = {m["tag"] for m in found.values()}
        if len(tags) > 1:
            raise BundleTableError(f"catalogue {names[slug]!r}: rows disagree on tag")
        (tag,) = tags
        cat = names[slug]
        spec = (
            ("", "result", f"{cat}: none, match or error", None),
            ("_id", "identifier", f"{cat}: identifier of the match", None),
            ("_sep_arcsec", "separation_arcsec", f"{cat}: separation of the match", "arcsec"),
            ("_radius_arcsec", "radius_arcsec", f"{cat}: search radius", "arcsec"),
            ("_version", "version", f"{cat}: catalogue version", None),
            ("_fetched_at", "fetched_at", f"{cat}: UTC time of the query", None),
        )
        for suffix, field, text, unit in spec:
            col = _Col(
                f"match_{slug}{suffix}",
                tag,
                description=text,
                unit=unit,
                method="catalogue match within the search radius (A22.5)",
                assumption=_MATCH_ASSUMPTION if tag == "model_dependent" else None,
            )
            col.values = [found[i].get(field) if i in found else None for i in range(len(rows))]
            if not any(v is not None for v in col.values):
                continue
            cols.append(col)
    return cols


def _columns(rows: Sequence[Mapping[str, Any]]) -> list[_Col]:
    cols: list[_Col] = []
    for name, tag, method, unit, ucd, text in _FIXED:
        col = _Col(name, tag, description=text, unit=unit, ucd=ucd, method=method)
        if name == "squares":
            col.values = [";".join(str(s) for s in r["squares"]) for r in rows]
        else:
            col.values = [r[name] for r in rows]
        cols.append(col)
    cols += _evidence_columns(rows)
    id_keys = sorted({k for r in rows for k in r["ids"]})
    for k in id_keys:
        if f"id_{k}" in {c.name for c in cols}:
            raise BundleTableError(f"id column id_{k} collides with an evidence key")
        col = _Col(f"id_{k}", "derived", description=f"Identifier: {k}", method=_ID_METHOD)
        col.values = [
            None
            if k not in r["ids"]
            else ";".join(r["ids"][k])
            if isinstance(r["ids"][k], list)
            else r["ids"][k]
            for r in rows
        ]
        cols.append(col)
    cols += _match_columns(rows)
    failed = _Col(
        "failed_checks",
        "derived",
        description="Ids of the checks the row failed",
        method=_REASON_METHOD,
    )
    reason = _Col(
        "ruled_out_reason",
        "derived",
        description="Why the row was ruled out",
        method=_REASON_METHOD,
    )
    for r in rows:
        bad = [c for c in r["checks"] if c["result"] == "fail"]
        failed.values.append(";".join(c["id"] for c in bad))
        reason.values.append(
            "; ".join(c["label"] + (f" ({c['note']})" if "note" in c else "") for c in bad)
            if r["status"] == "ruled_out"
            else ""
        )
    out = [*cols, failed, reason]
    names = [c.name for c in out]
    if len(set(names)) != len(names):
        dup = sorted({n for n in names if names.count(n) > 1})
        raise BundleTableError(f"column names collide: {dup}")
    return out


def _to_table(cols: list[_Col], hunts: list[str]) -> Table:
    table = Table(meta={"table": "rows", "hunts": ";".join(hunts)})
    for c in cols:
        unit, given = _vo_unit(c.unit)
        c.unit_as_given = given
        present = [v for v in c.values if v is not None]
        mask = [v is None for v in c.values]
        if present and all(isinstance(v, str) for v in present):
            data: np.ndarray[Any, Any] = np.array([v or "" for v in c.values], dtype=str)
        elif present and all(isinstance(v, int) and not isinstance(v, bool) for v in present):
            data = np.array([v or 0 for v in c.values], dtype=np.int64)
        elif present:
            data = np.array([np.nan if v is None else v for v in c.values], dtype=np.float64)
        else:
            # A column with no value at all stays, as a fully masked string column, so the
            # column set does not depend on which rows are present. This is intentional.
            data = np.array([""] * len(c.values), dtype=str)
        desc = f"{c.description}. Provenance: {c.tag}."
        if given:
            desc += f" Unit as given: {given}."
        # Integers with a gap would need a null value; write them as doubles instead.
        if data.dtype.kind == "i" and any(mask):
            data = data.astype(np.float64)
        col: Any = MaskedColumn(data, name=c.name, mask=mask, unit=unit, description=desc)
        col.meta = c.meta()
        if c.ucd:
            col.meta["ucd"] = c.ucd
        table.add_column(col)
    return table


def build_table(rows: Sequence[Mapping[str, Any]]) -> Table:
    """The astropy table both writers share. ``rows`` are HuntRow dicts (A22.7.3)."""
    if not rows:
        raise BundleTableError("no rows: nothing to write")
    for row in rows:
        try:
            check(row, ROW_SCHEMA)
        except ValueError as exc:
            raise BundleTableError(str(exc)) from exc
    ids = [(r["hunt"], r["row_id"]) for r in rows]
    if len(set(ids)) != len(ids):
        raise BundleTableError("a row id appears twice")
    hunts = sorted({r["hunt"] for r in rows})
    return _to_table(_columns(rows), hunts)


def write_ecsv(rows: Sequence[Mapping[str, Any]]) -> bytes:
    """``rows.ecsv``: the provenance tag of each column is in its ``meta``."""
    table = build_table(rows)
    out = io.StringIO()
    table.write(out, format="ascii.ecsv")
    return out.getvalue().encode("utf-8")


def write_votable(rows: Sequence[Mapping[str, Any]]) -> bytes:
    """``rows.vot`` (VOTable 1.4): tag in the FIELD's DESCRIPTION and in a GROUP per column."""
    table = build_table(rows)
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # an astropy VOTable warning is a spec problem: refuse
        vo = votable.from_table(table)
        tab = vo.resources[0].tables[0]
        tab.name = "rows"
        tab.description = (
            "Rows of a Shift & Spectrum hunt export. Each column's provenance tag is in its "
            "FIELD description and in the GROUP that names it."
        )
        by_name = {f.name: f for f in tab.fields}
        for col in table.columns.values():
            f = by_name[col.name]
            f.ucd = col.meta.get("ucd")
            if (
                f.arraysize == "1"
            ):  # astropy's width for a one-character string; deprecated (1.3 E3)
                f.arraysize = "*"
            group = tree.Group(tab, ID=f"prov_{col.name}", name=f"provenance_{col.name}")
            group.entries.append(tree.FieldRef(tab, ref=f.ID))
            for key in ("provenance", "method", "assumption"):
                if key in col.meta:
                    group.entries.append(
                        tree.Param(
                            tab,
                            ID=f"{key}_{col.name}",  # an XML ID: unique in the document
                            name=key,
                            datatype="char",
                            arraysize="*",
                            value=col.meta[key],
                        )
                    )
            tab.groups.append(group)
        out = io.BytesIO()
        vo.to_xml(out)
    return out.getvalue()


def _tags_from_votable(vo: votable.tree.VOTableFile) -> dict[str, str]:
    tab = vo.resources[0].tables[0]
    id_to_name = {f.ID: f.name for f in tab.fields}
    tags: dict[str, str] = {}
    for g in tab.groups:
        refs = [e.ref for e in g.entries if isinstance(e, tree.FieldRef)]
        params = {e.name: e.value for e in g.entries if isinstance(e, tree.Param)}
        for ref in refs:
            tags[id_to_name[ref]] = params["provenance"]
    return tags


def read_votable(data: bytes) -> tuple[Table, dict[str, str]]:
    """The table and the provenance tag of each column, read from the GROUPs."""
    vo = votable.parse(io.BytesIO(data), verify="exception")
    return vo.resources[0].tables[0].to_table(), _tags_from_votable(vo)


def read_ecsv(data: bytes) -> tuple[Table, dict[str, str]]:
    """The table and the provenance tag of each column, read from the column ``meta``."""
    table = Table.read(data.decode("utf-8"), format="ascii.ecsv")
    return table, {c.name: c.meta["provenance"] for c in table.columns.values()}
