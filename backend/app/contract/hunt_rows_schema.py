# GENERATED from shared/schemas/ by scripts/generate_contract.py (D-18). Do not edit.

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from . import hunt_register_schema, hunt_row_schema

type HuntState = Annotated[
    Literal["queued", "running", "paused", "done", "failed", "stopped", "not_covered"],
    Field(
        ...,
        description="The state of one hunt in a run (A22.7.2). A done hunt lists its rows. The other states are what a failed, stopped or not covered hunt reports, with `rows` empty and the reason in `missing` (Q-530 point 9).",
        title="HuntState",
    ),
]


class HuntNotCovered(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    square: int | None = Field(None, ge=0)
    code: hunt_row_schema.HuntNotCoveredCode


class HuntCoverage(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    moc: str | None = Field(None, min_length=1)
    squares_covered: int | None = Field(None, ge=0)
    squares_total: int | None = Field(None, ge=0)
    not_covered: list[HuntNotCovered]


type Candidates = Annotated[int, Field(..., ge=0)]


type Recovered = Annotated[int, Field(..., ge=0)]


type RuledOut = Annotated[int, Field(..., ge=0)]


type Unsure = Annotated[int, Field(..., ge=0)]


type Unchecked = Annotated[int, Field(..., ge=0)]


class HuntTotals(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    candidates: Candidates | None
    recovered: Recovered | None
    ruled_out: RuledOut | None
    unsure: Unsure | None
    unchecked: Unchecked | None


type Square = Annotated[int, Field(..., ge=0)]


class HuntRowSummary(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    row_id: hunt_row_schema.HuntRowId
    status: hunt_row_schema.HuntRowStatus
    title: str = Field(..., min_length=1)
    facts: str = Field(..., min_length=1)
    ra: hunt_row_schema.HuntRa
    dec: hunt_row_schema.HuntDec
    squares: list[Square]


type HuntCutValue = Annotated[
    float | str | bool | list[float | str],
    Field(
        ...,
        description="The limit of a cut: a number, a word, a flag, or a list (the two ends of a range, or a set of values).",
        title="HuntCutValue",
    ),
]


class HuntSelectionCut(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    key: str = Field(..., pattern="^[a-z][a-z0-9_]*$")
    op: str = Field(..., min_length=1)
    value: HuntCutValue


class HuntRows(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    hunt: hunt_register_schema.HuntId
    version: hunt_row_schema.HuntVersion
    state: HuntState
    source_line: str = Field(
        ...,
        description='The releases and the hunt version, and the coverage in words (A22.3.4): "Done · ZTF DR24 and TESS · variables v1.0 · 52,000 stars".',
        min_length=1,
    )
    selection: list[HuntSelectionCut]
    coverage: HuntCoverage
    totals: HuntTotals
    rows: list[HuntRowSummary]
    method: str = Field(
        ...,
        description="The hunt's method in a sentence, written by code from a template, never by a language model.",
        min_length=1,
    )
    missing: list[hunt_row_schema.HuntMissingCode]
    provenance: list[hunt_row_schema.HuntProvenanceEntry]
    computed_at: hunt_row_schema.HuntUtcTime
    cached_at: hunt_row_schema.HuntUtcTime | None
