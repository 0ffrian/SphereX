# GENERATED from shared/schemas/ by scripts/generate_contract.py (D-18). Do not edit.

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from . import hunt_register_schema, hunt_row_schema, hunt_rows_schema, run_schema

type InputRelease = Annotated[str, Field(..., min_length=1)]


type ExpectedCount = Annotated[int, Field(..., ge=0)]


type MagnitudeLimit = Annotated[str, Field(..., min_length=1)]


type SnrLimit = Annotated[str, Field(..., min_length=1)]


type RequiredQualityFlag = Annotated[str, Field(..., min_length=1)]


type CalibrationId = Annotated[str, Field(..., min_length=1)]


type MissingItem = Annotated[str, Field(..., min_length=1)]


class HuntSelectionFileCut(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    name: str = Field(..., pattern="^[a-z][a-z0-9_]*$")
    op: str | None = Field(..., min_length=1)
    value: hunt_rows_schema.HuntCutValue
    adql: str | None = Field(..., min_length=1)
    tap_url: str | None = Field(..., min_length=1)
    release: str | None = Field(..., min_length=1)
    tag: Literal["derived"]
    formula: str = Field(..., min_length=1)
    source: str = Field(..., min_length=1)


class HuntSelectionQuery(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    kind: Literal["count", "sample"]
    adql: str = Field(..., min_length=1)
    tap_url: str | None = Field(..., min_length=1)
    table: str | None = Field(..., min_length=1)
    fetched_at: str | None = Field(..., min_length=1)


type SquaresCovered = Annotated[int, Field(..., ge=0)]


type SquaresTotal = Annotated[int, Field(..., ge=0)]


class HuntSelectionArea(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    moc: Literal["coverage.moc.fits"] | None
    max_depth: int = Field(..., ge=0, le=29)
    squares_covered: SquaresCovered | None
    squares_total: SquaresTotal | None
    not_covered: list[hunt_rows_schema.HuntNotCovered]


class HuntSelectionPublished(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    applied: bool
    name: str | None = Field(..., min_length=1)


class HuntSelectionFile(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    schema_: Literal["hunt-selection/1"] = Field(..., alias="schema")
    run_id: run_schema.RunId
    hunt: hunt_register_schema.HuntId
    hunt_version: hunt_row_schema.HuntVersion
    state: hunt_rows_schema.HuntState
    synthetic: bool
    region: run_schema.RunRegion
    input_releases: list[InputRelease]
    cuts: list[HuntSelectionFileCut]
    queries: list[HuntSelectionQuery] = Field(
        ..., description="Only the queries known to have been sent."
    )
    expected_count: ExpectedCount | None
    magnitude_limits: list[MagnitudeLimit] = Field(
        ..., description="Names of the cuts that limit a magnitude."
    )
    snr_limits: list[SnrLimit] = Field(
        ..., description="Names of the cuts that limit a signal-to-noise."
    )
    required_quality_flags: list[RequiredQualityFlag] | None
    calibration_id: CalibrationId | None
    published_selection_function: HuntSelectionPublished
    coverage: HuntSelectionArea
    pending_decisions: dict[str, str]
    missing: list[MissingItem] = Field(
        ..., description="Hunt codes (A22.7.4) and `<file>: <reason>` lines."
    )
