# GENERATED from shared/schemas/ by scripts/generate_contract.py (D-18). Do not edit.

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from . import (
    area_index_schema,
    hunt_register_schema,
    hunt_row_schema,
    hunt_rows_schema,
    run_schema,
)


class ScanSquare(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    index: int = Field(..., ge=1, le=36)
    row: int = Field(..., description="0 = top.", ge=0)
    col: int = Field(..., description="0 = left on screen (east).", ge=0)
    box: run_schema.RunBox
    area_id: run_schema.RunAreaId


class ScanPlanProvenance(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    squares: area_index_schema.AreaProvenanceEntry


type EstimateS = Annotated[int, Field(..., ge=0)]


type DownloadBytes = Annotated[int, Field(..., ge=0)]


type Source = Annotated[str, Field(..., min_length=1)]


type ScanHuntState = Annotated[
    Literal["ready", "partial", "not_covered", "disabled"],
    Field(..., title="ScanHuntState"),
]


class ScanMocCoverage(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    moc_url: str = Field(..., min_length=1)
    covered_fraction: float | None = Field(None, ge=0.0, le=1.0)


class ScanNotCoveredSquare(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    square: int = Field(..., ge=1, le=36)
    code: hunt_row_schema.HuntNotCoveredCode


type ExpectedRows = Annotated[
    int,
    Field(
        ...,
        description="From a count query; null when not known (offline, R-17).",
        ge=0,
    ),
]


class ScanSquareCoverage(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    squares_covered: int = Field(..., ge=0)
    squares_total: int = Field(..., ge=0)
    not_covered: list[ScanNotCoveredSquare]


class ScanHuntSample(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    expected_rows: ExpectedRows | None = Field(
        ..., description="From a count query; null when not known (offline, R-17)."
    )
    selection: list[hunt_rows_schema.HuntSelectionCut]


type ScanHuntCoverageOrNull = Annotated[
    ScanMocCoverage | ScanSquareCoverage | None,
    Field(
        ...,
        description="A MOC (catalogue hunts) or square counts (pixel hunts); null when not computed, as for a disabled hunt.",
        title="ScanHuntCoverageOrNull",
    ),
]


type ScanHuntSampleOrNull = Annotated[
    ScanHuntSample | None, Field(..., title="ScanHuntSampleOrNull")
]


class ScanHunt(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    id: hunt_register_schema.HuntId
    version: hunt_row_schema.HuntVersion
    state: ScanHuntState
    coverage: ScanHuntCoverageOrNull
    sample: ScanHuntSampleOrNull
    reason: hunt_row_schema.HuntMissingCode | None = None
    estimate_s: EstimateS | None
    download_bytes: DownloadBytes | None
    sources: list[Source]


class ScanPlan(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    region: run_schema.RunRegion
    release: str = Field(..., min_length=1)
    kind: run_schema.RunKind
    cols: int = Field(..., ge=1, le=36)
    rows: int = Field(..., ge=1, le=36)
    squares: list[ScanSquare] = Field(..., max_length=36, min_length=1)
    estimate_s: int = Field(
        ...,
        description="Rough total for the squares not stored yet. With hunts: the run-level estimate of A22.3.2 (R-9).",
        ge=0,
    )
    provenance: ScanPlanProvenance
    hunts: list[ScanHunt] | None = Field(
        None,
        description="One entry per asked hunt (A22.7.1). Absent when the request names no hunts.",
    )
