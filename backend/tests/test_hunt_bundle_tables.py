"""Issue #227 (A22.7.5, A22.8.1, A22.14 V32): rows.vot and rows.ecsv. Offline.

The IVOA validator half of V32 needs a Java tool (STILTS ``votlint``) that is not a dependency of
this repo and cannot be fetched by the tests; it runs when ``SX_STILTS_JAR`` points at a jar and
otherwise skips with that reason. astropy's own strict parse (``verify="exception"``) always runs,
but it is not the IVOA validator and the test names say so."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import warnings
from copy import deepcopy
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import numpy as np
import pytest
from astropy.io.votable.ucd import check_ucd

from app.core.hunts import bundle_tables as bt
from tests.test_contract_fixtures import SHARED

HUNTS_DIR = SHARED / "fixtures" / "hunts"
HUNTS = sorted(p.parent.name for p in HUNTS_DIR.glob("*/rows"))
NS = "{http://www.ivoa.net/xml/VOTable/v1.3}"

# The validator of A22.14 V32. The version is [verify]: it is pinned in the PR that first runs it.
STILTS_JAR = os.environ.get("SX_STILTS_JAR")


def _rows(hunt: str) -> list[dict[str, Any]]:
    files = sorted((HUNTS_DIR / hunt / "rows").glob("*.json"))
    return [json.loads(f.read_text(encoding="utf-8")) for f in files]


def _expected_tags(rows: list[dict[str, Any]]) -> dict[str, str]:
    """Every evidence key, its uncertainty and its probability carry the evidence's own tag."""
    tags: dict[str, str] = {}
    for r in rows:
        for ev in r["evidence"]:
            tags[ev["key"]] = ev["tag"]
    return tags


def test_there_are_fixture_hunts() -> None:
    assert len(HUNTS) >= 6


def _cells(col: Any) -> list[Any]:
    """Python values, None where a cell is empty (a missing string reads back as "")."""
    mask = np.ma.getmaskarray(col)
    out: list[Any] = []
    for v, m in zip(col, mask, strict=True):
        empty = m or v == "" or (isinstance(v, float) and np.isnan(v))
        out.append(None if empty else v.item() if hasattr(v, "item") else v)
    return out


@pytest.mark.parametrize("hunt", HUNTS)
@pytest.mark.parametrize("fmt", ["vot", "ecsv"])
def test_round_trip_keeps_values_and_tags(hunt: str, fmt: str) -> None:
    rows = _rows(hunt)
    data = bt.write_votable(rows) if fmt == "vot" else bt.write_ecsv(rows)
    table, tags = (bt.read_votable if fmt == "vot" else bt.read_ecsv)(data)
    assert len(table) == len(rows)
    assert _cells(table["row_id"]) == [r["row_id"] for r in rows]
    assert _cells(table["status"]) == [r["status"] for r in rows]
    assert _cells(table["ra"]) == [r["ra"] for r in rows]
    assert _cells(table["dec"]) == [r["dec"] for r in rows]
    for key, tag in _expected_tags(rows).items():
        assert tags[key] == tag
        evs = [next((e for e in r["evidence"] if e["key"] == key), None) for r in rows]
        assert _cells(table[key]) == [None if e is None else e["value"] for e in evs]
        if any(e and "uncertainty" in e for e in evs):
            assert _cells(table[f"{key}_err"]) == [e and e.get("uncertainty") for e in evs]
            assert tags[f"{key}_err"] == tag
    assert set(tags.values()) <= set(bt.TAGS)
    assert set(tags) == set(table.colnames)  # every column has a tag, none is left out


@pytest.mark.parametrize("hunt", HUNTS)
def test_vot_and_ecsv_agree(hunt: str) -> None:
    rows = _rows(hunt)
    vot, vtags = bt.read_votable(bt.write_votable(rows))
    ecsv, etags = bt.read_ecsv(bt.write_ecsv(rows))
    assert vtags == etags
    assert vot.colnames == ecsv.colnames
    for name in vot.colnames:
        assert _cells(vot[name]) == _cells(ecsv[name]), name


@pytest.mark.parametrize("hunt", HUNTS)
def test_the_shipped_samples_are_what_the_writers_write(hunt: str) -> None:
    rows = _rows(hunt)
    folder = HUNTS_DIR / hunt / "bundle"
    assert (folder / "rows.vot").read_bytes() == bt.write_votable(rows)
    assert (folder / "rows.ecsv").read_bytes() == bt.write_ecsv(rows)


@pytest.mark.parametrize("hunt", HUNTS)
def test_output_is_byte_identical(hunt: str) -> None:
    rows = _rows(hunt)
    copy = deepcopy(rows)
    assert bt.write_votable(rows) == bt.write_votable(copy)
    assert bt.write_ecsv(rows) == bt.write_ecsv(copy)
    # the columns do not depend on the order the evidence is listed in
    for r in copy:
        r["evidence"].reverse()
    assert bt.write_votable(rows) == bt.write_votable(copy)
    assert not re.search(rb"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?!Z)", bt.write_votable(rows))


def test_ruled_out_rows_keep_their_reason() -> None:
    table, _ = bt.read_votable(bt.write_votable(_rows("variables")))
    by_id = {r["row_id"]: r for r in table}
    assert by_id["V3"]["failed_checks"] == "alias"
    assert "1-day alias" in by_id["V3"]["ruled_out_reason"]
    assert by_id["V1"]["ruled_out_reason"] == ""


def test_matches_are_columns_with_version_and_time() -> None:
    table, tags = bt.read_votable(bt.write_votable(_rows("variables")))
    assert table["match_vsx"][0] == "none"
    assert table["match_vsx_version"][0].startswith("synthetic fixture")
    assert table["match_vsx_fetched_at"][0].endswith("Z")
    assert tags["match_vsx"] == "derived"


def test_a_unit_that_is_not_a_vounit_is_kept_as_text() -> None:
    table, _ = bt.read_ecsv(bt.write_ecsv(_rows("variables")))
    assert table["amplitude"].unit is None
    assert table["amplitude"].meta["unit_as_given"] == "fraction"
    assert str(table["period_d"].unit) == "d"


def test_ucds_are_in_the_ucd1plus_list() -> None:
    ucds = {f[4] for f in bt._FIXED} | set(bt.UCD_BY_KEY.values())
    for ucd in sorted(ucds):
        assert check_ucd(ucd, check_controlled_vocabulary=True), ucd


def _votable_root(hunt: str) -> ElementTree.Element:
    return ElementTree.fromstring(bt.write_votable(_rows(hunt)))


@pytest.mark.parametrize("hunt", HUNTS)
def test_tag_is_in_description_and_group_never_in_ucd_or_info(hunt: str) -> None:
    root = _votable_root(hunt)
    fields = list(root.iter(f"{NS}FIELD"))
    assert fields
    ids = [e.get("ID") for e in root.iter() if e.get("ID")]
    assert len(ids) == len(set(ids))  # XML IDs are unique
    groups = {
        g.find(f"{NS}FIELDref").get("ref"): g  # type: ignore[union-attr]
        for g in root.iter(f"{NS}GROUP")
    }
    for f in fields:
        # VOTable 1.4: a FIELD holds DESCRIPTION, VALUES and LINK only, so no INFO
        assert {c.tag for c in f} <= {f"{NS}DESCRIPTION", f"{NS}VALUES", f"{NS}LINK"}
        assert not set(bt.TAGS) & set(re.split(r"[.;]", f.get("ucd") or ""))
        param = next(p for p in groups[f.get("ID")] if p.get("name") == "provenance")
        assert param.get("value") in bt.TAGS
        assert f"Provenance: {param.get('value')}." in " ".join(
            f.find(f"{NS}DESCRIPTION").itertext()  # type: ignore[union-attr]
        )
    assert not list(root.iter(f"{NS}INFO"))


def test_astropy_strict_parse_raises_nothing() -> None:
    """Not the IVOA validator: astropy's own checks of the spec, as errors."""
    for hunt in HUNTS:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            bt.read_votable(bt.write_votable(_rows(hunt)))


@pytest.mark.skipif(
    not (STILTS_JAR and shutil.which("java")),
    reason=(
        "IVOA validator not run: set SX_STILTS_JAR to a STILTS jar (votlint) and have java on "
        "PATH. Neither is a repo dependency and the tests never download one (A22.14 V32)."
    ),
)
@pytest.mark.parametrize("hunt", HUNTS)
def test_votable_passes_stilts_votlint(hunt: str, tmp_path: Path) -> None:
    path = tmp_path / "rows.vot"
    path.write_bytes(bt.write_votable(_rows(hunt)))
    cmd = [
        "java", "-jar", str(STILTS_JAR), "votlint",
        "version=1.4", "ucd=true", "unit=true", "validate=true", f"votable={path}",
    ]  # fmt: skip
    done = subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=False)
    out = done.stdout + done.stderr
    assert done.returncode == 0, out
    # [verify] votlint's message format: any ERROR or WARNING line fails the run
    assert not re.search(r"\b(ERROR|WARNING)\b", out), out


# Refusals: nothing is repaired or guessed.


def test_empty_rows_are_refused() -> None:
    with pytest.raises(bt.BundleTableError):
        bt.write_votable([])


def test_a_row_that_breaks_the_schema_is_refused() -> None:
    row = _rows("variables")[0]
    del row["evidence"][0]["tag"]
    with pytest.raises(bt.BundleTableError):
        bt.write_ecsv([row])


def test_rows_that_disagree_on_a_columns_tag_are_refused() -> None:
    a, b = _rows("variables")[:2]
    b["evidence"][0]["tag"] = "derived"
    b["evidence"][0]["method"] = "x"
    with pytest.raises(bt.BundleTableError, match="disagree"):
        bt.write_votable([a, b])


def test_rows_that_disagree_on_unit_are_refused() -> None:
    a, b = _rows("variables")[:2]
    b["evidence"][0]["unit"] = "h"
    with pytest.raises(bt.BundleTableError, match="disagree"):
        bt.write_votable([a, b])


def test_a_boolean_evidence_value_is_refused() -> None:
    """The row schema refuses it, so a flag never reaches the writer as 1.0 or 0.0."""
    row = _rows("variables")[0]
    row["evidence"][0]["value"] = True
    with pytest.raises(bt.BundleTableError, match="not valid"):
        bt.write_ecsv([row])


def test_an_evidence_key_that_collides_with_a_fixed_column_is_refused() -> None:
    row = _rows("variables")[0]
    row["evidence"][0]["key"] = "status"
    with pytest.raises(bt.BundleTableError, match="collides"):
        bt.write_ecsv([row])


def test_a_repeated_row_id_is_refused() -> None:
    row = _rows("variables")[0]
    with pytest.raises(bt.BundleTableError, match="twice"):
        bt.write_votable([row, deepcopy(row)])


def test_model_dependent_match_columns_carry_an_assumption() -> None:
    table, _ = bt.read_ecsv(bt.write_ecsv(_rows("asteroids")))
    metas = [c.meta for c in table.columns.values() if c.meta["provenance"] == "model_dependent"]
    assert metas
    assert all(m.get("assumption") for m in metas)


def test_colliding_column_names_are_refused() -> None:
    row = _rows("variables")[0]
    ev = next(e for e in row["evidence"] if "uncertainty" in e)
    row["evidence"].append({**ev, "key": f"{ev['key']}_err"})
    with pytest.raises(bt.BundleTableError, match="collide"):
        bt.write_ecsv([row])
