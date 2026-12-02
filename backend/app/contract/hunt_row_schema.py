# GENERATED from shared/schemas/ by scripts/generate_contract.py (D-18). Do not edit.

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from . import hunt_register_schema

type Square = Annotated[int, Field(..., ge=0)]


type ExpectedSnr = Annotated[float, Field(..., gt=0.0)]


type HuntRowId = Annotated[
    str,
    Field(
        ...,
        description="A letter per hunt and a number in order of right ascension, assigned after the merge and never changed (A22.7.3): V variables, W cold worlds, P and D periodic and single dips, T and K H4 tracks and known rocks, A active asteroids, M slow movers, R runaways, X infrared excess, B dark companions. H7 (transients) is a context layer with no candidates and has no letter.",
        pattern="^[VWPDTKAMRXB][1-9][0-9]*$",
        title="HuntRowId",
    ),
]


type HuntVersion = Annotated[
    str, Field(..., pattern="^[0-9]+\\.[0-9]+\\.[0-9]+$", title="HuntVersion")
]


type HuntRowStatus = Annotated[
    Literal[
        "candidate",
        "recovery",
        "measurement",
        "unsure",
        "ruled_out",
        "unchecked",
        "possible",
    ],
    Field(
        ...,
        description="candidate: passed every check that ran and matched nothing known. recovery: matches a known object. measurement: characterisation of a named object. unsure: needs the user's eye. ruled_out: a check failed (kept with the reason). unchecked: a known-object query failed. possible: an H4 track below the lead criteria of R-3.",
        title="HuntRowStatus",
    ),
]


type HuntTag = Annotated[
    Literal["measured", "derived", "model_dependent"],
    Field(
        ...,
        description="The provenance tags a hunt value can carry (A22.8.1). Nothing in a hunt is artistic, and none is inferred from an analog.",
        title="HuntTag",
    ),
]


type HuntRa = Annotated[
    float,
    Field(
        ...,
        description="Right ascension, degrees (ICRS).",
        ge=0.0,
        lt=360.0,
        title="HuntRa",
    ),
]


type HuntDec = Annotated[
    float,
    Field(
        ...,
        description="Declination, degrees (ICRS).",
        ge=-90.0,
        le=90.0,
        title="HuntDec",
    ),
]


type HuntEpoch = Annotated[
    str,
    Field(
        ...,
        description='The epoch of the position, as a Julian year ("2016.0").',
        pattern="^[0-9]{4}\\.[0-9]+$",
        title="HuntEpoch",
    ),
]


type HuntUtcTime = Annotated[
    str,
    Field(
        ...,
        pattern="^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$",
        title="HuntUtcTime",
    ),
]


type HuntDate = Annotated[str, Field(..., pattern="^[0-9]{4}-[0-9]{2}-[0-9]{2}$", title="HuntDate")]


type HuntMissingCode = Annotated[
    str,
    Field(
        ...,
        description="A refusal code of the hunt namespaces (A22.7.4), for example hunt:variables:known_check:vsx. The kinds are not_covered (with where and a reason), needs_release, not_built, archive, known_check, calibration, sample_limited and gate_not_passed; any other code is refused. Never shown raw.",
        pattern="^(hunt:[a-z_]+:not_covered:(square_[0-9]+|patch):(no_sector|south_of_ztf|outside_footprint|no_visit_pair)|hunt:[a-z_]+:(needs_release:[a-z0-9_]+|not_built|archive:[a-z0-9_]+|known_check:[a-z0-9_]+|calibration:(none|outside)|sample_limited:[a-z0-9_]+|gate_not_passed))$",
        title="HuntMissingCode",
    ),
]


type HuntNotCoveredCode = Annotated[
    str,
    Field(
        ...,
        description="hunt:<id>:not_covered:<where>:<reason> (A22.7.4). <where> is square_<n> for a pixel hunt, or patch for a catalogue hunt that works on a MOC; <reason> is one of no_sector, south_of_ztf, outside_footprint and no_visit_pair. Example: hunt:variables:not_covered:square_29:no_visit_pair.",
        pattern="^hunt:[a-z_]+:not_covered:(square_[0-9]+|patch):(no_sector|south_of_ztf|outside_footprint|no_visit_pair)$",
        title="HuntNotCoveredCode",
    ),
]


type HuntIds1 = Annotated[str, Field(..., min_length=1)]


type HuntId = Annotated[str, Field(..., min_length=1)]


type HuntIds = dict[str, HuntIds1 | list[HuntId]]


class HuntCheck(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    id: str = Field(..., pattern="^[a-z][a-z0-9_]*$")
    label: str = Field(..., min_length=1)
    result: Literal["pass", "fail", "not_run"]
    tag: HuntTag
    note: str | None = Field(None, min_length=1)


class HuntMatch(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    catalogue: str = Field(..., min_length=1)
    version: str = Field(..., min_length=1)
    result: Literal["none", "match", "error"]
    radius_arcsec: float = Field(..., gt=0.0)
    fetched_at: HuntUtcTime | None
    identifier: str | None = Field(None, min_length=1)
    separation_arcsec: float | None = Field(None, ge=0.0)
    tag: HuntTag


class HuntCaution(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    code: str = Field(..., pattern="^[a-z][a-z0-9_]*$")
    title: str = Field(..., min_length=1)
    line: str = Field(..., min_length=1)


type BandItem = Annotated[float, Field(..., ge=0.0, le=1.0)]


class HuntCompleteness(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    value: float = Field(..., ge=0.0, le=1.0)
    band: list[BandItem] = Field(..., max_length=2, min_length=2)
    from_: str = Field(..., alias="from", min_length=1)
    calibration_id: str = Field(..., min_length=1)
    scope: str = Field(..., min_length=1)


type RangeItem = Annotated[float, Field(..., ge=0.0)]


type Control = Annotated[str, Field(..., min_length=1)]


class HuntFalseCandidates(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    range: list[RangeItem] = Field(..., max_length=2, min_length=2)
    per: str = Field(..., min_length=1)
    controls: list[Control] = Field(..., min_length=1)
    tuned_on_controls: bool
    calibration_id: str = Field(..., min_length=1)


class HuntRates(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    completeness: HuntCompleteness | None = None
    false_candidates: HuntFalseCandidates | None = None


class HuntRowRoute(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    id: str = Field(..., min_length=1)
    verified_at: HuntDate


type Point = Annotated[list[float], Field(..., max_length=2, min_length=2)]


class HuntSeries(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    name: str = Field(..., min_length=1)
    tag: HuntTag
    x: str = Field(..., min_length=1)
    y: str = Field(..., min_length=1)
    points: list[Point]


class HuntImage(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    name: str = Field(..., pattern="^[a-z][a-z0-9_-]*$")
    label: str = Field(..., min_length=1)


type Key = Annotated[str, Field(..., pattern="^[a-z][a-z0-9_]*$")]


class HuntProvenanceEntry(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    keys: list[Key] = Field(..., min_length=1)
    tag: HuntTag
    source: str = Field(..., min_length=1)
    release: str | None = Field(None, min_length=1)
    fetched_at: HuntUtcTime | None = None


type HuntEvidenceValue1 = Annotated[
    str,
    Field(
        ...,
        description="A number, or a word for a type or a class.",
        min_length=1,
        title="HuntEvidenceValue",
    ),
]


type HuntEvidenceValue = Annotated[
    float | HuntEvidenceValue1,
    Field(
        ...,
        description="A number, or a word for a type or a class.",
        title="HuntEvidenceValue",
    ),
]


class HuntEvidence(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    key: str = Field(..., pattern="^[a-z][a-z0-9_]*$")
    label: str = Field(..., min_length=1)
    value: HuntEvidenceValue
    unit: str | None = None
    uncertainty: float | None = Field(None, ge=0.0)
    tag: HuntTag
    method: str | None = Field(None, min_length=1)
    assumption: str | None = Field(None, min_length=1)
    probability: float | None = Field(None, ge=0.0, le=1.0)
    note: str | None = Field(None, min_length=1)


class HuntRow(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    row_id: HuntRowId
    hunt: hunt_register_schema.HuntId
    hunt_version: HuntVersion
    status: HuntRowStatus
    title: str = Field(..., min_length=1)
    facts: str = Field(..., min_length=1)
    ra: HuntRa
    dec: HuntDec
    epoch: HuntEpoch
    squares: list[Square]
    ids: HuntIds
    evidence: list[HuntEvidence]
    checks: list[HuntCheck]
    matches: list[HuntMatch]
    caution: HuntCaution | None = None
    expected_snr: ExpectedSnr | None
    rates: HuntRates | None
    routes: list[HuntRowRoute]
    series: list[HuntSeries]
    images: list[HuntImage]
    missing: list[HuntMissingCode]
    provenance: list[HuntProvenanceEntry]
