# shared

The data contract, shared by the backend and the frontend ([D-18](../docs/decisions/contract.md#d-18-the-contract-is-generated-from-sharedschemas-answers-q-14)).

## Schemas

- `schemas/object-card.schema.json`: ObjectCard and the types it uses: `Tag`, `ObjectType`, the tagged values ([rendering doc R3.1, R3.2](../docs/rendering/data-contract.md))
- `schemas/render-params.schema.json`: RenderParams (R3.4), `VisibleMode` (D-23) and `HapticProfile` (R8.8). It refers to the card schema for the shared types
- `schemas/area-*.schema.json`: the six Area search replies of [A17.8](../docs/architecture/moving-objects/area-contract.md#a178-endpoints) (issue #92, shape choices in [Q-208](../docs/decisions/moving-objects.md)); see [Area search](#area-search-schemas-and-fixtures) below
- `schemas/hunt-register.schema.json`: the Discovery hunt register, `GET /v1/hunts` ([A22.7.1](../docs/architecture/discovery-hunts.md#a2271-endpoints); issue #221, [Q-529](../docs/decisions/discovery-hunts.md))
- `schemas/hunt-row.schema.json` and `schemas/hunt-rows.schema.json`: one hunt row in full (`GET /v1/runs/{run_id}/hunts/{hunt_id}/rows/{row_id}`) and the list reply of one hunt (`.../rows`), [A22.7.3](../docs/architecture/discovery-hunts.md#a2273-the-row) and [A22.7.1](../docs/architecture/discovery-hunts.md#a2271-endpoints) (issue #224, [Q-530](../docs/decisions/discovery-hunts.md)); see [Hunt rows](#hunt-rows-schemas-and-fixtures) below
- `schemas/hunt-calibration.schema.json`: the completeness and purity table of one hunt version, `GET /v1/hunts/{hunt_id}/calibration` ([A22.10.4](../docs/architecture/discovery-hunts.md#a22104-the-calibration-table); issue #251, [Q-534](../docs/decisions/discovery-hunts.md)). Shipped tables go in `backend/assets/hunts/<id>/calibration-<version>.json`; none ships yet
- `schemas/hunt-selection.schema.json`: `selection.json` of a hunt's export bundle, the selection function ([A22.7.5](../docs/architecture/discovery-hunts.md#a2275-export-formats-and-the-reproducibility-bundle); issue #247, [Q-539](../docs/decisions/discovery-hunts.md)).
- `hunt-codes.json` (hand-written, not a schema and with none: the contract generators do not read or write it; `backend/tests/test_hunt_codes.py` keeps it in step with the code): every `hunt:` code of [A22.7.4](../docs/architecture/discovery-hunts.md#a2274-missing-and-refusal-codes-new-namespaces) with its proposed words, and every hunt API error with its status (issue #222, [Q-531](../docs/decisions/discovery-hunts.md))
- `schemas/track-path.schema.json`: the Track path reply `GET /v1/objects/{id}/path` ([A19.5](../docs/architecture/moving-objects/track.md#a195-path-endpoint), [A19.13](../docs/architecture/moving-objects/track-contract.md#a1913-contract); issue #74); see [Track](#track-fixture) below

They are JSON Schema **draft-07**, the draft that both generators and both validators handle fully. `schemas/` is the single source: never edit the generated code. After changing a schema, run one command per side and commit the result:

```sh
cd frontend && npm run contract:gen                     # writes src/contract/generated.ts
cd backend && uv run python -m scripts.generate_contract  # writes app/contract/
```

`npm run contract:gen` at the repo root does both, and `npm run contract:check` there compares both. CI runs `npm run contract:check` in `frontend/` and `uv run python -m scripts.generate_contract --check` in `backend/`, and fails if the committed files differ.

Schema rules:

- Every contract object has `additionalProperties: false`, so an unknown field fails validation.
- JSON Schema has no generics, so the tagged value is written out once per payload (`TVNumber`, `TVString`, `TVRgb`, `TVVec3`, `TVPair`). A backend test fails if their bodies stop matching.
- The rules "`derived` needs a `formula`" and "`model_dependent` needs an `assumption`" are `if`/`then` in the schema. They match `assertTagged()`. The generated types cannot express them, so validate with a real validator (`jsonschema`, `ajv`), not only the Pydantic models.
- Do not put a `description` next to a `$ref`: draft-07 ignores it, and `json-schema-to-typescript` then emits a duplicate type.
- Give every definition a unique `title`: both generators name types by title. A nullable field is `anyOf: [{...}, {"type": "null"}]`, not a type array (ajv strict mode). Use `minItems` only where a tuple type is wanted (`json-schema-to-typescript` turns it into one).

## Fixtures

**Everything in `fixtures/` is synthetic**, with one labelled exception below. The values are round placeholders, not results for any real object. Tests enforce the markers: a `fixture:` id, a name starting "Synthetic fixture", and a `source` starting "synthetic fixture" on every tagged value. A `measured` tag here only exercises the code path. Seeds are labelled fixture seeds (1–14) with `generator_version` `fixture-0`, not a hash, because the hash is not specified (Q-35).

- `fixtures/cards/<ObjectType>.json` and `fixtures/params/<ObjectType>.json`: one ObjectCard and one RenderParams per `ObjectType` (D-04).
- `fixtures/textures/{id}/{generator_version}/{seed}/{albedo.webp,height.png,normal.png,height.bin}`: the maps the textured params fixtures (`asteroid_procedural`, `brown_dwarf`, `brown_dwarf_binary`) point at, baked by the real backend baker (`params_from_card` → `bake` → `encode`) from the fixture card and seed, at 512×256 to keep the repo small. The directories are the baker's names (R6.7, `texture_dir`: the id `fixture:brown_dwarf` is the directory `fixture%3Abrown_dwarf`); unlike the live backend there is no Q-47 `{width}x{height}/` size directory, because the fixture URLs have none. Regenerate with `cd backend && uv run python -m scripts.bake_fixtures` after a baker change; `--check` (and `tests/test_bake_fixtures.py`) fails if the committed bytes differ. The frontend fixtures server serves them at `/data/textures/...` (`frontend/fixtures/handler.ts`).
- **Eros (`asteroid_shape`)**: the card keeps the `fixture:` id and the synthetic markers, but its `shape_source` is the real Gaskell Eros model, `/data/shapes/eros-gaskell.glb` (`backend/assets/shapes/`, served in place by the fixtures server; the viewer takes `eros-gaskell.lod1.glb` on the low quality tier), and its `diameter_km` (16.84 ± 0.06 km, Yeomans et al. 2000), `rot_period_h` (5.27 h, LCDB, Warner et al. 2009), `albedo` (0.25 ± 0.06, Veverka et al. 2000) and `spectral_class` (S, SMASS) are the JPL SBDB values in the backend's recorded SBDB reply (`backend/tests/fixtures/cache/v1/sbdb/`, checked in `tests/test_api_card.py`). Each such `source` says "real 433 Eros value" and cites it. `gaia_rgb`, `spherex_rgb`, `phase_angle_deg` and `sun_vector` stay synthetic. `scale_m` is 16.84 km × 500 = 8420 m, as the backend computes it.
- **Bennu (`asteroid_shape_bennu`, issue #68 Part 8a)**: an extra `asteroid_shape` fixture beside Eros with real values only (SBDB diameter, spin, albedo and class, the registered SPOv54 mesh `/data/shapes/bennu-spo-v54.glb`; each `source` starts "synthetic fixture: real 101955 Bennu value, "). Its params are `card_to_params` of the card, written by `backend/scripts/bake_fixtures.py`. It is not an object type, so it has its own golden frames.
- **Backend-equal layers (issue #62):** the `layers` of the params fixtures are what `card_to_params` gives for the fixture card (`tests/test_card_to_params.py` compares them): the gas giant's five layers (`bands`, `flattening`, `colour`, `storms`, `turbulence`, Q-115), the procedural asteroid's `displacement` with `textures.relief_amp` 0.03 (Q-117), `limb_darkening` on the brown dwarfs (Q-116). The procedural asteroid's `diameter_km` is `measured` (as an SBDB value is), so Measured only draws a plain sphere of it. The gas giant's `dynamics` stay synthetic and are not the source of its layer tags.
- **Issue #68 additions (Q-150, Q-154):** the `planet_water` card carries synthetic `mass_mearth`, `orbit_au`, `orbital_period_d` and the four `host_*` fields; the `brown_dwarf_binary` card carries a synthetic `component_teff_K` pair, and its params carry `components` and the `components` / `component_brightness` layers exactly as `card_to_params` gives them. The `ellipsoid` layer of `asteroid_procedural` gains `assumed.c_axis`.
- `fixtures/invalid/cases.json`: cases that must be rejected. Both sides run the same list, so `jsonschema` and `ajv` cannot disagree. Each case's `expect` names the error it must give (`path`, `keyword`, optional `detail`), and the instance must have no other defect, so a case cannot pass for an unrelated reason.

Refusals covered:

| Fixture | Refused in `missing` |
|---|---|
| `planet_rocky` | `teq_pulse`: `teq_K.value` is null (D-12) |
| `asteroid_procedural` | `spherex_ir`: too few points in a channel window (R5.2) |
| `comet` | `visible`: no colour basis |
| `candidate` | `mesh`, `visible`: no 3D body (R7.6) |
| `candidate` | `dynamics:spin_period_h`: no body and no class, so no rung can answer (D-32) |

Tier and dynamics (D-32):

- Every `Layer` has a required `tier` (1 measured, 2 derived, 3 model_dependent, 4 inferred_from_analog, 5 artistic). The schema forces tier to agree with `tag`. A `derived` or `model_dependent` layer also needs a non-blank `formula`, and a `model_dependent` layer an `assumed` object (at least one key, number or string values) naming the inputs that were not measured. Layers have no `value`, so `assertTagged` does not apply to them.
- Every params fixture has a `dynamics` block. `speedup` is required (`{}` when nothing moves), keys are one of `spin`, `spots`, `flares`, `winds`, `clouds`, `pulsation`, values are above 0. Each rate is a `DynamicsValue` (`value`, `tag`, `tier`, `source`, and `formula` / `assumed` under the same rules as a layer). Its `source` starts "synthetic fixture". A rate with no rung is left out and listed as `dynamics:<key>` in `missing`. Tests assert that every `speedup` key has an animated rate present. The fixtures cover tiers 1 to 5.
- Periods and lifetimes (`spin_period_h`, `spot_lifetime_d`, `pulsation_period_d`) are above 0 and `flare_rate_per_d` is 0 or more (`PositiveDynamicsValue`, `NonNegativeDynamicsValue`); `diff_rotation` and `jet_speed_ms` may be negative.
- A measured card value behind a rate wins at tier 1 with the same value (`rot_period_h` → `spin_period_h`, `period_var_d` → `pulsation_period_d`), and only those card fields can make a rate tier 1 (tested in both suites).
- Rate formulas in the fixtures start with "placeholder, not a spec rule": they only exercise tiers 2 and 3 and are not physics for stage 6 to copy.
- `assertTagged` checks card values only: a `DynamicsValue` is skipped, because its model_dependent rule is `assumed`, not `assumption`.
- The live backend (stage 7) emits `tier`, `formula` and `assumed` on layers but no `dynamics` yet (stage 6, a later ticket); the field is optional.

## Area search schemas and fixtures

Six schemas, one per JSON reply of [A17.8](../docs/architecture/moving-objects/area-contract.md#a178-endpoints) (A17.9, issue #92). Every gap the spec leaves is a choice recorded in [Q-208](../docs/decisions/moving-objects.md) (Proposed, Moon).

| Schema | Endpoint | Root |
|---|---|---|
| `area-index.schema.json` | `GET /v1/areas` | `AreaIndex {areas[]}`; also holds the shared definitions |
| `area-summary.schema.json` | `GET /v1/areas/{area_id}` | `AreaSummary {…index entry, frames[], coverage[], steps, method}` |
| `area-known.schema.json` | `/known` | `AreaKnown {known[], skybot[]}` |
| `area-dots.schema.json` | `/dots` | `AreaDots {visits[{visit, dots[]}]}` |
| `area-tracks.schema.json` | `/tracks` | `AreaTracks {tracks[], skybot[]}` |
| `area-checks.schema.json` | `/checks` (gated, Q-203) | `AreaChecks {test_mover?, completeness?, control?, linker?, method}` |

- **Every reply** is an object with `cached_at`, `computed_at` (ISO-8601 UTC ending in `Z`), `missing` (codes matching `AreaMissingCode`, A17.8) and `provenance`. RA is in [0, 360). The index's two times are null only when it lists no area.
- **Shared definitions** live in `area-index.schema.json` (`AreaUtcTime`, `AreaRa`, `AreaDec`, `AreaRaDec`, the id patterns, `AreaMissingCode`, `AreaTag`, `AreaProvenanceEntry`, `AreaMethod`, `AreaBin`, `AreaSkybotAnswer`, `AreaError` and the four enums). The other five refer to it, so the generated Python modules import only from `area_index_schema.py`. Every type is prefixed `Area` (the served frame is `AreaSummaryFrame`), so the Track contract and the pipeline's own names cannot collide; Track keeps its own definitions.
- **Provenance** is a closed object per reply; each value is `{tag, source?, formula?, assumption?}` under the card's rules (`derived` needs a non-blank `formula`, `model_dependent` a non-blank `assumption`). Tags are `measured`, `derived` or `model_dependent` only (A16.5). The generated models drop these rules, so the API (P7) builds plain dicts and checks them with `backend/app/core/card/validate.py`, not by serialising the models (Q-40).
- **`method`** is `{settings: {name: integer | number | string}, checks?}`; `checks` holds the seeds and bins of A17.6.
- **Errors** are `AreaError {error, detail}`: 404 `area_not_found`, 404 `dot_not_found`, 503 `stamp_unavailable`. The TypeScript bundle names it through its `areaError` root key.
- **Enum lists** for the UI come from the generator: `AREA_DOT_LABELS`, `AREA_VERDICTS`, `AREA_SED_LABELS`, `AREA_LINKERS` (`@/contract`).
- **Checks per ticket** ([Q-208](../docs/decisions/moving-objects.md) (12)): `if`/`then`/`else` rules on `area-checks.schema.json` drop `test_mover` and `completeness` under `checks:d4_not_run`, `control` under `checks:d5_not_run`, and every part and the `linker` under `checks:not_run`; otherwise each part and the `linker` are required. The generated models drop these rules (as they drop the provenance rules); `method.checks` (present when D4 or D5 ran) and the provenance keys (present with their part) are checked by the helper below. `checks:not_run` covers only `/checks`: `sed` (D6) and the per-track `linker` (D7) are in `/tracks` either way.
- **Cross-reply rules** (step counts, ids and their order, verdicts against `missing` and `skybot`, `unchecked_by`, `sed`, `method.checks` and the checks provenance keys) are not expressible in a schema: they are functions in `backend/tests/area_consistency.py`, which the pipeline (P3) and API (P7) tests can call on their own replies.

`fixtures/area/` is **synthetic** and written by `cd backend && uv run python -m scripts.area_fixtures` (never by hand; `--check` fails if a committed byte differs, CI runs it). Markers, tested: ids `fixture:…`, frame ids `fixture-…`, `data_release: "synthetic_fixture"`, designations "Synthetic fixture …", and every provenance `source` starting "synthetic fixture". The numbers in `method.settings` repeat the starting values of A17.2 to A17.13; nothing here is a pipeline setting to copy.

| Area | Folder | Content |
|---|---|---|
| `fixture:area-main` | `fixtures/area/` | 2 visits × 4 exposures × detectors 1 and 4 (16 frames); visit 1 covers the west three quarters, visit 2 the whole square. 30 stars and 1 fixed source in every frame, 18 glitches, one static one-visit tracklet (4 mover dots in no track), and T1 `found_blind` (Synthetic fixture A1, `object_id` `synthetic-mover`, one `OUTLIER` dot), T2 `unexplained`, T3 `unchecked` (`unchecked_by: ["horizons:Synthetic fixture A2"]`), T4 `possible` / `one_visit` (4 dots on detector 4 in the strip only visit 2 covers, `sed` `too_few`). 570 dots. `/known` lists A1 and a comet C1 that is not detected (`object_id` null). `/checks`: a recovered test mover, a 4 × 4 grid of 50 per cell with Wilson intervals and no single figure, a control of 0 in 20, `rate_grid:visits`. One star dot is listed as `stamp:<dot_id>` |
| `fixture:area-multivisit` | `fixtures/area/multivisit/` | For D7: 4 visits × 2 exposures × detectors 2 and 3, 8 stars, 4 glitches, one `unexplained` track over 4 visits with `linker: rate_grid`; `/known` is empty; `/checks` answers `missing: ["checks:not_run"]` with no parts. The index lists it, so the UI must handle 2 or more visits |

`index.json` lists both; each area folder holds `summary.json`, `known.json`, `dots.json`, `tracks.json`, `checks.json` and a header-only `export.ecsv` stub (the real writer is P7, A17.7). The dev fixture server serves them at `/v1/areas…` (`frontend/fixtures/areas.ts`). Tests: `backend/tests/test_area_contract.py`, `backend/tests/test_area_fixtures.py`, `frontend/src/contract/areaFixtures.test.ts`, `frontend/src/fixturesArea.test.ts`, and the area cases in `fixtures/invalid/cases.json`.

Tests: `backend/tests/test_contract_fixtures.py` and `frontend/src/contract/fixtures.test.ts`. Open contract questions: Q-33 to Q-42 in [decisions/contract.md](../docs/decisions/contract.md), Q-64 in [platform-hosting.md](../docs/decisions/platform-hosting.md) and Q-65 in [rendering-bodies.md](../docs/decisions/rendering-bodies.md) (index: [decisions/README.md](../docs/decisions/README.md)). The frontend's own M1 fixtures stay in `frontend/fixtures/` (Q-30).

## Hunt rows: schemas and fixtures

`schemas/hunt-row.schema.json` holds the row (A22.7.3) and the definitions the list reply shares; `schemas/hunt-rows.schema.json` is the list reply. They refer to `hunt-register.schema.json` for `HuntId`. `run.schema.json` and `scan-plan.schema.json` carry the optional `hunts` of a run and a plan (A22.7.1, A22.7.2; issue #245, [Q-533](../docs/decisions/discovery-hunts.md)). No route fills them yet.

- **Provenance.** Every `evidence` value, `check`, `series` and `provenance` entry carries a `HuntTag`: `measured`, `derived` or `model_dependent`. A22.8.1 says nothing in a hunt is `artistic` and none is `inferred_from_analog`, so the schema refuses both. A test checks that each evidence key has a `provenance` entry with the same tag.
- **`row_id`.** A letter and a number (`V7`); `if`/`then` rules tie the letter to the hunt (V variables, W cold worlds, P and D dimmers, T and K asteroids, A active asteroids, M slow movers, R runaways, X infrared excess, B dark companions). A22.7.3 gives H7 (alerts) no letter, so it has no rows yet.
- **Status rules in the schema.** A `candidate` has at least one known-object check and every one found nothing, and no failed check; a `recovery` has a `match`; a `ruled_out` has a failed check; an `unchecked` has a failed query (`matches[].result` `error`, "not checked is not clean", A22.3.6).
- **`rates`** is `null` or an object whose completeness always has its interval, source and calibration id (a rate without them is not shown, A22.3.6).
- The generated types cannot express the `if`/`then` rules: validate with a real validator (`jsonschema`, `ajv`).

`fixtures/hunts/` is one synthetic run, all of it marked "synthetic fixture" (the dev-only Fixture badge, Q-32). `register.json` is the register of all ten hunts (one disabled, one experimental, one context layer); `<hunt>/rows.json` is the list reply and `<hunt>/rows/<row_id>.json` the rows. `run.json` is the run record of those eight hunts and `plan.json` the matching scan plan, with a `ready`, a `partial`, a `not_covered` and a `disabled` hunt.

| Hunt | State | What it shows |
|---|---|---|
| `variables` | done | candidate, recovery, ruled out, unsure, unchecked, with rates |
| `cold_worlds` | done with a coverage gap | adds a measurement; one part of the patch not covered |
| `asteroids` | done | tracks (T) and known rocks (K), with a `possible` pair; no rates |
| `runaways`, `ir_excess` | done | the same statuses; `ir_excess` returns measurements, not candidates |
| `dimmers` | done, experimental | recoveries only, no rates, `gate_not_passed` |
| `slow_movers` | failed | no rows, the archive code in `missing` |
| `active_asteroids` | not covered | no rows, `not_covered` code |
| `dark_companions` | disabled (register only) | waits for Gaia DR4 |

A failed or not covered hunt serves no rows (A22.7.1: rows only for done hunts), so the "one candidate per hunt" rule holds for the hunts that are done. Synthetic values are round placeholders, not results for any real object. Tests: `backend/tests/test_hunt_fixtures.py` (rules, ids, totals, claim words) and `frontend/src/contract/huntFixtures.test.ts`; for the run and the plan, `backend/tests/test_hunt_run.py` and `frontend/src/contract/huntRun.test.ts`. `variables/calibration.json` is the synthetic calibration table that `register.json` and the `variables` rows name. The sample bundle comes with #227; the frontend fixtures server serves only the calibration route of these.

`<hunt>/bundle/` holds sample export files: `rows.vot` and `rows.ecsv` (for hunts with rows), `selection.json` for every hunt of the run, and `coverage.moc.fits` where an honest MOC can be written ([Q-539](../docs/decisions/discovery-hunts.md)). They are written by code and compared byte for byte by the backend tests. To rewrite the last two, call `write_selection_files` (`core/hunts/bundle_selection.py`) with `run.json` and `register.json`, one call per hunt.

## Track fixture

`fixtures/track/eros-2026-03/path.json` is the **real** `/path` reply for 433 Eros (A19.13; issue #74), the labelled exception to "everything is synthetic": the backend builds it offline from PR #53's recorded Horizons answers in `backend/tests/fixtures/cache/` (20 to 21 Mar 2026, the fixture path settings of `backend/scripts/fixture_settings.py`, so a 60 min step, not production's 10 min). No Fixture badge. Write it with `cd backend && uv run python -m scripts.track_fixtures`; `--check` (and `tests/test_track_path.py`) fails if a committed byte differs. The synthetic mover of A19.13 (a refused frame, a deferred path, an extended source) is not built yet.
