"""The shipped calibration tables (A22.10.4, issue #251): read only. The harness that writes them
is HN-4. A hunt version without a table has no rates; there is never a default table (A22.10.5)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.core.card.validate import ContractViolation, check

SCHEMA = "hunt-calibration.schema.json"


def table_path(assets_dir: Path, hunt_id: str, version: str) -> Path:
    """``hunt_id`` must be a register id, never raw user input."""
    return assets_dir / "hunts" / hunt_id / f"calibration-{version}.json"


def _defects(table: dict[str, Any]) -> list[str]:
    """What the schema cannot say, because draft-07 cannot compare two values."""
    found = []
    axes = table["axes"]
    for axis in axes:
        if any(a >= b for a, b in zip(axis["edges"], axis["edges"][1:], strict=False)):
            found.append(f"axis {axis['key']} has edges that do not increase")
    for covariate in table["covariates"]:
        if covariate["range"][0] > covariate["range"][1]:
            found.append(f"covariate {covariate['key']} has a reversed range")
    for entry in table["completeness"]:
        index = entry["bin"]
        if len(index) != len(axes) or any(
            i > len(axis["edges"]) - 2 for i, axis in zip(index, axes, strict=False)
        ):
            found.append(f"bin {index} is not on the axes")
        if entry["n_recovered"] > entry["n_injected"]:
            found.append(f"bin {index} recovers more than it injects")
        low, high = entry["ci"]
        if not low <= entry["rate"] <= high:
            found.append(f"bin {index} has its rate outside its interval")
    purity = table["purity"]
    if purity["false_rate_range"][0] > purity["false_rate_range"][1]:
        found.append("false_rate_range is reversed")
    for control in purity["controls"]:
        if control["n_false"] > control["n_searched"]:
            found.append(f"control '{control['name']}' has more false than searched")
    if len(purity["controls"]) == 1 and len(set(purity["false_rate_range"])) > 1:
        found.append("one control but two ends of false_rate_range")
    held_out = purity.get("held_out")
    if held_out and held_out["n_later_catalogued"] > held_out["n_candidates"]:
        found.append("held_out catalogues more than its candidates")
    if table["gate"]["n_recovered"] > table["gate"]["n_expected"]:
        found.append("the gate recovers more than it expects")
    return found


def _not_finite(token: str) -> float:
    raise ContractViolation(f"{token} is not a JSON number")


def load_shipped(assets_dir: Path, hunt_id: str, version: str) -> dict[str, Any] | None:
    """The table shipped for this hunt version, or ``None`` when none ships. A file that is
    there but wrong raises: it is a defect, not a missing table (Q-534)."""
    path = table_path(assets_dir, hunt_id, version)
    if not path.is_file():
        return None
    table: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"), parse_constant=_not_finite)
    check(table, SCHEMA)
    defects = _defects(table)
    expected = (hunt_id, version, "reference_fields")
    if (table["hunt"], table["hunt_version"], table["scope"]) != expected:
        defects.append(f"not the reference-field table of {hunt_id} {version}")
    if defects:
        raise ContractViolation(f"{path.name}: {'; '.join(defects)}")
    return table
