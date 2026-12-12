# Decisions: Discovery hunts

> **Part of:** the decision log ([index](README.md)) · **Holds:** the decisions of [A22.15](../architecture/discovery-hunts.md#a2215-decisions) (R-0 to R-28, R-51 to R-54 and the PD rows), registered by HN-0 (issue #203) as Q-487 to Q-528; Q-529 is the register of issue #221, Q-530 the row shape of issue #224, Q-531 the codes of issue #222, Q-532 the frame limit and sort of issue #223, Q-533 the run and plan shapes of issue #245, Q-534 the calibration table of issue #251, Q-536 the bundle files of issue #248, Q-537 the H8 sample of issue #228, Q-538 the H8 speeds and selection of issue #229 and Q-539 the selection function and MOC of issue #247 · **Authority:** highest; an entry here wins over [rendering/](../rendering/README.md) and [architecture/](../architecture/README.md) (see the index for precedence)

Each entry except Q-529 to Q-539 is the A22.15 row **verbatim**, so where wording is later corrected, correct both. **Not registered yet:** R-29 to R-49 (they wait for V37, ticket #195; HN-0 registers them when it closes), R-50 (a process note, not a decision), and PD-1 and PD-2 (superseded by R-0). Cross-references inside the text (R-n, PD-n) stay as written; the table below maps them to their IDs.

## Map from A22.15 to this log

| A22.15 | ID |
|---|---|
| R-0 | Q-487 |
| R-1 | Q-488 |
| R-2 | Q-489 |
| R-3 | Q-490 |
| R-4 | Q-491 |
| R-5 | Q-492 |
| R-6 | Q-493 |
| R-7 | Q-494 |
| R-8 | Q-495 |
| R-9 | Q-496 |
| R-10 | Q-497 |
| R-11 | Q-498 |
| R-12 | Q-499 |
| R-13 | Q-500 |
| R-14 | Q-501 |
| R-15 | Q-502 |
| R-16 | Q-503 |
| R-17 | Q-504 |
| R-18 | Q-505 |
| R-19 | Q-506 |
| R-20 | Q-507 |
| R-21 | Q-508 |
| R-22 | Q-509 |
| R-23 | Q-510 |
| R-24 | Q-511 |
| R-25 | Q-512 |
| R-26 | Q-513 |
| R-27 | Q-514 |
| R-28 | Q-515 |
| R-51 | Q-516 |
| R-52 | Q-517 |
| R-53 | Q-518 |
| R-54 | Q-519 |
| PD-3 | Q-520 |
| PD-5 | Q-521 |
| PD-6 | Q-522 |
| PD-11 | Q-523 |
| PD-12 | Q-524 |
| PD-13 | Q-525 |
| PD-14 | Q-526 |
| PD-15 | Q-527 |
| PD-16 | Q-528 |

## Questions

| ID | Decision (A22.15 row) | Owner | Status |
|---|---|---|---|
| Q-487 | **R-0.** **Purpose:** a scientific tool meant for research. Outputs are tables usable in a paper: standard formats, provenance, completeness and purity, selection function, reproducibility. Supersedes PD-1 (the first draft's direction: an outreach tool for the public, students and amateurs) and PD-2 (the ten hunts grouped by an ordinary user's odds of a credited find). | Moon | Decided (Moon, 18 Nov 2026) |
| Q-488 | **R-1.** **SPHEREx is the characterisation layer,** not the discovery data. | Moon | Decided |
| Q-489 | **R-2.** **Datasets.** Release 1: SPHEREx DR1, CatWISE2020 and unWISE/unTimely, Gaia DR3 (DR4 after 2 Dec), ZTF DR24 light curves. Release 2: TESS full-frame-image shift-and-stack (H11), DECam archive and NOIRLab Source Catalog with multi-night linking (H4b). IASC dropped. | Moon | Decided |
| Q-490 | **R-3.** **H4 candidates** need detections on at least 2 nights, at least 3 tracklets, an orbit fit passing a χ² test against a calibrated astrometric error model, and a measured false-link rate. Anything less is `possible`. Amends Q-146 (3)'s "unexplained track (a lead)" and A16.5's "unexplained track" / "a lead for follow-up" wording; the card change is R-14. | Moon | Decided (Moon, 18 Nov 2026); wording corrected and confirmed by Atish (code owner), 20 Nov 2026 |
| Q-491 | **R-4.** **Export first.** Every hunt exports the reproducibility bundle (VOTable or ECSV with provenance, selection function and MOC, calibration, method text, citation file; ADES for H4). "Prepare a submission" only for verified routes that take outside data (VSX, Backyard Worlds, RNAAS drafts; the MPC once a code exists). Zooniverse routes dropped. No "Your credit" wording. A Zenodo DOI per tool release. | Moon | Decided |
| Q-492 | **R-5.** **Calibration** against expected signal-to-noise; completeness and purity as functions with intervals; purity from controls (and held-out data) separately from the gate; per-patch injection offered to the user. | Moon | Decided |
| Q-493 | **R-6.** **No silent caps.** A count query before the run; any limit is a stated selection criterion written into the output. Cuts always in the archive's query. | Moon | Decided |
| Q-494 | **R-7.** **H6 lenses removed.** | Moon | Decided (settles PD-9, which asked whether lenses stay in "Good chance" or move to "Possible") |
| Q-495 | **R-8.** **No learning mode.** H7 becomes a context layer; H9 becomes SPHEREx characterisation of excess candidates; H10 becomes a cross-match with Gaia DR4's own black-hole table plus our refit. Release 1: H1, H2, H4, H8, H9, and H7 as context; release 2: H3, H5, H11, H4b. Picker grouped by readiness (Validated, Characterisation, Experimental, Context). | Moon | Decided (settles PD-7, which asked which hunts the picker ticks by default: now Validated and Characterisation) |
| Q-496 | **R-9.** **Time estimate** = the heavy lane's total plus bandwidth contention, from measured per-unit costs. **One pause rule:** both lanes stop at their next unit boundary and the scan leaves the worker (Q-470 (7)). | Moon | Decided |
| Q-497 | **R-10.** **Coverage.** Squares for pixel hunts only; catalogue and light-curve hunts report coverage for the whole patch as a MOC, part of the selection function. | Moon | Decided (settles PD-8, which marked a square done when every ticked hunt had finished it) |
| Q-498 | **R-11.** **Measured only** hides statuses and totals that come from catalogue matches, as Q-479 (1); only measured detections and their counts show. | Moon | Decided |
| Q-499 | **R-12.** **Ask first:** the MPC (SPHEREx observatory code, archive program code, ADES spacecraft fields) before HN-11's ADES export and HN-16; the Gagné et al. team before H2's typing stage; and the licence of every table, model grid, code and network shipped. | Moon | Decided |
| Q-500 | **R-13.** **Mock-up section 5 cut** to a pointer to this spec; the data-path and per-hunt signal diagrams stay as a visual appendix. | Moon | Decided (19 Nov) |
| Q-501 | **R-14.** **Pairs on the results card** (amends Q-146 (3), A16.5 track wording and A18 as built, area-ui.md; Q-483 (4) itself already speaks of single-visit possibles): "unexplained pair · possible", listed in a visible section "Pairs: 1 night only (n)"; not hidden. | Moon | Decided (19 Nov) |
| Q-502 | **R-15.** **Gate labels:** "reference fields, once per version", "fixture, once per version" (H5, H8, H10), "every run" (H4). | Moon | Decided (19 Nov) |
| Q-503 | **R-16.** **H8's route to Validated:** expected S/N = peculiar speed / its uncertainty; controls = motions drawn from the local distribution, plus parallax and motion redrawn within their errors (the second per R-51). | Moon | Decided (Moon, 19 Nov 2026); wording corrected and confirmed by Atish (code owner), 20 Nov 2026 |
| Q-504 | **R-17.** **Offline plan** (amends Q-470 (8)): cached counts only; otherwise "Size not known offline", and only hunts with cached inputs run. | Moon | Decided (19 Nov) |
| Q-505 | **R-18.** **Pause with two lanes** (amends Q-470 (7)): refused only while every lane that still has work is on its last unit (a finished lane does not count). | Moon | Decided (Moon, 19 Nov 2026); wording corrected and confirmed by Atish (code owner), 20 Nov 2026 |
| Q-506 | **R-19.** **Bundle and Measured only** (amends Q-479 (7) for hunt bundles): the bundle is always complete, every column tagged; the export dialog says so. | Moon | Decided (19 Nov) |
| Q-507 | **R-20.** **H4 known-object match** keeps A16.5's `model_dependent` tag. | Moon | Decided (19 Nov) |
| Q-508 | **R-21.** **Injected badge** (A16.5) on every planted object, including per-patch injection. | Moon | Decided (19 Nov) |
| Q-509 | **R-22.** **Calibration cost cap for version 1:** 3 to 4 S/N bins, shipped reference fields only, about 1,000 injections per field per hunt, cost recorded in the table; per-patch injection in release 2 with its estimate in the plan. | Moon | Decided (19 Nov) |
| Q-510 | **R-23.** **First H4 error model:** A4 centroids of known rocks above S/N 10, cross-checked against Track's Eros fixtures. | Moon | Decided (19 Nov) |
| Q-511 | **R-24.** **Multi-day linking, the orbit fit and stacking (stages D and E) move to release 2** (V2 and fitter licences first). Release 1 H4: known rocks plus pairs. | Moon | Decided (Moon, 19 Nov 2026); wording corrected and confirmed by Atish (code owner), 20 Nov 2026 |
| Q-512 | **R-25.** **Held-out years** where possible, not required for Validated. | Moon | Decided (19 Nov) |
| Q-513 | **R-26.** **Download budget enforced before the run:** above 50 GB per hunt (a setting) the row needs a stated limit before Run is enabled. | Moon | Decided (19 Nov) |
| Q-514 | **R-27.** **Release 1 minimum:** HN-0, 1, 2, 3, 4b, 5, 6. A hunt's calibration ships in its own ticket; no separate "Validated" tickets. | Moon | Decided (19 Nov) |
| Q-515 | **R-28.** **Hubble and JWST archives** left out on purpose (small fields; Asteroid Hunters covers Hubble). | Moon | Decided (19 Nov) |
| Q-516 | **R-51.** **Second controls for R-31:** H2 stationary CatWISE sources with the same colours and magnitudes; H5 known inactive asteroids of similar brightness; H8 the same search with parallax and motion redrawn within their errors. A hunt with one control cannot be Validated. | Atish | Decided (Atish, code owner, 20 Nov 2026) |
| Q-517 | **R-52.** **Ambiguous pairs** (A17.4) are listed in the visible "Pairs: 1 night only (n)" section as "ambiguous pair · possible"; each possible carries a kind (`single_visit`, `pair`, `ambiguous_pair`) and "Show possible (n)" hides `single_visit` only (amends A18 as built). | Atish | Decided (Atish, code owner, 20 Nov 2026) |
| Q-518 | **R-53.** **Stale gate:** while its gate is stale (R-34) a Validated hunt shows as Experimental, "gate out of date", until the gate re-runs. | Atish | Decided (Atish, code owner, 20 Nov 2026) |
| Q-519 | **R-54.** **Bundle release split** (refines R-39, R-40): release 1 ships VOTable and ECSV with provenance tags, selection function, MOC, ADQL per cut, methods text, `provenance.json` and `cite.md`; the RO-Crate root, PROV export, DataLink and the ASCL entry come in release 2. | Atish | Decided (Atish, code owner, 20 Nov 2026) |
| Q-520 | **PD-3.** Rates on the row card: the value at the row's own expected signal-to-noise, with its interval. Amends A16.5 (area-search.md, "no single figure goes into a card"), Q-203 (1) and A16's "completeness only as the grid for the squares tested" **for that per-row value only**, and Q-203 (5) and A16.5's "for the square tested" because the value is an average over the reference fields, labelled as such (R-30); the ban stays for any overall catch rate, on a card, an announcement or the export headline. A18.11 to be amended to match at the sync. | Moon | Decided (Moon, 19 Nov 2026); wording corrected and confirmed by Atish (code owner), 20 Nov 2026 |
| Q-521 | **PD-5.** **Tag boundary.** A period, depth, motion or profile computed directly from measured points with its uncertainty is `measured`; anything needing a model or a catalogue parameter is `model_dependent`; classifier outputs are `derived`. Measured statistics still inherit the hunt's cuts (R-49). | Moon | Decided (Moon, 19 Nov 2026) |
| Q-522 | **PD-6.** The selection label drops its time estimate once hunts exist. | Moon | Decided (Moon, 19 Nov 2026) |
| Q-523 | **PD-11.** **Contract** of A22.7: `hunts` and `options` on `POST /v1/scans` defaulting to `["asteroids"]`; rows, ids after the merge, `rows_ready`; `seed` and `software`; the bundle and inject routes. Extends Q-470 and Q-471. | Moon | Decided (Moon, 19 Nov 2026) |
| Q-524 | **PD-12.** **Two lanes** owned by the scan job, with per-archive limits shared by both. Extends Q-470 (6). | Moon | Decided (Moon, 19 Nov 2026); Kevin to confirm feasibility in HN-1 |
| Q-525 | **PD-13.** **Wording** of A22.3.6. Extends A16.5. | Moon | Decided (Moon, 19 Nov 2026) |
| Q-526 | **PD-14.** **H4 first:** the audit and the every-run gate before any search hunt is Validated. | Moon | Decided (Moon, 19 Nov 2026) |
| Q-527 | **PD-15.** Owners of the tickets in A22.12. | Moon | Decided (Moon, 19 Nov 2026), under D-17; `app/sky/HuntMarkers.tsx` under Moon confirmed, as it is outside `app/sky/area/` (Q-406 (7)) |
| Q-528 | **PD-16.** **Determinism** on the CPU path only; the GPU path is tested for agreement within a tolerance; stored results name the path. Amends the determinism rule for GPU work. | Moon | Decided (Moon, 19 Nov 2026) |

## Hunt register (issue #221)

| ID | Decision | Owner | Status |
|---|---|---|---|
| Q-529 | **Hunt register values the spec does not state** (issue #221, [A22.7.1](../architecture/discovery-hunts.md#a2271-endpoints)): the ten points below. Kevin and Moon to confirm the wording before the picker (#225) shows it. | Kevin, Moon | Open (built) |

### Q-529 points

1. **Unbuilt hunts' code.** A hunt whose code is not merged is `disabled` with `hunt:<id>:not_built` (new code in A22.7.4) and version `0.0.0`.
2. **Unbuilt hunts' level.** They are level `off` ([A22.10.1](../architecture/discovery-hunts.md#a2210-calibration-and-proof): every other level requires merged code), as is H10 while it waits for its release. **Spec conflict:** the [A22.7.1](../architecture/discovery-hunts.md#a2271-endpoints) reply shape left `off` out of `level`, while the `Hunt` protocol of [A22.4.1](../architecture/discovery-hunts.md#a2241-the-hunt-interface-proposed) and A22.10.1 have it; the schema follows those two and A22.7.1 now lists it.
3. **H4's level** is `characterisation`. **Stated exception** (PR #234 review): [A22.10.1](../architecture/discovery-hunts.md#a2210-calibration-and-proof) requires the measurement's own check for this level, and the Gaia DR3 spectra check is not built yet. The level is kept until it is; Kevin and Moon to confirm, and to settle it before the picker (#225) reads `level`.
4. **H4's version** is `1.0.0`.
5. **`asteroids` title and summary** say only what runs today, Discovery as in A17. The predict-first stage, spectra and precovery (HN-5, HN-11) are not built, so the title is shorter than the A22.2 name until they are.
6. **`weight` of H2 and H9** is `light` (their catalogue stages). `weight` holds one value per hunt, but both also have heavy pixel stages ([A22.4.2](../architecture/discovery-hunts.md#a2242-jobs-and-scheduling-decided-r-9-extends-q-470-6-and-7)), so HN-1 lane scheduling must not rely on this field alone.
7. **Other values.** `weight` is `light` for H7 and H10, and H2's `kind` is `search`.
8. **Routes.** A route is listed only where A22.9 marks it verified and gives its URL (VSX only).
9. **Summaries** come from the mock-up, except `variables` (reworded to "checked against", A22.3.6), `asteroids` (point 5), `active_asteroids` (newly written) and `dark_companions` (names DPAC's table, from the PR #234 review).
10. **Releases** are short names taken from the A22.2 "Main data" column.

## Hunt row shape (issue #224)

| ID | Decision | Owner | Status |
|---|---|---|---|
| Q-530 | **Hunt row and list reply values the spec does not state** (issue #224, [A22.7.3](../architecture/discovery-hunts.md#a2273-the-row), [A22.7.6](../architecture/discovery-hunts.md#a2276-fixtures)): the ten points below. Moon to confirm before the results cards (HN-3) read them. | Moon | Open (built) |

### Q-530 points

1. **Tags.** Values in a hunt carry `measured`, `derived` or `model_dependent` only: [A22.8.1](../architecture/discovery-hunts.md#a2281-tags-per-kind-of-value) says nothing in a hunt is `artistic`, and lists no `inferred_from_analog` value.
2. **`provenance`** (the row and the list reply) is a list of `{keys, tag, source, release?, fetched_at?}`, one entry per group of values. A22.7.3 only says "per value, as A5.2". A test checks that every evidence key is in an entry with its own tag.
3. **Known-object matches.** Each `matches[]` item has `result` `none`, `match` or `error`; `error` has `fetched_at` null and makes the row `unchecked` ("not checked is not clean", [A22.3.6](../architecture/discovery-hunts.md#a2236-wording-rules-extends-a165)). A `match` names its `identifier`. The `tag` on a match is **required** (review of PR #238): [A22.8.1](../architecture/discovery-hunts.md#a2281-tags-per-kind-of-value) gives every match or non-match a tag, `derived`, but H4 keeps `model_dependent` (R-20), and every value carries one. `fetched_at` is null exactly when the result is `error` (A22.8.2), and the schema enforces that.
4. **Status rules in the schema** (from [A22.8.2](../architecture/discovery-hunts.md#a2282-rules)): a `candidate` needs at least one match, all `none`, and no failed check; a `recovery` needs a `match`; a `ruled_out` a failed check; an `unchecked` an `error`. `possible`, `unsure` and `measurement` have no extra rule. A22.8.2 also allows "ruled out by a match"; that is written as a failed check (for example a check of known objects with result `fail`) next to the match, so a `ruled_out` row always has a failed check to show as its reason.
5. **`row_id` letters** are tied to the hunt by the schema (V, W, P and D, T and K, A, M, R, X, B). A22.7.3 gives H7 (`transients`) no letter, so it has no rows until the spec gives it one.
6. **`totals`** have the five keys of the run record ([A22.7.2](../architecture/discovery-hunts.md#a2272-the-run-record-with-hunts)) and no count of measurements; a client counts rows with that status.
7. **`coverage`** is `{moc?, squares_covered?, squares_total?, not_covered[{square?, code}]}`; the three counts and the MOC are optional because pixel hunts and catalogue hunts report differently ([A22.5](../architecture/discovery-hunts.md#a225-shared-core), R-10).
8. **Hunt state in the list reply** is the A22.7.2 state list. The route serves rows only for a done hunt, so a failed, stopped or not covered hunt has `rows` empty and its reason in `missing`; a disabled hunt appears only in the register.
9. **Amends A22.7.1 (Moon to confirm).** A22.7.1 serves rows "for hunts that are done" and answers `409 hunt_not_done` otherwise. The list reply has a `state` field and nullable totals, and A22.7.6 asks for a failed and a not covered hunt in the fixture run, so the schema and the fixtures model a **200 reply with `rows` empty** for a failed, stopped or not covered hunt. If Moon keeps the 409, the failed and not covered examples move to the run-record fixture (HN-2) and `hunt-rows` keeps the done state only. Until then the real route and the fixtures differ for these states.
10. **Codes and coverage.** The form of `<where>` is Q-531 point 2; the schema accepts only the eight kinds of A22.7.4. A service that failed is "not searched" (A22.3.6): its `archive:<service>` code goes in `missing` only, never in `coverage.not_covered`, and a failed or not covered hunt has an empty `provenance` list because it holds no values.

## Hunt codes and errors (issue #222)

| ID | Decision | Owner | Status |
|---|---|---|---|
| Q-531 | **Hunt code and error shapes the spec does not state** (issue #222, [A22.7.4](../architecture/discovery-hunts.md#a2274-missing-and-refusal-codes-new-namespaces), [A22.7.1](../architecture/discovery-hunts.md#a2271-endpoints)): the five points below. Kevin and Moon to confirm. | Kevin, Moon | Open (built) |

### Q-531 points

1. **Segments** (`<release>`, `<service>`, `<catalogue>`, `<criterion>`) are lowercase `a-z`, digits and `_`, as `hunt-register.schema.json` already requires of a reason. The hunt that raises a code chooses their values (`<where>`: point 2).
2. **`not_covered`** is `hunt:<id>:not_covered:<where>:<reason>`: both segments are required and the reason is one of the four listed. `<where>` is `square_<index>` for a pixel hunt and `patch` for a catalogue hunt, which covers the whole patch (R-10); the builder and parser refuse anything else.
3. **Words** are in `shared/hunt-codes.json`: the proposed words of A22.7.4, with instance values as `{placeholders}`. A22.7.4 gives none for `no_sector` and `outside_footprint`, so they are `null`; the cards (#225, #226) must word them. A placeholder takes a readable value, never a code segment. Proposed sources: `{release}` the release name (as the register's `releases`), `{service}` and `{catalogue}` the readable name of the archive or catalogue, `{square}`, `{percent}` and `{count}` the plan's or run's coverage, `{criterion}` the hunt's selection function. No reply field holds `{why}` yet; the hunt that limits its sample must supply it.
4. **Error `detail`** of `hunt:disabled` names the hunt and the reason in plain words, never the code (Q-477).
5. **Order.** An empty list is `hunt:none`; an unknown id is reported before a disabled one.

## Frame limit and the should-be-seen sort (issue #223)

| ID | Decision | Owner | Status |
|---|---|---|---|
| Q-532 | **Frame limit and sort choices the spec does not state** (issue #223, [A22.9.4](../architecture/discovery-hunts.md#a2294-h4-known-rocks-spectra-and-precovery) A2 and A3): the eleven points below. Atish and Kevin to confirm before HN-5 reports the loss table. | Kevin, Atish | Open (built) |

### Q-532 points

1. **Estimator.** The limit is the noise of a PSF-weighted fit, F = 5 x 1e12 x Omega / sqrt(sum P²/V) µJy, the measurement stage A4 describes, not of Stage 2's 3 px aperture. The background is taken as known: no background-fit, confusion or flux-calibration term, so the limit can be optimistic.
2. **Masked pixels** are those of A17.2 (`dots.hardware_usable`; `OUTLIER` kept, Q-178). If the pixel at the position is masked there is no limit (`flagged_pixel`). Other masked pixels, and PSF pixels off the cutout, are left out of the sum, which makes the limit shallower; the share of PSF flux left out is reported (`unused_psf_fraction`). No threshold refuses on that share.
3. **PSF products** (checked on one QR2, one QR3 and one DR1 cutout from IRSA, 1 Dec 2026; [IRSA PSF tutorial](https://caltech-ipac.github.io/irsa-tutorials/spherex-psf/)). `EPSF` (pipeline 7): a table of pixel-integrated models, `OVSMPX` samples per pixel, read at native pixel centres by cubic convolution. `PSF` (pipeline 6): a cube of optical models, `OVERSAMP` samples per pixel, summed over each native pixel by area. Both are normalised to sum 1 over the stamp, so flux in wings outside it is not counted. The tutorial says that, unlike the older `PSF`, the ePSF is not an optical PSF.
4. **Zone.** The zone centre nearest the detector position (from `CRPIX1A`, `CRPIX2A`): `XCENTER`, `YCENTER` counted from 0; `XCTR_n`, `YCTR_n` taken as counted from 1 **[verify]**. A `PSF` header whose centres are not listed x-fastest is refused (`psf_header`), the [QR1/QR2 header error](https://irsa.ipac.caltech.edu/data/SPHEREx/docs/psfhdrerr.html). The notice describes the wrong order but names no keyword: that the error shows in `XCTR_n`, `YCTR_n` is **[verify]** (no uncorrected header was checked).
5. **Wavelength** is the cutout's `WCS-WAVE` value at the position, as issue #223 asks; A22.6 prefers the Spectral WCS product for science.
6. **Classes.** `should_be_seen` when the predicted magnitude is brighter than the 5σ limit; `marginal` down to 3σ (margin at least -0.55 mag) **[verify]**; else `too_faint`. The margin is limit minus predicted.
7. **Prediction input** (stage A1): an AB magnitude at the frame's wavelength at the rock's position, not a V magnitude, with its assumption.
8. **Never visible.** A rock is listed only when every one of its pairs is `too_faint`. A pair with no prediction or no limit is unsorted, with a reason, and keeps the rock off the list.
9. **Cache.** Q-20 strips `PSF` from cached cutouts, so a QR2 run needs `SX_CUTOUT_KEEP_PSF=1` (a new cache key) or every limit answers `psf_missing`. `EPSF` is not stripped; it is about 4 MB per cutout, against Q-20's size reason, so Kevin checks the cache size before QR3 or DR1 runs fill it.
10. **Old QR2 `PSF`.** The tutorial (read 8 Dec 2026) advises against using the `PSF` layer of pipelines before 7.0, and says it is safe to use the ePSF for those images instead, taken from the ePSF calibration files. As built, the limit still reads the cutout's own `PSF` for QR2: the calibration files are not fetched or read. To confirm before HN-5 reports the loss table.
11. **Gate input hash.** `snr_limit` and `snr_marginal` change the sort the H4 gate reads, so they belong in the gate's input hash (R-34, [A22](../architecture/discovery-hunts.md)). They are not in the area's `params_hash`; HN-5 wires them in.

## Run record and scan plan with hunts (issue #245)

| ID | Decision | Owner | Status |
|---|---|---|---|
| Q-533 | **Run and scan-plan shapes with hunts that the spec does not state** (issue #245, [A22.7.1](../architecture/discovery-hunts.md#a2271-endpoints), [A22.7.2](../architecture/discovery-hunts.md#a2272-the-run-record-with-hunts)): the nine points below. Kevin and Moon to confirm before HN-1 writes these records. | Kevin, Moon | Open (built) |

### Q-533 points

1. **Optional where, required inside.** `hunts`, `seed`, `software` and the new totals are optional. A hunt entry that is present has every field of the A22.7.2 example; `progress`, `calibration_id`, `compute_path`, `started_at`, `finished_at` and `error` are null when there is nothing to say. `error` is the `{code, detail}` of a failed square. A run or plan with `hunts` has `kind: discovery`, and the schema enforces it. **Validate replies with `jsonschema`, not `model_validate`:** the Pydantic models are looser (for example `"reason": null` passes) and cannot express the `if`/`then` rules.
2. **Shared shapes.** A run's hunt reuses the state, totals, selection, coverage and codes of the rows reply (Q-530), so `coverage.moc` is the A22.7.2 key. `totals` are numbers for a done hunt and all null otherwise (schema rule).
3. **Values.** `level` is the register's without `off`. `compute_path` is `cpu` or `gpu`. `seed` is an integer of 0 or more. `software` holds three non-empty strings. The new run totals are integers of 0 or more.
4. **Events.** The six hunt types require `hunt` and no other type may carry it. `unit` and `n_rows` belong to `hunt_unit_done` only, `unit` being the index of the chunk **counted from 0** and `n_rows` the rows that chunk gave; a hunt over squares writes one event per square (`unit` is the square number minus 1, so its events run 0 to `progress.total` minus 1), a catalogue hunt one chunk (`unit: 0`); `rows` to `rows_ready` only. The row-id letter rule of Q-530 point 5 is not repeated in `rows_ready`.
5. **Plan coverage** is `{moc_url}` or `{squares_covered, squares_total, not_covered[{square, code}]}`, never both, and null when not computed (a disabled hunt). Squares are numbered from 1, as the plan's squares. **The coverage percentage** of the picker (A22.3.2, `{percent}` in `hunt-codes.json`) is the optional `covered_fraction` (0 to 1) of the `{moc_url}` shape, which the backend computes from the MOC, so the client never reads it; for the squares shape it is `squares_covered / squares_total`.
6. **Plan nulls.** `sample` is null when no sample was sized; `sample.expected_rows`, `estimate_s` and `download_bytes` are null when not known (offline, R-17). `sources` are release names.
7. **`reason`** is a `hunt:` code, required for `partial`, `not_covered` and `disabled`, and allowed on `ready` (for example `sample_limited`).
8. **`options`** of `POST /v1/scans` is a request field with no schema yet; HN-1 defines it.
9. **Fixtures.** `run.json` holds the eight hunts that have rows replies, with `square_started` and `square_done` events for squares 1 to 4 inside the `asteroids` window; the other square hunt (`ir_excess`) has its unit events only, as the run's squares are set once. Both square hunts cover 4 of 4 squares in the run, the plan and the rows fixture. A disabled hunt cannot run, so it is in `plan.json` and the register only. The rows fixtures' positions and square numbers are per-hunt placeholders from #224 and do not lie in the run's region. Squares that a not covered part names are numbered from 1, as the run's and the plan's (`active_asteroids` of #224 counted from 0 and is renumbered).

## Calibration table (issue #251)

| ID | Decision | Owner | Status |
|---|---|---|---|
| Q-534 | **Calibration table and route shapes the spec does not state** (issue #251, [A22.10.4](../architecture/discovery-hunts.md#a22104-the-calibration-table), [A22.7.1](../architecture/discovery-hunts.md#a2271-endpoints)): the seven points below. Kevin and Moon to confirm before HN-4 writes a table. | Kevin, Moon | Open (built) |

### Q-534 points

1. **Required keys.** Every key of the A22.10.4 example is required, `threshold`, `gate`, `cost`, `method` and `provenance` too. Only `purity.held_out` (R-25) and `fields[].sectors` are optional.
2. **Closed lists.** `scope` is `reference_fields` or `patch`; `gate.kind` is `reference_fields`, `fixture` or `every_run` (R-15); `completeness[].interval` is `wilson`, `jeffreys`, `agresti_coull` or `clopper_pearson` (R-29); `provenance.tag` is `model_dependent` only ([A22.8.1](../architecture/discovery-hunts.md#a2281-tags-per-kind-of-value)), with an `assumption`.
3. **Open shapes.** `curve.params` is a set of named numbers, as the names depend on the form. `fields[].moc` is a string whose form HN-4 chooses. `fields[].epochs` is the first and last date; TESS sectors may be listed beside them.
4. **One control** (R-31): `controls` takes one entry or more, and `false_rate_range` then has both ends equal.
5. **No table** answers 404 with `error` the code `hunt:<id>:calibration:none` and `detail` its words in `shared/hunt-codes.json`. It is not a new row in that file's `errors` list. This also covers a hunt that is not built (version `0.0.0`).
6. **A shipped file that is wrong** (schema, another hunt or version, `scope` not `reference_fields`, a rate outside its interval or not `n_recovered / n_injected` (to 4 decimals), a `false_rate_range` end that is not the lowest or highest of the controls' `n_false / n_searched`, `fields[].epochs` out of order, a repeated `axes[].key` or `covariates[].key`, a bin off the axes, axis edges that do not increase, a reversed range, a count larger than its total, two different range ends with one control, `NaN` or infinity) is a server error (500), never sent. The register then lists `calibration: null` for that hunt and logs it, so one bad file does not remove the register.
7. **Register.** `GET /v1/hunts` fills `calibration` `{id, measured_at}` from the shipped table of the running version. The synthetic table of `shared/fixtures/hunts/variables/` is served by the dev fixture server only.

## Hunt picker (issue #225)

| ID | Decision | Owner | Status |
|---|---|---|---|
| Q-535 | **Hunt picker choices the spec does not state** ([A22.3.2](../architecture/discovery-hunts.md#a2232-step-2-choose-what-to-run-new-card), `frontend/src/app/area/hunts/`): the eight points below. Moon to confirm before HN-3 wires the card, and to settle the point 2 clash first. | Moon | Open (built) |

### Q-535 points

1. **Time rule in the frontend.** A22.3.2 says the backend computes the estimate, and that ticking changes it with no new request. The plan has per-hunt `estimate_s` only, so the picker adds them by the rule (heavy total, plus the light work that does not overlap it) with two `[verify]` factors taken from the mock-up (contention 1.1, floor 0.1; `huntEstimate.ts`). HN-1 should return the factors or a per-set estimate; until then the number is the mock-up's rule, not a measurement. **The estimate is low when H2 or H9 is ticked:** the rule splits lanes by `weight` alone, and both are `light` although they have heavy pixel stages (Q-529 point 6).
2. **Clash with Q-529 point 3.** Q-529 says H4's `characterisation` level must be settled before the picker reads `level`. The picker reads it, and H4 ("Known rocks") is shown under Characterisation, not Validated, until Kevin and Moon settle it; if the level changes, the group changes with it and nothing else.
3. **Level `off` search hunts** (not built, Q-529 point 2) sit in a fifth group, "Not available yet", after Context; an `off` hunt of kind context or characterisation sits in its own kind's group, as the mock-up draws H10. A22.3.2 lists four groups.
4. **State words of a row that cannot be ticked:** "not here" when the plan says `not_covered`, "not yet" otherwise (the plan has no date, so the mock-up's "after 2 Dec" is not drawn).
5. **Words for the two reasons A22.7.4 leaves open** (Q-531 point 3): `no_sector` reads "No observing sector." and `outside_footprint` "Outside the survey footprint.", in the shape of the other `not_covered` lines. A reason whose placeholder has no readable value (`{service}`, `{catalogue}`, `{criterion}`, a release not in the register) reads as generic words, never the code segment (Q-477). **A row that can be ticked never says "not available"** (A22.3.2 point 4): `sample_limited` reads "The sample is limited in this patch." as a warning, because the criterion (`{criterion}`, `{why}`) is not in the plan fields used here (the code's segment is not readable words, and `sample.selection` is the whole selection function, not the limit): the follow-up in point 6 must show the stated criterion on the row (A22.3.6), and an `archive` or `known_check` reason it cannot word shows no status line. A code is kept in `data-code` only when the plan sent it; the Experimental words are shown without one. The picker's words are in `pickerWords.ts` (`huntWords.ts` is the results card's, issue #226).
6. **The plan's `hunts[]` types** (`huntsApi.ts`) are written by hand from the A22.7.1 text. D-18 says frontend types come from the schemas: a follow-up (after #253, which is merged) imports the generated plan types from `@/contract` and builds `FIXTURE_PLAN` from `shared/fixtures/hunts/plan.json`, which also brings `sample`, the `{moc_url}` coverage variant and the run-level `estimate_s`. The follow-up must also derive the partial-coverage percent for a catalogue hunt from `covered_fraction` (`round(100 * (1 - covered_fraction))`; the picker already does this by hand, and takes the gap code from the plan's `reason`, because `ScanMocCoverage` has no `not_covered[]`). It is to be ticketed on its own (draft only, not created here). A row with `estimate_s` null says "Size not known offline." (R-17) and Time and Download read "not known offline". The 50 GB budget and a stated limit (R-26) and "gate out of date" (R-34, drawn in mock-up 2b) are not built: the plan has no field for them.
7. **New plan, new ticks.** After "Select again" a new plan starts from its own default ticks, not the old ones.
8. **Mock-up 2b** (`mockup/discovery-hunts.html`) draws the phone width, nothing ticked, "not here" (a 0% covered row, outside the survey footprint), a Characterisation group, size unknown and the stale gate. It awaits Atish's or Moon's OK.

## Bundle files (issue #248)

| ID | Decision | Owner | Status |
|---|---|---|---|
| Q-536 | **Bundle files `provenance.json`, `method.md` and `cite.md`: shapes the spec does not state** ([A22.7.5](../architecture/discovery-hunts.md#a2275-export-formats-and-the-reproducibility-bundle), R-39, R-40): the six points below. Atish and Kevin to confirm before HN-4 wires the writer into the export. | Kevin, Atish | Open (built) |

### Q-536 points

1. **The query log is an input, not part of the run.** The run record has no external-query log and no cache keys (A22.7.2), and the schema is not changed. `core/hunts/bundle_provenance.py` takes a list of `ExternalQuery` (`url`, `params`, `fetched_at`, `cache_key`, and `hunt` or null) as a separate argument. Where the real log comes from (the hunt engine, HN-1 and HN-4) is not decided here; with no list, `provenance.json` has an empty `external_queries` and says so in `missing`. Queries are sorted by `fetched_at`, URL, cache key and hunt, so the order given does not matter. **The calibration tables are an input too** (a map from calibration id to table): the run holds only the id (A22.7.2), and the controls that `method.md` describes (each control run, its false hits and searched count, the false-hit rate range) are in the table. A hunt whose table is not given, or is another hunt's, has its id named without controls and is listed in `missing`.
2. **Determinism.** The files read no clock. Keys are sorted, JSON uses two-space indent, every file is UTF-8 with one final newline.
3. **Templates.** `method.md` is filled from `backend/assets/hunts/<id>/method.md.tmpl` (`string.Template`), one per hunt, never by a language model. A failed or not covered hunt states that it gave no result; a hunt with no template or not in the register gets one line saying so and is listed in `missing`. A fixture run, or a register title that starts "Synthetic fixture", is marked synthetic.
4. **Texts come from the repo only.** Acknowledgement texts are in `backend/assets/hunts/archives.json` (verbatim from `NOTICE.md`, a test checks that), a hunt's method papers in `backend/assets/hunts/<id>/references.json` (named in its A22.9 sheet), tool and archive papers from `CITATION.cff`, and the astropy version from `backend/uv.lock`. `archives.json` is keyed by the release names the register uses, so "Gaia" and "WISE" are entries of their own: a release the register does not date (no "DR3", no "AllWISE") cites only what holds for every release (the mission paper and the acknowledgement) and lists the missing release paper or dataset DOI. A reference with no DOI in the repo (most of the sheets give only an arXiv id), a release with no acknowledgement text (ZTF, TESS, DECam, unWISE, unTimely), the QR3 dataset DOI, astroquery (not pinned in the lockfile and absent from `CITATION.cff`) and the tool's own release DOI are left out of `cite.md` and listed under "Not cited" and in `provenance.json` `missing`.
5. **PyYAML.** `CITATION.cff` is read with PyYAML, which astropy brings in; it is not a direct dependency of the backend.
6. **Out of scope** (R-54, Q-519: release 2, or other tickets): `rows.vot`, `rows.ecsv` (#227), `selection.json`, the MOC, the zip route, RO-Crate, PROV, DataLink, the Zenodo DOI and the ASCL entry.

## H8 sample (issue #228)

| ID | Decision | Owner | Status |
|---|---|---|---|
| Q-537 | **H8 sample choices the spec does not state** ([A22.9.8](../architecture/discovery-hunts.md#a2298-h8-runaway-stars) steps 1 and 2, [A22.5](../architecture/discovery-hunts.md#a225-shared-core) step 2, R-6; issue #228): the eleven points below. Points 4, 7 and 11 follow his review of PR #260; points 1 to 3 and the tag in point 6 were decided by Atish on 12 Dec 2026 (PR #263). | Atish | Decided (Atish, 12 Dec 2026; built) |

### Q-537 points

1. **The zero-point library is LGPL.** `gaiadr3-zeropoint==0.1.0` (LGPL-3.0-or-later, 22 months old) is pinned in `backend/pyproject.toml` **provisionally**, because D-41 allows GPL only as an optional plugin and says nothing about LGPL. It installs with the pinned `numpy` 2.5.4 and `astropy` 8.0.2 (checked 10 Dec 2026) and depends on `numpy` only. **Atish decides:** (a) accept LGPL in the default install, or (b) no LGPL, and the correction is written from the published coefficient tables in a later change. The correction sits behind one function (`zero_points` in `core/hunts/runaways/sample.py`), so (b) replaces that function only. **Decided (Atish, 12 Dec 2026, PR #263):** **(a)**, LGPL is accepted in the default install as an unmodified, pinned dependency. LGPL adds obligations only to whoever distributes a modified copy of the library, and it is OSI-approved, so it meets the Space Apps terms. This amends D-41: GPL stays an optional plugin only; LGPL is allowed. The library's age and its numpy 2 scalar bug are a maintenance risk, contained behind `zero_points`.
2. **Excess astrometric noise.** A22.9.8 says "no excess astrometric noise" without a number. The first version cut on `astrometric_excess_noise_sig <= 2` (Gaia's own significance of the excess). **Measured per cut on the Pleiades box** (1 x 1 deg at 56.75, +24.12; IRSA, 10 Dec 2026; the table follows the points): the excess-noise cut alone takes the stars brighter than G = 13 from 177 to 5, and those brighter than G = 12 from 120 to 0, including every G < 13 star with `bp_rp` < 0.5 (27 to 0). RUWE removes about a quarter of them and parallax over error almost none. So the excess-noise cut is the one that removes the bright stars this hunt looks for. **Decided (Atish, 12 Dec 2026, PR #263):** **drop the `astrometric_excess_noise_sig` cut** and let RUWE < 1.4 (already applied) stand for "no excess astrometric noise" in A22.9.8. Gaia's attitude and calibration errors give almost every star brighter than about G = 13 some excess noise, so the cut removes bright stars as a class rather than bad fits [verify: Lindegren et al. 2018 and 2021 on the bright-star noise floor; RUWE as the Gaia team's recommended quality measure]. `astrometric_excess_noise` and its significance stay on each row as `measured` columns, so nothing is hidden. Built: the cut is out of `runaways/config.py`, and both columns are on each sample and selection row.
3. **Bright blue stars.** "Bright" is G below 13 (A22.9.8 step 2: G 11 to 13). "Blue" is `bp_rp` below 0.5, and a star with no colour counts as possibly blue (the 0.5 is an assumption). They get the `bright_blue` flag. **No error factor is applied:** the spec gives none and none is sourced yet, so `parallax_error_used_mas` equals the published error, and the choice is stated as "not decided" in the selection function (`pending_decisions`, `config.pending()`), as Atish asked on PR #260. Candidate sources, neither checked: El-Badry, Rix & Heintz 2021 (MNRAS 506, 2269) and Maiz Apellaniz 2022. Atish to confirm the colour limit and, later, the factor. **Decided (Atish, 12 Dec 2026, PR #263):** `bp_rp` below 0.5 is confirmed for the `bright_blue` flag. The factor is still not decided, and the ticket that sources it checks whether the colour condition is needed at all: El-Badry, Rix & Heintz 2021 may find the error underestimate depends on magnitude and RUWE rather than colour [verify].
4. **No silent cap (R-6).** A count query comes first. A patch whose count is over 100,000 stars (`ROW_LIMIT`, sized to one synchronous TAP call; an assumption) is refused with `hunt:runaways:sample_limited:row_limit`, never truncated, and the data query is not sent. A data reply that reaches the one-over bound the count said it could not is refused the same way, never returned cut off. **For Q-531's owner:** `sample_limited` is used here for a refusal that returns no stars, whereas A22.7.4 and R-6 mean a sample limited by a stated criterion that is still returned; fine for now, since nothing is silently capped.
5. **The zero-point where it cannot be computed.** The library is called with `_warnings=False`, which answers NaN outside its range; the default clips to the edge of the range and only warns. A star with no zero-point keeps its published parallax, has no corrected parallax and carries `zero_point_not_applied`; no zero is filled in. On real patches 34 of 117 (Orion, 0.5 deg) and 52 of 1,014 (Pleiades, 1 deg) stars got none, mainly 6-parameter solutions whose pseudocolour is outside 1.24 to 1.72. The library fails on Python scalars with numpy 2, so the code always passes arrays. The star counts in this point were measured with the excess-noise cut, since dropped (point 2).
6. **Tags (A22.8.1).** Gaia's own values are `measured`, and so is `parallax_error_used_mas`, which is the published error until a sourced factor widens it (then it is `model_dependent`, since the factor is an empirical fit; Q-521). **Decided (Atish, 12 Dec 2026, PR #263):** the `measured` tag is confirmed while the value equals the published error. The zero-point and the corrected parallax are `model_dependent` (they rest on the Lindegren et al. 2021 fit). The flags are `derived`.
7. **The patch as a polygon, and the two mirrors.** The area box is a rectangle on the gnomonic plane (Q-400 (1)), so its edges are great circles and its four corners as an ADQL `POLYGON` select exactly the box, across RA = 0 too. The corners are listed counter-clockwise "when viewed from the origin toward the sky" as DALI 1.1 asks (south-west, north-west, north-east, south-east; east is left on the sky); the first version listed them clockwise, which both archives accepted with the same counts. **ESA's earlier timeout was not the order:** a bare `POLYGON` timed out on ESA (about 100 s) in either order, while a `CIRCLE` answers in 3 s. The ESA query therefore carries an enclosing `CIRCLE` (the box centre, the largest centre-to-corner distance plus 0.0001 deg) before the polygon (4 to 9 s, the same counts as IRSA: 9, 117, 1,014). **IRSA refuses two spatial conditions** in one query ("Invalid or unsupported ADQL"), so the circle goes to ESA's table only. IRSA answered a 0.5 deg and a 1 deg box in 12 to 18 s. Both mirrors were tested alone: the counts match on 0.1, 0.5 and 1 deg boxes. The star counts in this point were measured with the excess-noise cut, since dropped (point 2).
8. **The parallax-over-error cut uses the published parallax**, before the zero-point (the cut is in the archive's query; the correction is applied after). A star near the limit can move across it.
9. **The two mirrors round differently.** IRSA writes `ruwe` to 3 decimals and `parallax` to 4; ESA writes full precision. A star at a cut (RUWE 1.4004) can pass on one mirror and not the other. The cache key does not name the mirror; the table and URL are stored with the reply and returned in the sample (`table`, `tap_url`).
10. **The `archive` words fit pixel hunts.** `shared/hunt-codes.json` says "{service} archive not reachable. {count} squares not searched.", but H8 searches no squares (R-10). Not changed here; a follow-up for Q-531's owner.
11. **A count that disagrees with the rows.** If the data query answers a different number of stars than the count query, the stars are returned with `count_matches` false and `hunt:runaways:sample_limited:count_mismatch` in `missing` (an existing namespace, so no change to the shared codes or schemas; a dedicated code may suit Q-531's owner better). The sample records which mirror table answered each query (`count_table` and `table`), since they can differ. `count_matches` is `None` only when the count query failed or the patch was refused; a patch with no star and a count of 0 gives `true`.

#### Q-537 point 2: counts per cut (Pleiades box, 1 x 1 deg at 56.75, +24.12; IRSA `gaia_dr3_source`, 10 Dec 2026)

| Cuts applied | Stars | G < 13 | G < 12 | G < 13 and bp_rp < 0.5 |
|---|---|---|---|---|
| none | 8,530 | 177 | 120 | 27 |
| RUWE | 7,093 | 133 | 91 | 15 |
| parallax / error | 1,415 | 172 | 116 | 26 |
| excess noise | 6,995 | 5 | 0 | 0 |
| RUWE + parallax / error | 1,303 | 132 | 90 | 15 |
| RUWE + excess noise | 6,278 | 5 | 0 | 0 |
| parallax / error + excess noise | 1,014 | 5 | 0 | 0 |
| all three | 1,014 | 5 | 0 | 0 |

## H8 speeds and selection (issue #229)

| ID | Decision | Owner | Status |
|---|---|---|---|
| Q-538 | **H8 speed and selection choices the spec does not state** ([A22.9.8](../architecture/discovery-hunts.md#a2298-h8-runaway-stars) steps 3 and 4, R-43; issue #229, `core/hunts/runaways/`): the six points below. Decided by Atish on 12 Dec 2026 (PR #263): points 1 to 5 as built, point 6 changed. | Atish | Decided (Atish, 12 Dec 2026; built) |

### Q-538 points

1. **Assumed values** (`runaways/config.py`, hunt version 0.2.0).
   - **Galaxy model.** The constants are fit A5 of Reid et al. 2019 (ApJ 885, 131, Table 3): R0 = 8.15 kpc, circular speed 236 km/s, solar motion (U, V, W) = (10.6, 10.7, 7.6) km/s. The rotation curve is taken as flat and the Sun as lying in the plane. The fit's source streaming motions are not applied. The errors of these constants and the correlations between Gaia's astrometric quantities are not propagated.
   - **Significance.** R-43 asks for significance (speed / error) and gives no number. A candidate needs 3 or more, and no source sets this limit. The speed itself must be strictly above 25 km/s (2D) or 30 km/s (3D).
   - **Upper main sequence.** Absolute G below 1.0, with no extinction correction, and `bp_rp` below 0.5. A star with no G or colour cannot be a candidate and is counted (`n_without_colour`).
   - **Fast stars.** The threshold is the median plus 5 x 1.4826 x the median absolute deviation of the patch's 2D peculiar speeds. A patch with fewer than 20 stars with a speed (assumed), or with a zero deviation, gets no fast list, and the reason is recorded.
   - The other assumed values in the file belong to the sample and are in Q-537 points 2 to 4.
   - **Decided (Atish, 12 Dec 2026, PR #263):** all accepted as assumptions. Because there is no extinction correction, the magnitude and colour box also excludes reddened OB stars near the plane, where most runaways are (about 1 mag of A_V moves BP-RP by about 0.4 and M_G by about 0.8); the warnings say so. A later change may use Gaia DR3's `ag_gspphot` and `ebpminrp_gspphot` where they exist [verify that both mirrors serve them].
2. **Distance is 1/parallax for now**, with the zero-point corrected parallax where there is one, and a range from the 16th and 84th percentiles of the draws. A22.9.8 step 2 asks for Bayesian distances (Bailer-Jones, under "Data in"); they are not built. **Decided (Atish, 12 Dec 2026, PR #263):** accepted for this PR. Bayesian distances are a must-fix before the trace-back (HN-6) reads the candidates; the cheapest route is probably a join on the published Bailer-Jones table rather than computing them [verify which mirrors serve it].
3. **Speeds are tagged `model_dependent`**, following Q-521 and A22.8.1 ("a speed from motion and parallax"). Issue #229 and the rows in `shared/fixtures/hunts/runaways/` say `derived`; neither is changed here. The Output line of A22.9.8 now says `model_dependent`. **Decided (Atish, 12 Dec 2026, PR #263):** confirmed; the fixtures are retagged in a follow-up.
4. **Fast stars need no significance and use the 2D speed only**, even when a radial velocity exists. A star moving mostly along the line of sight is therefore missed from the fast list. **Decided (Atish, 12 Dec 2026, PR #263):** accepted; the fast list is a secondary view.
5. **Blue horizontal-branch halo stars can pass as candidates**, since they fall inside the colour and magnitude box. The selection says so in its warnings; no cut removes them. **Decided (Atish, 12 Dec 2026, PR #263):** accepted; the trace-back (HN-6) removes them in practice, since a halo star does not trace back to a young cluster.
6. **Which cuts apply with a radial velocity.** The first version cut only the 3D speed and its significance, so a noisy radial velocity could drop an upper-main-sequence star that passes the 2D cuts. **Decided (Atish, 12 Dec 2026, PR #263):** **changed: a star is a candidate if it passes the 2D cuts or the 3D cuts.** The 2D peculiar speed is a lower bound on the 3D one, so a noisy radial velocity cannot make a star that is significantly fast in 2D slower; it only makes the 3D figure uncertain. Such a star stays a candidate and carries a per-row flag instead of being dropped; the count stays. Built: the row field is `passed_2d_failed_3d` (`model_dependent`), the count `n_passed_2d_failed_3d`.

## Selection function and coverage MOC (issue #247)

| ID | Decision | Owner | Status |
|---|---|---|---|
| Q-539 | **`selection.json` and `coverage.moc.fits`: what the spec does not state** ([A22.7.5](../architecture/discovery-hunts.md#a2275-export-formats-and-the-reproducibility-bundle), [A22.5](../architecture/discovery-hunts.md#a225-shared-core); issue #247): the eight points below. Atish to confirm point 2, which departs from the ticket's wording. | Atish | Open (built) |

### Q-539 points

1. **One pair of files per hunt.** `backend/app/core/hunts/bundle_selection.py` writes `<hunt>/bundle/selection.json` and `coverage.moc.fits` from the run record, the register and, for H8, its `Sample`. The shape is `shared/schemas/hunt-selection.schema.json` (`hunt-selection/1`): every key is always present, and every unknown is null or empty with its own `"<file>: <reason>"` line in `missing`, beside the hunt codes. `mocpy` 0.21.0 is pinned. It computes no coverage from archives, reads no clock and makes no network call.
2. **The area of the MOC.** A pixel hunt (its coverage counts squares) searched the union of its covered squares. A catalogue hunt searched the whole patch, so its MOC is the run's `region` box, not the run's squares, which are padded and reach about 7% past the 3 degree fixture patch ([A22.5](../architecture/discovery-hunts.md#a225-shared-core) step 1, Q-497; the ticket says "from the patch's squares"). Depth is 14 (cells of about 13 arcsec); every cell an edge touches is included, so the MOC can reach past the box by up to one cell.
3. **No MOC rather than a wrong one.** None is written, `coverage.moc` is null and `missing` says why, when: the hunt's state is not `done`; a part of the `patch` is not covered (the run holds no shape for it); a service failed (`archive:`); the sample is incomplete (a `Sample` with any `missing`, or `sample_limited:row_limit` / `:count_mismatch` in the run record, with or without a `Sample`; any other `sample_limited` criterion is a stated limit on a searched area); a pixel hunt's (`asteroids`, `ir_excess`, `active_asteroids`, `slow_movers`) coverage does not count its squares; or a pixel hunt's square counts do not agree with the run and its not-covered list, or no square is covered. For `asteroids` only, a square the run did not finish and that is not listed as not covered also means no MOC. So `cold_worlds` in the fixture ships none.
4. **Cuts.** Each cut has `name`, `op`, `value`, `adql`, `tap_url`, `release`, `tag`, `formula` and `source`. The tag is `derived` (a rule applied to measured values); its `formula` is the ADQL when there is one, else the cut written out. The run record gives no ADQL, TAP URL or release, so they are null and listed. With a `Sample`, its cuts come first (`op` null, the operator is in the ADQL), then the run record's cuts it does not hold (names match as `key`, `key_min` or `key_max`); the same cut with two values, or bounding the other side (`gt` against `<`; an operator such as `eq` or `between` cannot be matched), is refused. `adql` is the clause sent when `queries` lists a query; with no query it is the clause the hunt defines, and `source` says "sample definition", not "sample query".
5. **Limits and quality flags** come from an explicit table of cut names (`CUT_KINDS`: magnitude, signal-to-noise, quality, other); no suffix is read. A name not in the table is listed. `required_quality_flags` are the quality cuts when a `Sample` is given, otherwise null.
6. **Queries** list only what is known to have been sent: the count query and the sample query of a `Sample`. A `Sample` keeps no URL or time for the count query (null), and a failed archive call leaves none.
7. **Published selection function:** `applied` is false and `name` null unless the caller names one. None is applied today.
8. **Gaps left.** Only H8 has a `Sample`, so the other hunts list no ADQL. With a `Sample`, the H8 speed and selection thresholds (`config.selection_cuts()`, [A22.9.8](../architecture/discovery-hunts.md#a2298-h8-runaway-stars) steps 3 and 4) are cuts too: they are applied after the query, so their ADQL, TAP URL and release are null. They are read from the current config, so a `Sample` of another hunt version is refused. The zip route and the engine that calls the writer are other tickets.
