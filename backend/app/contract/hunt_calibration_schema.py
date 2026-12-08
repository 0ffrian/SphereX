# GENERATED from shared/schemas/ by scripts/generate_contract.py (D-18). Do not edit.

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from . import hunt_register_schema, hunt_row_schema

type HuntCalibrationScope = Annotated[
    Literal["reference_fields", "patch"],
    Field(
        ...,
        description="reference_fields: the shipped table. patch: a table measured on one run's own patch (A22.10.2).",
        title="HuntCalibrationScope",
    ),
]


type Sector = Annotated[int, Field(..., ge=0)]


class HuntCalibrationAxis(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    key: str = Field(..., pattern="^[a-z][a-z0-9_]*$")
    edges: list[float] = Field(..., min_length=2)


class HuntCalibrationCovariate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    key: str = Field(..., pattern="^[a-z][a-z0-9_]*$")
    range: list[float] = Field(..., max_length=2, min_length=2)


class HuntCalibrationCurve(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    form: str = Field(..., min_length=1)
    params: dict[str, float] = Field(..., min_length=1)
    band: str = Field(..., min_length=1)
    n_bootstrap: int = Field(..., ge=1)


type BinItem = Annotated[int, Field(..., ge=0)]


type CiItem = Annotated[float, Field(..., ge=0.0, le=1.0)]


class HuntCalibrationBin(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    bin: list[BinItem] = Field(..., min_length=1)
    n_injected: int = Field(..., ge=1)
    n_recovered: int = Field(..., ge=0)
    rate: float = Field(..., ge=0.0, le=1.0)
    ci: list[CiItem] = Field(..., max_length=2, min_length=2)
    interval: Literal["wilson", "jeffreys", "agresti_coull", "clopper_pearson"]


class HuntCalibrationControl(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    name: str = Field(..., min_length=1)
    n_searched: int = Field(..., ge=1)
    n_false: int = Field(..., ge=0)
    tuned_on: bool


type FalseRateRangeItem = Annotated[float, Field(..., ge=0.0, le=1.0)]


class HuntCalibrationThreshold(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    statistic: str = Field(..., min_length=1)
    value: float
    bound: bool


class HuntCalibrationGate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    kind: Literal["reference_fields", "fixture", "every_run"]
    catalogue: str = Field(..., min_length=1)
    n_expected: int = Field(..., ge=0)
    n_recovered: int = Field(..., ge=0)
    passed: bool
    inputs_hash: str = Field(..., pattern="^sha256:[0-9a-f]{64}$")


class HuntCalibrationCost(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    machine_hours: float = Field(..., ge=0.0)
    download_gb: float = Field(..., ge=0.0)


class HuntCalibrationMethod(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    seed: int = Field(..., ge=0)
    templates: str = Field(..., min_length=1)


class HuntCalibrationProvenance(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    tag: Literal["model_dependent"]
    assumption: str = Field(..., pattern="\\S")


class HuntCalibrationField(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    name: str = Field(..., min_length=1)
    moc: str = Field(..., min_length=1)
    epochs: list[hunt_row_schema.HuntDate] = Field(..., max_length=2, min_length=2)
    sectors: list[Sector] | None = None


class HuntCalibrationHeldOut(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    cutoff: hunt_row_schema.HuntDate
    n_candidates: int = Field(..., ge=0)
    n_later_catalogued: int = Field(..., ge=0)


class HuntCalibrationPurity(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    controls: list[HuntCalibrationControl] = Field(..., min_length=1)
    false_rate_range: list[FalseRateRangeItem] = Field(..., max_length=2, min_length=2)
    held_out: HuntCalibrationHeldOut | None = None


class HuntCalibration(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    calibration_id: str = Field(..., min_length=1)
    hunt: hunt_register_schema.HuntId
    hunt_version: hunt_row_schema.HuntVersion
    scope: HuntCalibrationScope
    measured_at: hunt_row_schema.HuntUtcTime
    fields: list[HuntCalibrationField] = Field(..., min_length=1)
    axes: list[HuntCalibrationAxis] = Field(..., min_length=1)
    covariates: list[HuntCalibrationCovariate] = Field(..., min_length=1)
    curve: HuntCalibrationCurve
    completeness: list[HuntCalibrationBin] = Field(..., min_length=1)
    purity: HuntCalibrationPurity
    threshold: HuntCalibrationThreshold
    gate: HuntCalibrationGate
    cost: HuntCalibrationCost
    method: HuntCalibrationMethod
    provenance: HuntCalibrationProvenance
