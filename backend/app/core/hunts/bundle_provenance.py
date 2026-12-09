"""The bundle's provenance.json, method.md and cite.md (A22.7.5, R-39, R-40; issue #248, Q-535).

Three files written from a run record, byte for byte the same for the same inputs:

* ``provenance.json``: run id, seed, software, every external query (URL, parameters,
  ``fetched_at``, cache key) and what could not be written.
* ``method.md``: a methods paragraph per hunt, filled from **code templates only**
  (``backend/assets/hunts/<id>/method.md.tmpl``), never by a language model. A failed or not
  covered hunt says so and reports no result.
* ``cite.md``: the hunt's method papers, every data release used with the archive's
  acknowledgement text, astropy and astroquery, and the tool's own citation from ``CITATION.cff``.

Nothing is filled from memory. Papers, DOIs and acknowledgement texts come from the repo
(``CITATION.cff``, ``NOTICE.md`` through ``assets/hunts/archives.json``, the hunt sheets through
``assets/hunts/<id>/references.json``). What the repo does not hold (a DOI, an acknowledgement
text, a pinned version) is **left out and listed** as missing, in cite.md ("Not cited") and in
provenance.json (``missing``). No wall-clock time is read: the only times are those in the inputs.

Where the external-query log comes from is not decided here: the hunt engine (HN-1, HN-4) fills a
list of :class:`ExternalQuery` and passes it in (Q-535).
"""

from __future__ import annotations

import json
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from string import Template
from typing import Any

import yaml

PROVENANCE_SCHEMA = "bundle-provenance/1"
BUNDLE_FILES = ("provenance.json", "method.md", "cite.md")

_BACKEND = Path(__file__).resolve().parents[3]
ASSETS = _BACKEND / "assets" / "hunts"
REPO_ROOT = _BACKEND.parent
CITATION_CFF = REPO_ROOT / "CITATION.cff"
UV_LOCK = _BACKEND / "uv.lock"

SYNTHETIC_TITLE_PREFIX = "Synthetic fixture"
SYNTHETIC_RELEASE = "synthetic_fixture"

# The libraries cite.md names besides the archives (R-40). Their versions are read from the
# pinned lockfile; a library the lockfile does not pin is listed as missing.
SOFTWARE_CITED = ("astropy", "astroquery")

_OPS = {"gte": ">=", "gt": ">", "lte": "<=", "lt": "<", "eq": "=", "ne": "!="}
_STATE_WORDS = {
    "done": "This hunt finished. Its rows are candidates for follow-up, not results.",
    "partial": "This hunt finished with a gap in its coverage. Its rows are candidates for"
    " follow-up, not results.",
}


@dataclass(frozen=True)
class ExternalQuery:
    """One request the run made to an outside service.

    ASSUMPTION (Q-535): the run record holds no query log and no cache keys, so this is the
    smallest shape A22.7.5 asks for (URL, parameters, ``fetched_at``, cache key); ``hunt`` is the
    hunt id the query served, or None for one shared by the run. ``params`` values are plain JSON
    scalars.
    """

    url: str
    params: Mapping[str, str | int | float | bool | None]
    fetched_at: str
    cache_key: str
    hunt: str | None = None

    def as_json(self) -> dict[str, Any]:
        return {
            "url": self.url,
            "params": {k: self.params[k] for k in sorted(self.params)},
            "fetched_at": self.fetched_at,
            "cache_key": self.cache_key,
            "hunt": self.hunt,
        }


@dataclass(frozen=True)
class Sources:
    """Where the files read their texts from (the repo's by default; tests may point elsewhere)."""

    assets: Path = ASSETS
    citation_cff: Path = CITATION_CFF
    uv_lock: Path = UV_LOCK


# ---------------------------------------------------------------------------------- reading


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _dump(obj: Any) -> bytes:
    """Stable bytes: sorted keys, two-space indent, UTF-8 as is, one trailing newline."""
    return (json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def pinned_version(name: str, uv_lock: Path = UV_LOCK) -> str | None:
    """The version the lockfile pins for ``name``, or None when it does not pin it."""
    lock = tomllib.loads(uv_lock.read_text(encoding="utf-8"))
    for package in lock.get("package", []):
        if package.get("name") == name:
            version = package.get("version")
            return str(version) if version else None
    return None


def _cff(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} is not a CITATION.cff mapping")
    return data


def _cff_by_doi(cff: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(r["doi"]).lower(): r for r in cff.get("references", []) if r.get("doi")}


def _author_names(authors: Sequence[Mapping[str, Any]]) -> str:
    names = []
    for a in authors:
        if "name" in a:
            names.append(str(a["name"]))
        else:
            names.append(f"{a.get('family-names', '')}, {a.get('given-names', '')}".strip(", "))
    return "; ".join(names)


def _reference_line(ref: Mapping[str, Any]) -> str:
    """A citation line built only from CITATION.cff fields that are present."""
    parts = [_author_names(ref.get("authors", [])), f"({ref['year']})" if "year" in ref else ""]
    head = " ".join(p for p in parts if p)
    where = [
        str(ref[k])
        for k in ("journal", "collection-title", "publisher")
        if k in ref and isinstance(ref[k], str)
    ]
    publisher = ref.get("publisher")
    if isinstance(publisher, Mapping) and "name" in publisher:
        where.append(str(publisher["name"]))
    if "volume" in ref:
        where.append(str(ref["volume"]))
    if "start" in ref:
        where.append(str(ref["start"]))
    line = f'{head}, "{ref["title"]}"' if head else f'"{ref["title"]}"'
    if where:
        line += ", " + ", ".join(where)
    return f"{line}, doi:{ref['doi']}"


# ---------------------------------------------------------------------------------- the run


def _hunts(run: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return sorted(run.get("hunts") or [], key=lambda h: str(h["id"]))


def _is_synthetic(run: Mapping[str, Any], entry: Mapping[str, Any] | None) -> bool:
    title = str(entry["title"]) if entry else ""
    return run.get("release") == SYNTHETIC_RELEASE or title.startswith(SYNTHETIC_TITLE_PREFIX)


def _register_by_id(register: Sequence[Mapping[str, Any]]) -> dict[str, Mapping[str, Any]]:
    return {str(h["id"]): h for h in register}


def used_releases(run: Mapping[str, Any], register: Sequence[Mapping[str, Any]]) -> list[str]:
    """Every data release of the run's hunts, sorted and unique."""
    by_id = _register_by_id(register)
    found: set[str] = set()
    for hunt in _hunts(run):
        entry = by_id.get(str(hunt["id"]))
        if entry:
            found.update(str(r) for r in entry["releases"])
    return sorted(found)


# ---------------------------------------------------------------------------------- method.md


def _cut(cut: Mapping[str, Any]) -> str:
    key, op, value = str(cut["key"]), str(cut["op"]), cut["value"]
    if op == "between" and isinstance(value, list) and len(value) == 2:
        return f"{value[0]} <= {key} <= {value[1]}"
    symbol = _OPS.get(op)
    return f"{key} {symbol} {value}" if symbol else f"{key} {op} {json.dumps(value)}"


def _list(items: Sequence[str], empty: str) -> str:
    return ", ".join(items) if items else empty


def _coverage(cov: Mapping[str, Any]) -> str:
    if "squares_total" in cov:
        text = f"{cov['squares_covered']} of {cov['squares_total']} squares covered"
    elif cov.get("moc"):
        text = f"searched area in {cov['moc']}"
    else:
        text = "not recorded"
    gaps = cov.get("not_covered") or []
    return text + (f"; {len(gaps)} not covered" if gaps else "")


def _totals(totals: Mapping[str, Any]) -> str:
    items = [f"{k} {totals[k]}" for k in sorted(totals) if totals[k] is not None]
    return ", ".join(items) if items else "none (no totals were recorded)"


def _status_sentence(hunt: Mapping[str, Any]) -> str:
    state = str(hunt["state"])
    err = hunt.get("error")
    if state in _STATE_WORDS:
        return _STATE_WORDS[state]
    if state == "failed":
        code = err["code"] if err else "no code recorded"
        return f"This hunt failed ({code}). It gave no result: its rows are empty, not zero."
    if state == "not_covered":
        return (
            "This hunt did not cover the patch. It gave no result:"
            " a patch not searched is not a patch with nothing in it."
        )
    return f"This hunt ended in state {state}. It gave no result."


def _controls(
    hunt_id: str, cal: str | None, table: Mapping[str, Any] | None
) -> tuple[str, str | None]:
    """The method.md words for a hunt's controls and, when they cannot be given, why.

    The run record holds only the id of the calibration table (A22.7.2); the controls and the
    false-hit rates are in the table itself, so the writer takes the table as an input."""
    if not cal:
        return "no calibration table was used", None
    if table is None:
        return (
            f"calibration table {cal} (its controls were not given to the writer)",
            f"{hunt_id}: calibration table {cal} was not given, so its controls are not described",
        )
    if table.get("calibration_id") != cal or table.get("hunt") != hunt_id:
        return (
            f"calibration table {cal} (the table given is for another hunt or table)",
            f"{hunt_id}: the table given for {cal} is not that hunt's table",
        )
    purity = table["purity"]
    runs = "; ".join(
        f"'{c['name']}' ({c['n_false']} false of {c['n_searched']} searched"
        + (", tuned on" if c.get("tuned_on") else "")
        + ")"
        for c in purity["controls"]
    )
    low, high = purity["false_rate_range"]
    rate = f"{low}" if low == high else f"{low} to {high}"
    tag = table["provenance"]["tag"]
    return f"calibration table {cal} ({tag}): control runs {runs}; false-hit rate {rate}", None


def _no_template(entry: Mapping[str, Any], hunt: Mapping[str, Any], why: str) -> str:
    return (
        f"### {entry['title']}\n\n{why} for hunt `{hunt['id']}`"
        f" (version {hunt['version']}); no methods paragraph was written.\n"
    )


def _method_section(
    run: Mapping[str, Any],
    hunt: Mapping[str, Any],
    entry: Mapping[str, Any] | None,
    sources: Sources,
    calibrations: Mapping[str, Mapping[str, Any]] | None = None,
) -> tuple[str, str | None]:
    """The hunt's section and, when it could not be written in full, why."""
    hunt_id = str(hunt["id"])
    template_path = sources.assets / hunt_id / "method.md.tmpl"
    if entry is None:
        return (
            f"### {hunt_id}\n\nThis hunt is not in the register: no releases or title are known,"
            " so no methods paragraph was written.\n",
            f"{hunt_id}: not in the register",
        )
    if not template_path.is_file():
        return _no_template(entry, hunt, "No methods template exists"), (
            f"{hunt_id}: no methods template"
        )
    synthetic = _is_synthetic(run, entry)
    cal = hunt.get("calibration_id")
    controls, controls_gap = _controls(hunt_id, cal, (calibrations or {}).get(str(cal)))
    values = {
        "hunt_id": hunt_id,
        "title": entry["title"],
        "version": hunt["version"],
        "level": hunt["level"],
        "releases": _list([str(r) for r in entry["releases"]], "none recorded"),
        "cuts": _list([_cut(c) for c in hunt.get("selection") or []], "none recorded"),
        "controls": controls,
        "coverage": _coverage(hunt.get("coverage") or {}),
        "missing": _list([f"`{m}`" for m in hunt.get("missing") or []], "none"),
        "totals": _totals(hunt.get("totals") or {}),
        "status_sentence": _status_sentence(hunt),
        "synthetic_note": (
            "Synthetic fixture: no real data was read and nothing here claims a result."
            if synthetic
            else ""
        ),
    }
    try:
        text = Template(template_path.read_text(encoding="utf-8")).substitute(values)
    except (KeyError, ValueError):
        # A typo or a stray "$" in a template must not fail the whole export: the hunt is
        # written as having no template and listed in ``missing``.
        return _no_template(entry, hunt, "The methods template cannot be filled"), (
            f"{hunt_id}: methods template is broken"
        )
    return text.rstrip("\n").replace(" \n", "\n") + "\n", controls_gap


def build_method_md(
    run: Mapping[str, Any],
    register: Sequence[Mapping[str, Any]],
    sources: Sources | None = None,
    calibrations: Mapping[str, Mapping[str, Any]] | None = None,
) -> tuple[str, list[str]]:
    """method.md and the hunts it could not write in full (listed in provenance.json)."""
    sources = sources or Sources()
    by_id = _register_by_id(register)
    soft = run.get("software") or {}
    synthetic_run = run.get("release") == SYNTHETIC_RELEASE
    lines = [f"# Methods: run {run['run_id']}", ""]
    if synthetic_run:
        lines += [
            "**Synthetic fixture run.** No real data was read; nothing below is a result.",
            "",
        ]
    lines += [
        f"Seed {run['seed']}." if run.get("seed") is not None else "No seed was recorded.",
        "Software: "
        + (
            f"app {soft['app']}, Python {soft['python']},"
            f" packages (lockfile hash) {soft['packages']}."
            if soft
            else "not recorded."
        ),
        "",
        "Releases used: "
        + _list(used_releases(run, register), "none recorded")
        + ". Every value in the tables carries one tag (measured, derived, model_dependent,"
        " inferred_from_analog or artistic).",
        "",
        "This text is filled in by code from templates; no language model wrote it.",
        "",
    ]
    gaps: list[str] = []
    for hunt in _hunts(run):
        section, gap = _method_section(run, hunt, by_id.get(str(hunt["id"])), sources, calibrations)
        lines += [section.rstrip("\n"), ""]
        if gap:
            gaps.append(gap)
    return "\n".join(lines).rstrip("\n") + "\n", gaps


# ---------------------------------------------------------------------------------- cite.md


def build_cite_md(
    run: Mapping[str, Any], register: Sequence[Mapping[str, Any]], sources: Sources | None = None
) -> tuple[str, list[str]]:
    """cite.md and every reference left out because the repo does not hold it."""
    sources = sources or Sources()
    cff = _cff(sources.citation_cff)
    by_doi = _cff_by_doi(cff)
    archives = _read_json(sources.assets / "archives.json")
    by_id = _register_by_id(register)
    missing: list[str] = []
    out = [f"# How to cite run {run['run_id']}", ""]
    if run.get("release") == SYNTHETIC_RELEASE:
        out += ["**Synthetic fixture run.** Nothing below is a claim about real data.", ""]

    # The hunt's method papers.
    out += ["## Method papers", ""]
    papers: set[str] = set()
    for hunt in _hunts(run):
        hid = str(hunt["id"])
        # Only a register id may build a file path (a hunt id such as "../x" never does).
        if hid not in by_id:
            missing.append(f"{hid}: not in the register, so no method papers are read")
            continue
        ref_file = sources.assets / hid / "references.json"
        if not ref_file.is_file():
            missing.append(f"{hid}: no method papers listed in the repo")
            continue
        for ref in _read_json(ref_file):
            if "cff_doi" in ref:
                found = by_doi.get(str(ref["cff_doi"]).lower())
                if found is None:
                    missing.append(f"{hid}: doi:{ref['cff_doi']} is not in CITATION.cff")
                else:
                    papers.add(f"- {_reference_line(found)} (hunt `{hid}`)")
            elif ref.get("doi"):
                papers.add(f"- {ref['citation']}, doi:{ref['doi']} (hunt `{hid}`)")
            else:
                ident = f"arXiv:{ref['arxiv']}" if ref.get("arxiv") else "no identifier"
                missing.append(f"{hid}: {ref['citation']} ({ident}): no DOI in the repo")
    out += sorted(papers) or ["None with a DOI known to the repo."]
    out.append("")

    # Data releases and acknowledgements.
    out += ["## Data releases", ""]
    release_lines: list[str] = []
    acks: set[str] = set()
    release_papers: set[str] = set()
    for release in used_releases(run, register):
        info = archives["releases"].get(release)
        if info is None:
            missing.append(f"{release}: no acknowledgement text or DOI in the repo")
            release_lines.append(f"- {release}")
            continue
        release_lines.append(f"- {release}")
        acks.update(info["acknowledgements"])
        for doi in info["papers"]:
            found = by_doi.get(doi.lower())
            if found is None:
                missing.append(f"{release}: doi:{doi} is not in CITATION.cff")
            else:
                release_papers.add(f"- {_reference_line(found)}")
        for item in info["datasets"]:
            release_papers.add(f"- {item['label']}: doi:{item['doi']}")
        missing.extend(f"{release}: {m}" for m in info["missing"])
    out += release_lines or ["None recorded."]
    out += ["", "Papers and dataset DOIs of these releases:", ""]
    out += sorted(release_papers) or ["None known to the repo."]
    out += ["", "## Acknowledgements", ""]
    out += [f"- {archives['acknowledgements'][k]}" for k in sorted(acks)] or ["None."]
    out.append("")

    # Software.
    out += ["## Software", ""]
    for lib in SOFTWARE_CITED:
        version = pinned_version(lib, sources.uv_lock)
        if version is None:
            missing.append(f"{lib}: not pinned in uv.lock, so no version is named")
            out.append(f"- {lib}")
        else:
            out.append(f"- {lib} {version} (pinned in uv.lock)")
        missing.append(f"{lib}: no citation entry or DOI in CITATION.cff")
    out.append("")

    # The tool itself.
    out += ["## This tool", ""]
    out.append(f"- {cff['title']}")
    out.append("- Authors: " + _author_names(cff.get("authors", [])))
    if cff.get("repository-code"):
        out.append(f"- Code: {cff['repository-code']}")
    lic = cff.get("license")
    if lic:
        out.append("- Licence: " + (", ".join(lic) if isinstance(lic, list) else str(lic)))
    if cff.get("doi"):
        out.append(f"- DOI: {cff['doi']}")
    else:
        missing.append("tool: no release DOI yet (Zenodo version DOI is release 2, R-54)")
    out.append("")

    # What was left out.
    missing = sorted(set(missing))
    out += [
        "## Not cited",
        "",
        "Left out because the repo does not hold them. Nothing was guessed.",
        "",
    ]
    out += [f"- {m}" for m in missing] or ["- Nothing."]
    return "\n".join(out).rstrip("\n") + "\n", missing


# ---------------------------------------------------------------------------------- provenance


def build_provenance(
    run: Mapping[str, Any],
    register: Sequence[Mapping[str, Any]],
    queries: Sequence[ExternalQuery],
    missing: Sequence[str],
    sources: Sources | None = None,
) -> dict[str, Any]:
    sources = sources or Sources()
    by_id = _register_by_id(register)
    ordered = sorted(queries, key=lambda q: (q.fetched_at, q.url, q.cache_key, q.hunt or ""))
    return {
        "schema": PROVENANCE_SCHEMA,
        "run_id": run["run_id"],
        "kind": run.get("kind"),
        "release": run.get("release"),
        "seed": run.get("seed"),
        "software": {
            **(run.get("software") or {}),
            "pinned": {lib: pinned_version(lib, sources.uv_lock) for lib in SOFTWARE_CITED},
        },
        "hunts": [
            {
                "id": str(h["id"]),
                "version": h["version"],
                "state": h["state"],
                "releases": sorted(
                    str(r) for r in (by_id.get(str(h["id"])) or {}).get("releases", [])
                ),
                "calibration_id": h.get("calibration_id"),
                "synthetic": _is_synthetic(run, by_id.get(str(h["id"]))),
            }
            for h in _hunts(run)
        ],
        "external_queries": [q.as_json() for q in ordered],
        "cache_keys": sorted({q.cache_key for q in ordered}),
        "run_provenance": run.get("provenance") or {},
        "missing": sorted(set(missing)),
    }


# ---------------------------------------------------------------------------------- public


def build_bundle_files(
    run: Mapping[str, Any],
    register: Sequence[Mapping[str, Any]],
    queries: Sequence[ExternalQuery] = (),
    sources: Sources | None = None,
    calibrations: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict[str, bytes]:
    """The three files as ``{name: bytes}``; the same inputs always give the same bytes.

    ``calibrations`` maps a calibration id to its table, so method.md can describe the controls."""
    sources = sources or Sources()
    method, method_gaps = build_method_md(run, register, sources, calibrations)
    cite, cite_missing = build_cite_md(run, register, sources)
    missing = [f"method.md: {g}" for g in method_gaps] + [f"cite.md: {m}" for m in cite_missing]
    if not queries:
        missing.append("provenance.json: no external query log was given")
    prov = build_provenance(run, register, queries, missing, sources)
    return {
        "provenance.json": _dump(prov),
        "method.md": method.encode("utf-8"),
        "cite.md": cite.encode("utf-8"),
    }


def write_bundle_files(
    run: Mapping[str, Any],
    register: Sequence[Mapping[str, Any]],
    out_dir: Path,
    queries: Sequence[ExternalQuery] = (),
    sources: Sources | None = None,
    calibrations: Mapping[str, Mapping[str, Any]] | None = None,
) -> list[Path]:
    """Write the three files into ``out_dir`` (created if absent) and return their paths."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, data in build_bundle_files(run, register, queries, sources, calibrations).items():
        path = out_dir / name
        path.write_bytes(data)
        paths.append(path)
    return paths
