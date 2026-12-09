# GENERATED from shared/schemas/ by scripts/generate_contract.py (D-18). Do not edit.

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from . import (
    area_index_schema,
    area_job_schema,
    hunt_register_schema,
    hunt_row_schema,
    hunt_rows_schema,
)

type RunId = Annotated[
    str, Field(..., pattern="^run-[0-9]{8}T[0-9]{6}-[0-9a-f]{6}$", title="RunId")
]


type RunKind = Annotated[
    Literal["discovery", "known"],
    Field(..., description="The tool that started the run.", title="RunKind"),
]


type RunState = Annotated[
    Literal["queued", "running", "paused", "done", "stopped", "failed"],
    Field(..., title="RunState"),
]


type RunSquareState = Annotated[
    Literal["todo", "running", "done", "skipped", "failed"],
    Field(..., title="RunSquareState"),
]


class RunRegion(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    ra: float = Field(..., ge=0.0, lt=360.0)
    dec: float = Field(..., ge=-90.0, le=90.0)
    width_deg: float = Field(..., gt=0.0, le=12.0)
    height_deg: float = Field(..., gt=0.0, le=12.0)


class RunBox(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    ra: float = Field(..., ge=0.0, lt=360.0)
    dec: float = Field(..., ge=-90.0, le=90.0)
    width_deg: float = Field(..., gt=0.0, le=2.0)
    height_deg: float = Field(..., gt=0.0, le=2.0)


type RunAreaId = Annotated[area_index_schema.AreaId | None, Field(..., title="RunAreaId")]


type RunTime = Annotated[area_index_schema.AreaUtcTime | None, Field(..., title="RunTime")]


class RunProvenance(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    known_positions: area_index_schema.AreaProvenanceEntry
    track_positions: area_index_schema.AreaProvenanceEntry


class RunSquare(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    index: int = Field(..., description="1 = top left; top row first, left to right.", ge=1, le=36)
    box: RunBox
    area_id: RunAreaId
    state: RunSquareState
    error: area_job_schema.LiveJobError | None = None
    missing: list[area_index_schema.AreaMissingCode] | None = Field(
        None,
        description="The skybot: and horizons: codes of the square's stored summary: a known-object check that failed (Q-480).",
    )


type Unchecked = Annotated[
    int,
    Field(
        ...,
        description="Merged tracks the known-object check could not judge (Q-480); null = a run recorded before Q-480, not counted.",
        ge=0,
    ),
]


class RunTotals(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    known: int = Field(..., ge=0)
    found: int = Field(..., ge=0)
    unexplained: int = Field(..., ge=0)
    unchecked: Unchecked | None = Field(
        ...,
        description="Merged tracks the known-object check could not judge (Q-480); null = a run recorded before Q-480, not counted.",
    )
    squares_done: int = Field(..., ge=0)
    squares_skipped: int = Field(..., ge=0)
    squares_failed: int = Field(..., ge=0)
    hunts_done: int | None = Field(None, description="Hunts in state done (A22.7.2).", ge=0)
    hunts_failed: int | None = Field(None, description="Hunts in state failed.", ge=0)
    candidates: int | None = Field(
        None, description="Candidates over the hunts other than asteroids (H4).", ge=0
    )


class RunPosition(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    ra: area_index_schema.AreaRa
    dec: area_index_schema.AreaDec
    time: area_index_schema.AreaUtcTime


class RunObject(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    kind: Literal["known", "unexplained", "predicted"]
    designation: str | None = Field(None, min_length=1)
    track_id: area_index_schema.AreaTrackId | None = None
    square: int = Field(..., ge=1)
    positions: list[RunPosition]
    positions_tag: Literal["measured", "model_dependent"] = Field(
        ...,
        description="Provenance of positions: model_dependent (JPL Horizons, the Known row) or measured (the track's dots); see the run's provenance block.",
    )


class RunProgress(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    square: int = Field(..., ge=1)
    area_id: area_index_schema.AreaId
    step: str | None
    steps: list[area_job_schema.LiveJobStep]


type CalibrationId = Annotated[str, Field(..., min_length=1)]


type RunHuntLevel = Annotated[
    Literal["validated", "characterisation", "experimental", "context"],
    Field(
        ...,
        description="The level of the hunt version, copied from the register; a hunt that is off does not run.",
        title="RunHuntLevel",
    ),
]


class RunHuntProgress(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    done: int = Field(..., ge=0)
    total: int = Field(..., ge=0)
    unit: str = Field(..., description="What is counted, in words: stars, squares.", min_length=1)


type RunComputePathOrNull = Annotated[
    Literal["cpu", "gpu"] | None,
    Field(
        ...,
        description="The path that produced the stored results (A22.4.2); null before there are any.",
        title="RunComputePathOrNull",
    ),
]


type RunHuntError = Annotated[area_job_schema.LiveJobError | None, Field(..., title="RunHuntError")]


class RunSoftware(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    app: str = Field(..., description="Git sha.", min_length=1)
    python: str = Field(..., min_length=1)
    packages: str = Field(..., description="Lockfile hash.", min_length=1)


class RunRowRef(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    row_id: hunt_row_schema.HuntRowId
    status: hunt_row_schema.HuntRowStatus
    ra: hunt_row_schema.HuntRa
    dec: hunt_row_schema.HuntDec


class RunEvent(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    t: float = Field(..., description="Seconds since started_at (ms precision).", ge=0.0)
    type: Literal[
        "run_started",
        "square_started",
        "square_done",
        "square_skipped",
        "square_failed",
        "found",
        "run_paused",
        "run_resumed",
        "run_done",
        "run_stopped",
        "hunt_started",
        "hunt_unit_done",
        "hunt_done",
        "hunt_failed",
        "hunt_not_covered",
        "rows_ready",
    ]
    square: int | None = Field(None, ge=1)
    area_id: area_index_schema.AreaId | None = None
    object: RunObject | None = None
    hunt: hunt_register_schema.HuntId | None = None
    unit: int | None = Field(
        None,
        description="The index of the finished unit of work (a square, or a chunk of stars).",
        ge=0,
    )
    n_rows: int | None = Field(None, description="Rows of the unit before the merge.", ge=0)
    rows: list[RunRowRef] | None = None


type RunHuntProgressOrNull = Annotated[
    RunHuntProgress | None, Field(..., title="RunHuntProgressOrNull")
]


class RunHunt(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    id: hunt_register_schema.HuntId
    version: hunt_row_schema.HuntVersion
    level: RunHuntLevel
    state: hunt_rows_schema.HuntState
    progress: RunHuntProgressOrNull
    totals: hunt_rows_schema.HuntTotals
    coverage: hunt_rows_schema.HuntCoverage
    selection: list[hunt_rows_schema.HuntSelectionCut]
    missing: list[hunt_row_schema.HuntMissingCode]
    calibration_id: CalibrationId | None
    compute_path: RunComputePathOrNull
    started_at: RunTime
    finished_at: RunTime
    error: RunHuntError


class Run(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    run_id: RunId
    kind: RunKind
    release: str = Field(..., min_length=1)
    region: RunRegion
    squares: list[RunSquare] = Field(..., max_length=36, min_length=1)
    state: RunState
    created_at: area_index_schema.AreaUtcTime
    started_at: RunTime
    finished_at: RunTime
    totals: RunTotals
    events: list[RunEvent]
    provenance: RunProvenance
    queue_position: int | None = Field(None, description="1 = next; only while queued.", ge=1)
    progress: RunProgress | None = None
    hunts: list[RunHunt] | None = Field(
        None,
        description="The hunts of the run (A22.7.2). Absent: a run of asteroids (H4) alone.",
    )
    seed: int | None = Field(
        None, description="The seed of every random step of the hunts (A22.4.1).", ge=0
    )
    software: RunSoftware | None = None
