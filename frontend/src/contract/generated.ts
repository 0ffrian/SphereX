// GENERATED from shared/schemas/ by scripts/generate-contract.js (D-18). Do not edit.
// Hand-written helpers sit next to this file; import from "@/contract".

/**
 * R3.2 and D-04.
 */
export type ObjectType =
  | 'asteroid_shape'
  | 'asteroid_procedural'
  | 'comet'
  | 'brown_dwarf'
  | 'brown_dwarf_binary'
  | 'star_mira'
  | 'star_ttauri'
  | 'star'
  | 'candidate'
  | 'planet_rocky'
  | 'planet_water'
  | 'gas_giant'
  | 'nebula'
  | 'nova';
/**
 * Tagged value (R3.1) holding a number.
 */
export type TVNumber = {
  /**
   * null = unknown, never a guess.
   */
  value: number | null;
  err?: number | Pair;
  tag: Tag;
  source: string;
  /**
   * Required, non-blank, when tag is derived.
   */
  formula?: string;
  /**
   * Required, non-blank, when tag is model_dependent.
   */
  assumption?: string;
};
/**
 * @minItems 2
 * @maxItems 2
 */
export type Pair = [number, number];
/**
 * The five provenance tags (R3.1, D-02).
 */
export type Tag = 'measured' | 'derived' | 'model_dependent' | 'inferred_from_analog' | 'artistic';
/**
 * Tagged value (R3.1) holding a number.
 */
export type TVNumber1 = {
  /**
   * null = unknown, never a guess.
   */
  value: number | null;
  err?: number | Pair;
  tag: Tag;
  source: string;
  /**
   * Required, non-blank, when tag is derived.
   */
  formula?: string;
  /**
   * Required, non-blank, when tag is model_dependent.
   */
  assumption?: string;
};
/**
 * Tagged value (R3.1) holding a number.
 */
export type TVNumber2 = {
  /**
   * null = unknown, never a guess.
   */
  value: number | null;
  err?: number | Pair;
  tag: Tag;
  source: string;
  /**
   * Required, non-blank, when tag is derived.
   */
  formula?: string;
  /**
   * Required, non-blank, when tag is model_dependent.
   */
  assumption?: string;
};
/**
 * Tagged value (R3.1) holding a number.
 */
export type TVNumber3 = {
  /**
   * null = unknown, never a guess.
   */
  value: number | null;
  err?: number | Pair;
  tag: Tag;
  source: string;
  /**
   * Required, non-blank, when tag is derived.
   */
  formula?: string;
  /**
   * Required, non-blank, when tag is model_dependent.
   */
  assumption?: string;
};
/**
 * Tagged value (R3.1) holding a string.
 */
export type TVString = {
  /**
   * null = unknown, never a guess.
   */
  value: string | null;
  err?: number | Pair;
  tag: Tag;
  source: string;
  /**
   * Required, non-blank, when tag is derived.
   */
  formula?: string;
  /**
   * Required, non-blank, when tag is model_dependent.
   */
  assumption?: string;
};
/**
 * Tagged value (R3.1) holding an RGB triple.
 */
export type TVRgb = {
  /**
   * null = unknown, never a guess.
   */
  value: Triple | null;
  err?: number | Pair;
  tag: Tag;
  source: string;
  /**
   * Required, non-blank, when tag is derived.
   */
  formula?: string;
  /**
   * Required, non-blank, when tag is model_dependent.
   */
  assumption?: string;
};
/**
 * An RGB triple or a 3-vector.
 *
 * @minItems 3
 * @maxItems 3
 */
export type Triple = [number, number, number];
/**
 * Tagged value (R3.1) holding a number.
 */
export type TVNumber4 = {
  /**
   * null = unknown, never a guess.
   */
  value: number | null;
  err?: number | Pair;
  tag: Tag;
  source: string;
  /**
   * Required, non-blank, when tag is derived.
   */
  formula?: string;
  /**
   * Required, non-blank, when tag is model_dependent.
   */
  assumption?: string;
};
/**
 * Tagged value (R3.1) holding a number.
 */
export type TVNumber5 = {
  /**
   * null = unknown, never a guess.
   */
  value: number | null;
  err?: number | Pair;
  tag: Tag;
  source: string;
  /**
   * Required, non-blank, when tag is derived.
   */
  formula?: string;
  /**
   * Required, non-blank, when tag is model_dependent.
   */
  assumption?: string;
};
/**
 * Tagged value (R3.1) holding a number.
 */
export type TVNumber6 = {
  /**
   * null = unknown, never a guess.
   */
  value: number | null;
  err?: number | Pair;
  tag: Tag;
  source: string;
  /**
   * Required, non-blank, when tag is derived.
   */
  formula?: string;
  /**
   * Required, non-blank, when tag is model_dependent.
   */
  assumption?: string;
};
/**
 * Tagged value (R3.1) holding a number.
 */
export type TVNumber7 = {
  /**
   * null = unknown, never a guess.
   */
  value: number | null;
  err?: number | Pair;
  tag: Tag;
  source: string;
  /**
   * Required, non-blank, when tag is derived.
   */
  formula?: string;
  /**
   * Required, non-blank, when tag is model_dependent.
   */
  assumption?: string;
};
/**
 * Tagged value (R3.1) holding a number.
 */
export type TVNumber8 = {
  /**
   * null = unknown, never a guess.
   */
  value: number | null;
  err?: number | Pair;
  tag: Tag;
  source: string;
  /**
   * Required, non-blank, when tag is derived.
   */
  formula?: string;
  /**
   * Required, non-blank, when tag is model_dependent.
   */
  assumption?: string;
};
/**
 * Tagged value (R3.1) holding a number.
 */
export type TVNumber9 = {
  /**
   * null = unknown, never a guess.
   */
  value: number | null;
  err?: number | Pair;
  tag: Tag;
  source: string;
  /**
   * Required, non-blank, when tag is derived.
   */
  formula?: string;
  /**
   * Required, non-blank, when tag is model_dependent.
   */
  assumption?: string;
};
/**
 * Tagged value (R3.1) holding a pair of numbers.
 */
export type TVPair = {
  /**
   * null = unknown, never a guess.
   */
  value: Pair | null;
  err?: number | Pair;
  tag: Tag;
  source: string;
  /**
   * Required, non-blank, when tag is derived.
   */
  formula?: string;
  /**
   * Required, non-blank, when tag is model_dependent.
   */
  assumption?: string;
};
/**
 * Tagged value (R3.1) holding a 3-vector.
 */
export type TVVec3 = {
  /**
   * null = unknown, never a guess.
   */
  value: Triple | null;
  err?: number | Pair;
  tag: Tag;
  source: string;
  /**
   * Required, non-blank, when tag is derived.
   */
  formula?: string;
  /**
   * Required, non-blank, when tag is model_dependent.
   */
  assumption?: string;
};
export type CometEpoch = '2025-08' | '2025-12';
/**
 * Tagged value (R3.1) holding a sampled path: rows of [JD TDB, x, y, z (au), vx, vy, vz (au/day)], heliocentric ICRF (Q-261).
 */
export type TVTrack = {
  /**
   * null = unknown, never a guess.
   */
  value:
    | [
        [number, number, number, number, number, number, number],
        [number, number, number, number, number, number, number],
        ...[number, number, number, number, number, number, number][],
      ]
    | null;
  tag: Tag;
  source: string;
  /**
   * Required, non-blank, when tag is derived.
   */
  formula?: string;
  /**
   * Required, non-blank, when tag is model_dependent.
   */
  assumption?: string;
};
export type Layer = {
  id: string;
  tag: Tag;
  tier: Tier;
  description: string;
  requires: string[];
  /**
   * Required, non-blank, when tag is derived or model_dependent.
   */
  formula?: string;
  /**
   * Inputs that were not measured, keyed by card field or rule input name, with the value used. Required when tag is model_dependent.
   */
  assumed?: {
    [k: string]: number | string;
  };
};
/**
 * Fallback tier of the rung that answered: 1 measured, 2 derived, 3 model_dependent, 4 inferred_from_analog, 5 artistic (D-32). Always agrees with the tag.
 */
export type Tier = 1 | 2 | 3 | 4 | 5;
/**
 * terrain = height plus ocean and ice masks; flow = bands, jets, storms (D-12).
 */
export type TextureHaptic = 'height' | 'mesh' | 'bands' | 'terrain' | 'flow' | 'none';
export type DataHaptic =
  'field' | 'flux_pulse' | 'teq_pulse' | 'heartbeat' | 'dimming' | 'motion' | 'detections' | 'none';
/**
 * A DynamicsValue whose value is above 0 (periods and lifetimes).
 */
export type PositiveDynamicsValue = DynamicsValue & {
  value?: number;
};
/**
 * One motion rate with its provenance and the tier of the rung that answered (D-32). A rate no rung can answer is omitted and listed in missing as dynamics:<key>.
 */
export type DynamicsValue = {
  value: number;
  tag: Tag;
  tier: Tier;
  source: string;
  /**
   * Required, non-blank, when tag is derived or model_dependent.
   */
  formula?: string;
  /**
   * Inputs that were not measured, keyed by card field or rule input name, with the value used. Required when tag is model_dependent.
   */
  assumed?: {
    [k: string]: number | string;
  };
};
/**
 * A DynamicsValue whose value is 0 or more (rates).
 */
export type NonNegativeDynamicsValue = DynamicsValue & {
  value?: number;
};
export type AreaId = string;
export type AreaRa = number;
export type AreaDec = number;
/**
 * ISO-8601 UTC with a trailing Z (A17.8).
 */
export type AreaUtcTime = string;
/**
 * A refusal code of A17.8 (register: A4.12).
 */
export type AreaMissingCode = string;
export type AreaProvenanceEntry = {
  tag: AreaTag;
  source?: string;
  /**
   * Required, non-blank, when tag is derived.
   */
  formula?: string;
  /**
   * Required, non-blank, when tag is model_dependent.
   */
  assumption?: string;
};
/**
 * The tags Area search uses (A16.5); never inferred_from_analog or artistic.
 */
export type AreaTag = 'measured' | 'derived' | 'model_dependent';
export type AreaFrameId = string;
export type AreaDetector = number;
export type AreaVisit = number;
export type AreaExposure = number;
/**
 * One polygon vertex: [ra, dec] in degrees.
 *
 * @minItems 2
 * @maxItems 2
 */
export type AreaRaDec = [AreaRa, AreaDec];
/**
 * <frame_id>:<n>, n from 1 by the rounded centroid row, then column (Q-208 (14)).
 */
export type AreaDotId = string;
export type AreaDotLabel = 'glitch' | 'star' | 'fixed' | 'mover';
export type AreaTrackId = string;
/**
 * Position angle in degrees, east of north, in [0, 360).
 */
export type AreaAngleDeg = number;
export type AreaVerdict = 'found_blind' | 'unexplained' | 'unchecked' | 'possible';
export type AreaLinker = 'pairs' | 'rate_grid';
/**
 * GET /v1/areas/{area_id}/checks (A17.8, A17.6; gated, Q-203). Each part appears only if it ran (A18.11): checks:d4_not_run drops test_mover and completeness, checks:d5_not_run drops control, checks:not_run drops every part and the linker (Q-208 (12)).
 */
export type AreaChecks = {
  test_mover?: AreaTestMover;
  completeness?: AreaCompleteness;
  control?: AreaControl;
  linker?: AreaLinker;
  method: AreaMethod;
  cached_at: AreaUtcTime;
  computed_at: AreaUtcTime;
  missing: AreaMissingCode[];
  provenance: AreaChecksProvenance;
};
/**
 * [low, high], both in [0, 1].
 *
 * @minItems 2
 * @maxItems 2
 */
export type AreaInterval = [number, number];
/**
 * A17.13 step 7: the first row that applies.
 */
export type AreaSpectraVerdict =
  'rock' | 'very_red' | 'too_red' | 'too_blue' | 'flickers' | 'too_faint' | 'one_colour';
/**
 * parallax: r from u_inv_au (derived); worst_case: the closest the line of sight comes to the Sun (model_dependent).
 */
export type AreaSpectraRSource = 'parallax' | 'worst_case';
/**
 * null: a measured ratio; lower or upper: a limit, one dot below snr_min.
 */
export type AreaSpectraLimit = ('lower' | 'upper') | null;
export type AreaSpectraArm = 'short' | 'long';
/**
 * ISO-8601 UTC with milliseconds and a trailing Z.
 */
export type TrackPathUtcTime = string;
/**
 * Right ascension in degrees, ICRF.
 */
export type TrackPathRa = number;
/**
 * Declination in degrees, ICRF.
 */
export type TrackPathDec = number;
/**
 * A19.5, A19.10: path:deferred (poll), path:not_cached, path:observer, path:ephemeris, path:window, path:frames_incomplete (the frame list is not final; poll).
 */
export type TrackPathMissingCode =
  | 'path:deferred'
  | 'path:not_cached'
  | 'path:observer'
  | 'path:ephemeris'
  | 'path:window'
  | 'path:frames_incomplete';
export type TrackPathUtcTimeOrNull = TrackPathUtcTime | null;
export type LiveAreaId = string;
/**
 * ISO-8601 UTC with a trailing Z.
 */
export type LiveUtcTime = string;
export type LiveJobAreaId = string;
/**
 * The tool that started the run.
 */
export type RunKind = 'discovery' | 'known';
export type RunAreaId = AreaId | null;
export type HuntId =
  | 'variables'
  | 'cold_worlds'
  | 'asteroids'
  | 'runaways'
  | 'ir_excess'
  | 'dimmers'
  | 'active_asteroids'
  | 'slow_movers'
  | 'transients'
  | 'dark_companions';
export type HuntVersion = string;
export type ScanHuntState = 'ready' | 'partial' | 'not_covered' | 'disabled';
/**
 * A MOC (catalogue hunts) or square counts (pixel hunts); null when not computed, as for a disabled hunt.
 */
export type ScanHuntCoverageOrNull = ScanMocCoverage | ScanSquareCoverage | null;
/**
 * hunt:<id>:not_covered:<where>:<reason> (A22.7.4). <where> is square_<n> for a pixel hunt, or patch for a catalogue hunt that works on a MOC; <reason> is one of no_sector, south_of_ztf, outside_footprint and no_visit_pair. Example: hunt:variables:not_covered:square_29:no_visit_pair.
 */
export type HuntNotCoveredCode = string;
export type ScanHuntSampleOrNull = ScanHuntSample | null;
/**
 * The limit of a cut: a number, a word, a flag, or a list (the two ends of a range, or a set of values).
 */
export type HuntCutValue = number | string | boolean | (number | string)[];
/**
 * A refusal code of the hunt namespaces (A22.7.4), for example hunt:variables:known_check:vsx. The kinds are not_covered (with where and a reason), needs_release, not_built, archive, known_check, calibration, sample_limited and gate_not_passed; any other code is refused. Never shown raw.
 */
export type HuntMissingCode = string;
export type RunId = string;
export type RunSquareState = 'todo' | 'running' | 'done' | 'skipped' | 'failed';
export type RunState = 'queued' | 'running' | 'paused' | 'done' | 'stopped' | 'failed';
export type RunTime = AreaUtcTime | null;
export type RunEvent = {
  /**
   * Seconds since started_at (ms precision).
   */
  t: number;
  type:
    | 'run_started'
    | 'square_started'
    | 'square_done'
    | 'square_skipped'
    | 'square_failed'
    | 'found'
    | 'run_paused'
    | 'run_resumed'
    | 'run_done'
    | 'run_stopped'
    | 'hunt_started'
    | 'hunt_unit_done'
    | 'hunt_done'
    | 'hunt_failed'
    | 'hunt_not_covered'
    | 'rows_ready';
  square?: number;
  area_id?: AreaId;
  object?: RunObject;
  hunt?: HuntId;
  /**
   * The index of the finished unit of work (a square, or a chunk of stars).
   */
  unit?: number;
  /**
   * Rows of the unit before the merge.
   */
  n_rows?: number;
  rows?: RunRowRef[];
};
/**
 * A letter per hunt and a number in order of right ascension, assigned after the merge and never changed (A22.7.3): V variables, W cold worlds, P and D periodic and single dips, T and K H4 tracks and known rocks, A active asteroids, M slow movers, R runaways, X infrared excess, B dark companions. H7 (transients) is a context layer with no candidates and has no letter.
 */
export type HuntRowId = string;
/**
 * candidate: passed every check that ran and matched nothing known. recovery: matches a known object. measurement: characterisation of a named object. unsure: needs the user's eye. ruled_out: a check failed (kept with the reason). unchecked: a known-object query failed. possible: an H4 track below the lead criteria of R-3.
 */
export type HuntRowStatus =
  'candidate' | 'recovery' | 'measurement' | 'unsure' | 'ruled_out' | 'unchecked' | 'possible';
/**
 * Right ascension, degrees (ICRS).
 */
export type HuntRa = number;
/**
 * Declination, degrees (ICRS).
 */
export type HuntDec = number;
/**
 * The level of the hunt version, copied from the register; a hunt that is off does not run.
 */
export type RunHuntLevel = 'validated' | 'characterisation' | 'experimental' | 'context';
/**
 * The state of one hunt in a run (A22.7.2). A done hunt lists its rows. The other states are what a failed, stopped or not covered hunt reports, with `rows` empty and the reason in `missing` (Q-530 point 9).
 */
export type HuntState =
  'queued' | 'running' | 'paused' | 'done' | 'failed' | 'stopped' | 'not_covered';
export type RunHuntProgressOrNull = RunHuntProgress | null;
/**
 * The path that produced the stored results (A22.4.2); null before there are any.
 */
export type RunComputePathOrNull = ('cpu' | 'gpu') | null;
export type RunHuntError = LiveJobError | null;
/**
 * GET /v1/hunts (A22.7.1, issue #221): the static register of the Discovery hunts.
 */
export type HuntRegister = HuntEntry[];
/**
 * One row of a hunt in full (A22.7.3, issue #224): a candidate, a recovery, a measurement, or a row that was ruled out. GET /v1/runs/{run_id}/hunts/{hunt_id}/rows/{row_id}.
 */
export type HuntRow = {
  row_id: HuntRowId;
  hunt: HuntId;
  hunt_version: HuntVersion;
  status: HuntRowStatus;
  title: string;
  facts: string;
  ra: HuntRa;
  dec: HuntDec;
  epoch: HuntEpoch;
  squares: number[];
  ids: HuntIds;
  evidence: HuntEvidence[];
  checks: HuntCheck[];
  matches: HuntMatch[];
  caution?: HuntCaution;
  expected_snr: number | null;
  rates: HuntRates | null;
  routes: HuntRowRoute[];
  series: HuntSeries[];
  images: HuntImage[];
  missing: HuntMissingCode[];
  provenance: HuntProvenanceEntry[];
};
/**
 * The epoch of the position, as a Julian year ("2016.0").
 */
export type HuntEpoch = string;
/**
 * A number, or a word for a type or a class.
 */
export type HuntEvidenceValue = number | string;
/**
 * The provenance tags a hunt value can carry (A22.8.1). Nothing in a hunt is artistic, and none is inferred from an analog.
 */
export type HuntTag = 'measured' | 'derived' | 'model_dependent';
export type HuntUtcTime = string;
export type HuntDate = string;
/**
 * reference_fields: the shipped table. patch: a table measured on one run's own patch (A22.10.2).
 */
export type HuntCalibrationScope = 'reference_fields' | 'patch';

/**
 * Bundle root: exists only so that every schema compiles into this one file.
 */
export interface ContractSchemas {
  card: ObjectCard;
  params: RenderParams;
  areaIndex: AreaIndex;
  areaSummary: AreaSummary;
  areaKnown: AreaKnown;
  areaDots: AreaDots;
  areaTracks: AreaTracks;
  areaChecks: AreaChecks;
  areaSpectra: AreaSpectra;
  areaError: AreaError;
  trackPath: TrackPath;
  liveAreaPlan: LiveAreaPlan;
  liveAreaJob: LiveAreaJob;
  scanPlan: ScanPlan;
  run: Run;
  runList: RunList;
  runResults: RunResults;
  huntRegister: HuntRegister;
  huntRow: HuntRow;
  huntRows: HuntRows;
  huntCalibration: HuntCalibration;
  huntSelection: HuntSelectionFile;
}
/**
 * What is known about one object (R3.2). Served by GET /v1/objects/{id}/card (D-16). Single source of the contract (D-18).
 */
export interface ObjectCard {
  /**
   * Stable id, e.g. sbdb:101955 (A5.1).
   */
  id: string;
  name: string;
  type: ObjectType;
  diameter_km?: TVNumber;
  radius_rjup?: TVNumber;
  radius_rsun?: TVNumber;
  lum_lsun?: TVNumber1;
  mass_msun?: TVNumber2;
  flare_rate_per_d?: TVNumber3;
  shape_source?: TVString;
  rot_period_h?: TVNumber;
  lightcurve_amp_mag?: TVNumber;
  albedo?: TVNumber;
  gaia_rgb?: TVRgb;
  spherex_rgb?: TVRgb;
  spectral_class?: TVString;
  band_depth_1um?: TVNumber;
  band_depth_2um?: TVNumber;
  band_depth_3um?: TVNumber;
  slope_075_25?: TVNumber;
  ch4_depth_33?: TVNumber;
  flux_45um?: TVNumber;
  teff_K?: TVNumber;
  teq_K?: TVNumber;
  mass_mearth?: TVNumber;
  orbit_au?: TVNumber;
  orbital_period_d?: TVNumber;
  host_teff_K?: TVNumber;
  host_radius_rsun?: TVNumber;
  host_mass_msun?: TVNumber;
  host_age_gyr?: TVNumber;
  orbit_ecc?: TVNumber4;
  insolation_searth?: TVNumber5;
  host_lum_lsun?: TVNumber6;
  dayside_temp_K?: TVNumber7;
  nightside_temp_K?: TVNumber8;
  hotspot_offset_deg?: TVNumber9;
  surface_pressure_bar?: TVNumber;
  surface_temperature_K?: TVNumber;
  surface_fluid?: TVString;
  component_teff_K?: TVPair;
  period_var_d?: TVNumber;
  lightcurve?: LightcurvePoint[];
  phase_angle_deg?: TVNumber;
  sun_vector?: TVVec3;
  gas_Q?: GasQ;
  coma_radius_km?: TVNumber;
  nucleus_radius_km_max?: TVNumber;
  epochs?: CometEpoch[];
  orbit_track?: TVTrack;
  pm_mas_yr?: TVPair;
}
export interface LightcurvePoint {
  t_mjd: number;
  flux: number;
  sigma: number;
  lambda_um: number;
  flags: number;
}
/**
 * Gas production rates, molecules/s. Either one value per molecule (the R3.2 shape, valid for one epoch), or keyed by epoch ('2025-08', '2025-12'), each holding one value per molecule (the Q-42 proposal, read by the comet renderer, Q-260). An epoch with no measurement is left out, never guessed.
 */
export interface GasQ {
  co2?: TVNumber;
  h2o?: TVNumber;
  co?: TVNumber;
  '2025-08'?: GasQEpoch;
  '2025-12'?: GasQEpoch;
}
/**
 * Gas production rates at one SPHEREx epoch, molecules/s (Q-260).
 */
export interface GasQEpoch {
  co2?: TVNumber;
  h2o?: TVNumber;
  co?: TVNumber;
}
/**
 * How to draw and feel one object (R3.4). Served by GET /v1/objects/{id}/render-params (D-16). Single source of the contract (D-18).
 */
export interface RenderParams {
  id: string;
  type: ObjectType;
  generator_version: string;
  /**
   * Seed = hash of (object id + generator version) (R1, A5.1). The hash is not specified yet (Q-35).
   */
  seed: number;
  /**
   * Physical radius in metres. null when the size is unknown: the body is refused, never guessed (Q-33).
   */
  scale_m: number | null;
  /**
   * Ordered, each with a tag.
   */
  layers: Layer[];
  textures?: RenderTextures;
  /**
   * Per-body look of a brown_dwarf_binary, in the order of the card's spectral_class (A then B), when the class names two components (Q-154). Absent otherwise: both bodies then share the system look.
   *
   * @minItems 2
   * @maxItems 2
   */
  components?: [Component, Component];
  lighting: RenderLighting;
  view_modes: ViewModes;
  haptics: HapticProfile;
  dynamics?: Dynamics;
  confidence?: Confidence;
  /**
   * R9.
   */
  alt_text: string;
  /**
   * Layers refused for missing data, shown to the user.
   */
  missing: string[];
}
export interface RenderTextures {
  albedo: string;
  height: string;
  normal: string;
  roughness?: string;
  height_bin?: string;
  /**
   * Peak relief as a fraction of the body radius (R6.2 relief_amp): the scale of the displacement by the baked height map (R7.2). Optional (Q-103); the backend sends it for `asteroid_procedural` (issue #62), tagged `artistic` through its `displacement` layer.
   */
  relief_amp?: number;
}
/**
 * One body of a brown_dwarf_binary (R7.4, Q-154). tint is linear RGB from this body's own class through the single-brown-dwarf class palette.
 */
export interface Component {
  /**
   * This body's spectral class, one half of the card's spectral_class, such as T1V.
   */
  class: string;
  tint: Triple;
  tint_tag: Tag;
  /**
   * This body's brightness relative to the brighter body, (Teff / Teff_max)^4 at equal radius. null = no Teff for this system: the body uses the system brightness.
   */
  emissive_scale: number | null;
  emissive_tag: Tag;
}
export interface RenderLighting {
  mode: 'sun' | 'self';
  sun_dir?: Triple;
  phase_angle_deg?: number;
}
export interface ViewModes {
  visible: VisibleMode;
  spherex_ir?: VisibleMode;
}
/**
 * D-23. IRMode uses the same shape. When a mode is not available, the reason goes in missing.
 */
export interface VisibleMode {
  available: boolean;
  badge: string;
  rgb: TVRgb | null;
  source: 'gaia_rgb' | 'class_palette' | 'spherex_rgb';
  channels_um?: Triple;
}
/**
 * R8.8.
 */
export interface HapticProfile {
  texture: TextureHaptic;
  texture_tag: Tag;
  data: DataHaptic;
  data_tag: Tag;
  /**
   * For example tau, k, softness, maxRateHz.
   */
  params: {
    [k: string]: number;
  };
}
/**
 * Motion data (R3.4, D-32). Absent = no motion data. Rates: spin_period_h: Sidereal rotation period, hours. diff_rotation: k in Omega(phi) = Omega_eq (1 - k sin^2 phi). jet_speed_ms: Peak zonal wind speed, m/s. spot_lifetime_d: Star spot group lifetime, days. flare_rate_per_d: Flares per day above the drawn threshold. pulsation_period_d: Pulsation period, days.
 */
export interface Dynamics {
  spin_period_h?: PositiveDynamicsValue;
  diff_rotation?: DynamicsValue;
  jet_speed_ms?: DynamicsValue;
  spot_lifetime_d?: PositiveDynamicsValue;
  flare_rate_per_d?: NonNegativeDynamicsValue;
  pulsation_period_d?: PositiveDynamicsValue;
  /**
   * Time-lapse factor shown on screen for each animated process (D-34). {} when nothing moves.
   */
  speedup: {
    [k: string]: number;
  };
}
/**
 * How much of the picture rests on data, and the 3D gate (D-36, Q-220 to Q-222). C = sum(w c) / sum(w). It is not the probability that the picture is correct and it does not change a provenance tag. Absent for nebula and nova (no key measurement is defined for them).
 */
export interface Confidence {
  /**
   * C, 0 to 1.
   */
  score: number;
  /**
   * Part of the score from measured values.
   */
  measured_share: number;
  /**
   * Part of the score from derived and model-dependent values.
   */
  estimated_share: number;
  /**
   * The rest: assumed, artistic or missing.
   */
  assumed_share: number;
  /**
   * Minimum C for a 3D body. Starts at 0.25 (D-36).
   */
  threshold: number;
  band: 'mostly_data' | 'part_data' | 'mostly_assumed' | 'too_little';
  gate: {
    class_known: boolean;
    key_measurement: boolean;
    score_ok: boolean;
    /**
     * All three. When false the viewer draws no 3D body and shows found and needed.
     */
    passed: boolean;
  };
  /**
   * Plain words: what the card has.
   */
  found: string;
  /**
   * Plain words: what is missing for a 3D body. Empty when the gate passed.
   */
  needed: string;
  /**
   * What would raise the score most.
   */
  raise: string | null;
  inputs: ConfidenceInput[];
  /**
   * The score is a formula of the card (D-02).
   */
  tag: 'derived';
  formula: string;
  /**
   * States that the weights are placeholders.
   */
  weights_note: string;
  /**
   * States that this is not the probability the picture is correct.
   */
  note: string;
}
/**
 * One quantity in the score.
 */
export interface ConfidenceInput {
  id: string;
  label: string;
  /**
   * Placeholder weight; the weights of one type sum to 100.
   */
  weight: number;
  /**
   * How far the data narrows the class range.
   */
  c: number;
  /**
   * The tag of the value that fed it, or missing.
   */
  tag: 'measured' | 'derived' | 'model_dependent' | 'inferred_from_analog' | 'artistic' | 'missing';
  /**
   * This input's part of C, in percentage points.
   */
  points: number;
  /**
   * Card fields that fed it (or could).
   */
  fields: string[];
}
/**
 * GET /v1/areas (A17.8): the prepared areas. Also holds the definitions the other area schemas share.
 */
export interface AreaIndex {
  areas: AreaIndexEntry[];
  cached_at: AreaUtcTime | null;
  computed_at: AreaUtcTime | null;
  missing: AreaMissingCode[];
  provenance: AreaIndexProvenance;
}
export interface AreaIndexEntry {
  area_id: AreaId;
  ra: AreaRa;
  dec: AreaDec;
  width_deg: number;
  height_deg: number;
  data_release: string;
  n_frames: number;
  n_visits: number;
  computed_at: AreaUtcTime;
  cached_at: AreaUtcTime;
}
export interface AreaIndexProvenance {
  areas: AreaProvenanceEntry;
}
/**
 * GET /v1/areas/{area_id} (A17.8): frames, coverage, step counts and method.
 */
export interface AreaSummary {
  area_id: AreaId;
  ra: AreaRa;
  dec: AreaDec;
  width_deg: number;
  height_deg: number;
  data_release: string;
  n_frames: number;
  n_visits: number;
  frames: AreaSummaryFrame[];
  coverage: AreaCoverage[];
  steps: AreaSteps;
  method: AreaMethod;
  cached_at: AreaUtcTime;
  computed_at: AreaUtcTime;
  missing: AreaMissingCode[];
  provenance: AreaSummaryProvenance;
}
export interface AreaSummaryFrame {
  frame_id: AreaFrameId;
  detector: AreaDetector;
  visit: AreaVisit;
  exposure: AreaExposure;
  time: AreaUtcTime;
  wavelength_min_um: number;
  wavelength_max_um: number;
  s_region: string;
}
export interface AreaCoverage {
  visit: AreaVisit;
  /**
   * @minItems 3
   */
  polygon: [AreaRaDec, AreaRaDec, AreaRaDec, ...AreaRaDec[]];
}
export interface AreaSteps {
  n_dots: number;
  n_glitches: number;
  n_stars: number;
  n_fixed: number;
  n_static_one_visit: number;
  n_tracks: number;
  n_possible: number;
  n_found_blind: number;
  n_unexplained: number;
  n_unchecked: number;
}
export interface AreaMethod {
  settings: AreaSettings;
  checks?: AreaChecksMethod;
}
/**
 * Named starting values of the run (A17 intro), as written into the reply.
 */
export interface AreaSettings {
  [k: string]: number | string;
}
/**
 * Settings of the gated checks (A17.6).
 */
export interface AreaChecksMethod {
  seeds: number[];
  n_per_cell: number;
  snr_bins: AreaBin[];
  rate_bins: AreaBin[];
  n_control_runs: number;
  psf: string;
  distance_model: string;
}
/**
 * A half-open bin [min, max); max null for the open top bin.
 */
export interface AreaBin {
  min: number;
  max: number | null;
}
export interface AreaSummaryProvenance {
  frames: AreaProvenanceEntry;
  coverage: AreaProvenanceEntry;
  steps: AreaProvenanceEntry;
}
/**
 * GET /v1/areas/{area_id}/known (A17.8, A17.5): known objects in the area, positions seen from SPHEREx.
 */
export interface AreaKnown {
  known: AreaKnownObject[];
  skybot: AreaSkybotAnswer[];
  cached_at: AreaUtcTime;
  computed_at: AreaUtcTime;
  missing: AreaMissingCode[];
  provenance: AreaKnownProvenance;
}
export interface AreaKnownObject {
  designation: string;
  number: number | null;
  object_id: string | null;
  kind: 'asteroid' | 'comet';
  v_mag: number | null;
  n_frames: number;
  n_visits: number;
  positions: AreaKnownPosition[];
  track_available: boolean;
}
export interface AreaKnownPosition {
  frame_id: AreaFrameId;
  time: AreaUtcTime;
  ra: AreaRa;
  dec: AreaDec;
}
/**
 * When that visit's SkyBoT cone was answered; null when it failed (skybot:<visit> in missing).
 */
export interface AreaSkybotAnswer {
  visit: AreaVisit;
  fetched_at: AreaUtcTime | null;
}
export interface AreaKnownProvenance {
  positions: AreaProvenanceEntry;
  skybot: AreaProvenanceEntry;
}
/**
 * GET /v1/areas/{area_id}/dots (A17.8, A17.2): every dot of the area, per visit, with its label.
 */
export interface AreaDots {
  visits: AreaVisitDots[];
  cached_at: AreaUtcTime;
  computed_at: AreaUtcTime;
  missing: AreaMissingCode[];
  provenance: AreaDotsProvenance;
}
export interface AreaVisitDots {
  visit: AreaVisit;
  dots: AreaDot[];
}
export interface AreaDot {
  dot_id: AreaDotId;
  frame_id: AreaFrameId;
  detector: AreaDetector;
  exposure: AreaExposure;
  time: AreaUtcTime;
  x: number;
  y: number;
  ra: AreaRa;
  dec: AreaDec;
  flux_uJy: number;
  flux_err: number;
  snr: number;
  wavelength_um: number;
  bandwidth_um: number;
  flags: string[];
  label: AreaDotLabel;
}
export interface AreaDotsProvenance {
  position: AreaProvenanceEntry;
  photometry: AreaProvenanceEntry;
  wavelength: AreaProvenanceEntry;
  label: AreaProvenanceEntry;
}
/**
 * GET /v1/areas/{area_id}/tracks (A17.8): tracks and possibles (A17.4) with match and verdict (A17.5) and linker (A17.12); the spectrum check is /spectra (A17.13).
 */
export interface AreaTracks {
  tracks: AreaTrack[];
  skybot: AreaSkybotAnswer[];
  cached_at: AreaUtcTime;
  computed_at: AreaUtcTime;
  missing: AreaMissingCode[];
  provenance: AreaTracksProvenance;
}
export interface AreaTrack {
  track_id: AreaTrackId;
  visits: AreaVisit[];
  /**
   * @minItems 1
   */
  tracklets: [AreaTracklet, ...AreaTracklet[]];
  rate_deg_day: number | null;
  pa_deg: AreaAngleDeg | null;
  u_inv_au: number | null;
  status: 'track' | 'possible';
  reason: ('ambiguous' | 'no_partner' | 'one_visit') | null;
  verdict: AreaVerdict;
  match: AreaMatch | null;
  linker: AreaLinker;
  unchecked_by: AreaMissingCode[];
}
export interface AreaTracklet {
  visit: AreaVisit;
  /**
   * @minItems 1
   */
  dot_ids: [AreaDotId, ...AreaDotId[]];
  v_in_deg_day: number;
  pa_in_deg: AreaAngleDeg;
  rms_px: number;
}
export interface AreaMatch {
  designation: string;
  number: number | null;
  object_id: string | null;
  v_mag: number | null;
  median_sep_px: number;
  fetched_at: AreaUtcTime;
}
export interface AreaTracksProvenance {
  tracks: AreaProvenanceEntry;
  match: AreaProvenanceEntry;
}
export interface AreaTestMover {
  ra: AreaRa;
  dec: AreaDec;
  rate_deg_day: number;
  pa_deg: AreaAngleDeg;
  snr: number;
  dots: AreaPlantedDot[];
  recovered: boolean;
  reason: string | null;
}
/**
 * A planted dot: an AreaDot without dot_id and label. Never in /dots (A17.6).
 */
export interface AreaPlantedDot {
  frame_id: AreaFrameId;
  detector: AreaDetector;
  exposure: AreaExposure;
  time: AreaUtcTime;
  x: number;
  y: number;
  ra: AreaRa;
  dec: AreaDec;
  flux_uJy: number;
  flux_err: number;
  snr: number;
  wavelength_um: number;
  bandwidth_um: number;
  flags: string[];
}
/**
 * Per cell only; no single figure (A17.6, A16.5).
 */
export interface AreaCompleteness {
  snr_bins: AreaBin[];
  rate_bins: AreaBin[];
  cells: AreaCompletenessCell[];
}
export interface AreaCompletenessCell {
  snr_bin: number;
  rate_bin: number;
  n: number;
  k: number;
  frac: number;
  wilson95: AreaInterval;
}
export interface AreaControl {
  n_runs: number;
  tracks_per_run: number[];
  mean: number;
  max: number;
}
/**
 * Keys present exactly when the checks ran.
 */
export interface AreaChecksProvenance {
  test_mover?: AreaProvenanceEntry;
  completeness?: AreaProvenanceEntry;
  control?: AreaProvenanceEntry;
}
/**
 * GET /v1/areas/{area_id}/spectra (A17.8, A17.13, Q-474): the spectrum check of every track of /tracks, in the same order. Colours are taken only within one exposure (short arm below the 2.42 um dichroic, long arm at or above it); the check never changes a track or its verdict (A17.5).
 */
export interface AreaSpectra {
  area_id: AreaId;
  cached_at: AreaUtcTime;
  computed_at: AreaUtcTime;
  missing: AreaMissingCode[];
  provenance: AreaSpectraProvenance;
  method: AreaSpectraMethod;
  calibration: AreaSpectraCalibration[];
  tracks: AreaSpectraTrack[];
}
export interface AreaSpectraProvenance {
  points: AreaProvenanceEntry;
  rel: AreaProvenanceEntry;
  calibration: AreaProvenanceEntry;
  colour: AreaProvenanceEntry;
  distance: AreaProvenanceEntry;
  distance_worst_case: AreaProvenanceEntry;
  verdict: AreaProvenanceEntry;
  sun: AreaProvenanceEntry;
}
export interface AreaSpectraMethod {
  spectrum_version: string;
  settings: AreaSettings;
  formulas: {
    [k: string]: string;
  };
  sun: AreaSpectraSun;
}
export interface AreaSpectraSun {
  source: string;
  sha256: string;
  join_um: number;
}
/**
 * A17.13 step 2: the calibration floor of one visit and detector (derived).
 */
export interface AreaSpectraCalibration {
  visit: AreaVisit;
  detector: AreaDetector;
  sigma_sys: number;
  n_pairs: number;
  source: 'stars' | 'default';
}
export interface AreaSpectraTrack {
  track_id: AreaTrackId;
  verdict: AreaSpectraVerdict;
  /**
   * true: a parallax rock with a pair above r_max; null: the distance is unknown (worst case); false otherwise.
   */
  heat_glow: boolean | null;
  r_au: number;
  r_source: AreaSpectraRSource;
  phase_deg: number;
  pairs: AreaSpectraPair[];
  steps: AreaSpectraStep[];
  points: AreaSpectraPoint[];
}
/**
 * A17.13 step 3: one short-arm and one long-arm dot of the same exposure; rho is the colour relative to the Sun (model_dependent).
 */
export interface AreaSpectraPair {
  visit: AreaVisit;
  exposure: AreaExposure;
  time: AreaUtcTime;
  short_dot_id: AreaDotId;
  long_dot_id: AreaDotId;
  lambda_short_um: number;
  lambda_long_um: number;
  rho: number;
  rho_err: number | null;
  limit: AreaSpectraLimit;
  rho_max: number;
}
/**
 * A17.13 step 6: consecutive points of one visit and detector; ok when |change| <= allowed.
 */
export interface AreaSpectraStep {
  visit: AreaVisit;
  detector: AreaDetector;
  dot_id_a: AreaDotId;
  dot_id_b: AreaDotId;
  time_a: AreaUtcTime;
  time_b: AreaUtcTime;
  change: number;
  allowed: number;
  ok: boolean;
}
/**
 * A17.13 step 1 and 8: every dot of the track (measured), with rel for the chart (derived).
 */
export interface AreaSpectraPoint {
  dot_id: AreaDotId;
  visit: AreaVisit;
  detector: AreaDetector;
  exposure: AreaExposure;
  time: AreaUtcTime;
  lambda_um: number;
  flux_uJy: number;
  flux_err: number;
  snr: number;
  arm: AreaSpectraArm;
  /**
   * snr >= snr_min; below it the dot is used only as a limit.
   */
  point: boolean;
  rel: number | null;
  /**
   * The dot entered a colour pair or a steadiness step.
   */
  used: boolean;
}
/**
 * Error body: 404 area_not_found, 404 dot_not_found, 503 stamp_unavailable (A17.8).
 */
export interface AreaError {
  error: 'area_not_found' | 'dot_not_found' | 'stamp_unavailable';
  detail: string;
}
/**
 * GET /v1/objects/{id}/path (A19.5, Q-141): a moving object's path seen from SPHEREx, from the path search's cached Horizons ephemeris. Cache only; model_dependent.
 */
export interface TrackPath {
  id: string;
  /**
   * Horizons CENTER of every position: the SPHEREx spacecraft (A3.4, Q-138).
   */
  observer: '500@-163182';
  /**
   * Minutes between two samples (SX_MOVING_EPHEM_STEP_MIN).
   */
  step_min: number;
  /**
   * The spans served, each inside one search window; never joined across a gap.
   */
  windows: TrackPathWindow[];
  /**
   * Horizons samples inside the windows, in time order.
   */
  points: TrackPathPoint[];
  /**
   * The exact Horizons TLIST position at each frame midpoint inside the windows (the /frames positions).
   */
  frame_points: TrackPathFramePoint[];
  tag: 'model_dependent';
  assumption: string;
  formula: string;
  /**
   * Largest separation between the interpolated path and the exact TLIST position over frame_points; null without frame points.
   */
  interp_error_arcsec: number | null;
  missing: TrackPathMissingCode[];
  fetched_at: TrackPathUtcTimeOrNull;
  cached_at: TrackPathUtcTimeOrNull;
}
export interface TrackPathWindow {
  start: TrackPathUtcTime;
  end: TrackPathUtcTime;
}
export interface TrackPathPoint {
  time: TrackPathUtcTime;
  ra: TrackPathRa;
  dec: TrackPathDec;
}
export interface TrackPathFramePoint {
  frame_id: string;
  time: TrackPathUtcTime;
  ra: TrackPathRa;
  dec: TrackPathDec;
  /**
   * Horizons 3-sigma RA uncertainty (quantity 36); null until it is asked for (cut for the event, issue #74).
   */
  ra_3sigma_arcsec: number | null;
  /**
   * Horizons 3-sigma Dec uncertainty (quantity 36); null until it is asked for.
   */
  dec_3sigma_arcsec: number | null;
}
/**
 * POST /v1/areas/live with start=false (Q-462): what a live area would use, before anything runs. A stored area answers state=done instead (area-job.schema.json).
 */
export interface LiveAreaPlan {
  area_id: LiveAreaId;
  release: string;
  box: LiveBox;
  /**
   * @minItems 2
   * @maxItems 2
   */
  visits: [LiveVisit, LiveVisit];
  /**
   * Frames of the two visits over the box centre (the run may keep more over the whole box).
   */
  n_frames: number;
  /**
   * Rough run time, kept on the high side: 540 s + 600 s per square degree (13 Nov 2026 QR3 and DR1 runs).
   */
  estimate_s: number;
  /**
   * Other visit pairs at most max_gap_h apart, closest first (for a visit pair picker).
   *
   * @maxItems 10
   */
  alternatives:
    | []
    | [LiveVisitPair]
    | [LiveVisitPair, LiveVisitPair]
    | [LiveVisitPair, LiveVisitPair, LiveVisitPair]
    | [LiveVisitPair, LiveVisitPair, LiveVisitPair, LiveVisitPair]
    | [LiveVisitPair, LiveVisitPair, LiveVisitPair, LiveVisitPair, LiveVisitPair]
    | [LiveVisitPair, LiveVisitPair, LiveVisitPair, LiveVisitPair, LiveVisitPair, LiveVisitPair]
    | [
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
      ]
    | [
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
      ]
    | [
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
      ]
    | [
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
        LiveVisitPair,
      ];
  provenance: {
    visits: {
      tag: 'measured';
      source: string;
      formula: string;
    };
  };
}
/**
 * The drawn box snapped to a 0.05 degree grid (Q-462).
 */
export interface LiveBox {
  ra: number;
  dec: number;
  width_deg: number;
  height_deg: number;
}
export interface LiveVisit {
  start: LiveUtcTime;
  end: LiveUtcTime;
  n_frames: number;
}
export interface LiveVisitPair {
  /**
   * @minItems 2
   * @maxItems 2
   */
  visits: [LiveVisit, LiveVisit];
  gap_h: number;
}
/**
 * GET /v1/areas/live/{area_id}, and POST /v1/areas/live with start=true or for a stored area (Q-462): the state of a live area job. Results of a done job are served by /v1/areas/{area_id}/... as for a prepared area.
 */
export interface LiveAreaJob {
  area_id: LiveJobAreaId;
  state: 'queued' | 'running' | 'done' | 'failed';
  /**
   * Id of the running step; null when not running.
   */
  step?: string | null;
  steps: LiveJobStep[];
  elapsed_s: number;
  /**
   * Rough time left; null when done, failed or unknown.
   */
  eta_s: number | null;
  /**
   * 1 = next; only while queued.
   */
  queue_position?: number;
  error?: LiveJobError;
  /**
   * The run recording this job (Q-471): only for a job started with kind; GET, DELETE /v1/runs/{run_id}.
   */
  run_id?: string;
}
export interface LiveJobStep {
  id: 'visits' | 'frames' | 'dots' | 'labels' | 'join' | 'known';
  label: string;
  state: 'done' | 'running' | 'todo';
  done?: number;
  total?: number;
}
export interface LiveJobError {
  code: string;
  detail: string;
}
/**
 * POST /v1/scans with start=false (Q-470): the region cut into squares that cover it with overlap, in scan order. No SIA call: area_id is a stored area of the same box, else null; the job picks each square's visit pair.
 */
export interface ScanPlan {
  region: RunRegion;
  release: string;
  kind: RunKind;
  cols: number;
  rows: number;
  /**
   * @minItems 1
   * @maxItems 36
   */
  squares: [ScanSquare, ...ScanSquare[]];
  /**
   * Rough total for the squares not stored yet. With hunts: the run-level estimate of A22.3.2 (R-9).
   */
  estimate_s: number;
  provenance: ScanPlanProvenance;
  /**
   * One entry per asked hunt (A22.7.1). Absent when the request names no hunts.
   */
  hunts?: ScanHunt[];
}
/**
 * The drawn region snapped to a 0.05 degree grid (Q-470).
 */
export interface RunRegion {
  ra: number;
  dec: number;
  width_deg: number;
  height_deg: number;
}
export interface ScanSquare {
  index: number;
  /**
   * 0 = top.
   */
  row: number;
  /**
   * 0 = left on screen (east).
   */
  col: number;
  box: RunBox;
  area_id: RunAreaId;
}
/**
 * One square: a live area box (Q-462), padded 0.05 degree and snapped (Q-470).
 */
export interface RunBox {
  ra: number;
  dec: number;
  width_deg: number;
  height_deg: number;
}
export interface ScanPlanProvenance {
  squares: AreaProvenanceEntry;
}
export interface ScanHunt {
  id: HuntId;
  version: HuntVersion;
  state: ScanHuntState;
  coverage: ScanHuntCoverageOrNull;
  sample: ScanHuntSampleOrNull;
  reason?: HuntMissingCode;
  estimate_s: number | null;
  download_bytes: number | null;
  sources: string[];
}
export interface ScanMocCoverage {
  moc_url: string;
  covered_fraction?: number;
}
export interface ScanSquareCoverage {
  squares_covered: number;
  squares_total: number;
  not_covered: ScanNotCoveredSquare[];
}
export interface ScanNotCoveredSquare {
  square: number;
  code: HuntNotCoveredCode;
}
export interface ScanHuntSample {
  /**
   * From a count query; null when not known (offline, R-17).
   */
  expected_rows: number | null;
  selection: HuntSelectionCut[];
}
/**
 * One cut of the selection function (A22.5): {key, op, value}, for example r_mag between 13 and 19.5.
 */
export interface HuntSelectionCut {
  key: string;
  op: string;
  value: HuntCutValue;
}
/**
 * GET /v1/runs/{run_id}, and POST /v1/scans with start=true (Q-471): a scan or a single live area, with its timeline for replay. Stored as <SX_CACHE_DIR>/runs/<run_id>.json; queue_position and progress are added to the reply only.
 */
export interface Run {
  run_id: RunId;
  kind: RunKind;
  release: string;
  region: RunRegion;
  /**
   * @minItems 1
   * @maxItems 36
   */
  squares: [RunSquare, ...RunSquare[]];
  state: RunState;
  created_at: AreaUtcTime;
  started_at: RunTime;
  finished_at: RunTime;
  totals: RunTotals;
  events: RunEvent[];
  provenance: RunProvenance;
  /**
   * 1 = next; only while queued.
   */
  queue_position?: number;
  progress?: RunProgress;
  /**
   * The hunts of the run (A22.7.2). Absent: a run of asteroids (H4) alone.
   */
  hunts?: RunHunt[];
  /**
   * The seed of every random step of the hunts (A22.4.1).
   */
  seed?: number;
  software?: RunSoftware;
}
export interface RunSquare {
  /**
   * 1 = top left; top row first, left to right.
   */
  index: number;
  box: RunBox;
  area_id: RunAreaId;
  state: RunSquareState;
  error?: LiveJobError;
  /**
   * The skybot: and horizons: codes of the square's stored summary: a known-object check that failed (Q-480).
   */
  missing?: AreaMissingCode[];
}
/**
 * known: known objects in the merged known lists; found, unexplained and unchecked: merged tracks (Q-471, Q-480); squares_failed: squares whose computation failed (Q-481).
 */
export interface RunTotals {
  known: number;
  found: number;
  unexplained: number;
  /**
   * Merged tracks the known-object check could not judge (Q-480); null = a run recorded before Q-480, not counted.
   */
  unchecked: number | null;
  squares_done: number;
  squares_skipped: number;
  squares_failed: number;
  /**
   * Hunts in state done (A22.7.2).
   */
  hunts_done?: number;
  /**
   * Hunts in state failed.
   */
  hunts_failed?: number;
  /**
   * Candidates over the hunts other than asteroids (H4).
   */
  candidates?: number;
}
/**
 * An object of a finished square: known (a track with a SkyBoT match; Horizons positions), unexplained (a track; its measured dots), predicted (a known-list row no track matched; the UI hides it by default).
 */
export interface RunObject {
  kind: 'known' | 'unexplained' | 'predicted';
  designation?: string;
  track_id?: AreaTrackId;
  square: number;
  positions: RunPosition[];
  /**
   * Provenance of positions: model_dependent (JPL Horizons, the Known row) or measured (the track's dots); see the run's provenance block.
   */
  positions_tag: 'measured' | 'model_dependent';
}
export interface RunPosition {
  ra: AreaRa;
  dec: AreaDec;
  time: AreaUtcTime;
}
export interface RunRowRef {
  row_id: HuntRowId;
  status: HuntRowStatus;
  ra: HuntRa;
  dec: HuntDec;
}
/**
 * Where the positions of the found objects come from (positions_tag names which).
 */
export interface RunProvenance {
  known_positions: AreaProvenanceEntry;
  track_positions: AreaProvenanceEntry;
}
/**
 * The running square's steps, as a live area job; only while running.
 */
export interface RunProgress {
  square: number;
  area_id: AreaId;
  step: string | null;
  steps: LiveJobStep[];
}
/**
 * One hunt of a run (A22.7.2). totals are all null until the hunt is done.
 */
export interface RunHunt {
  id: HuntId;
  version: HuntVersion;
  level: RunHuntLevel;
  state: HuntState;
  progress: RunHuntProgressOrNull;
  totals: HuntTotals;
  coverage: HuntCoverage;
  selection: HuntSelectionCut[];
  missing: HuntMissingCode[];
  calibration_id: string | null;
  compute_path: RunComputePathOrNull;
  started_at: RunTime;
  finished_at: RunTime;
  error: RunHuntError;
}
export interface RunHuntProgress {
  done: number;
  total: number;
  /**
   * What is counted, in words: stars, squares.
   */
  unit: string;
}
/**
 * Counts read from the stored rows after the merge, never computed in the API (A22.7.2); null until the hunt is done.
 */
export interface HuntTotals {
  candidates: number | null;
  recovered: number | null;
  ruled_out: number | null;
  unsure: number | null;
  unchecked: number | null;
}
/**
 * What the hunt searched (A22.5 step 1). `moc` is the file of the area searched; pixel hunts also give the squares covered. `not_covered` is empty when the patch is fully covered.
 */
export interface HuntCoverage {
  moc?: string;
  squares_covered?: number;
  squares_total?: number;
  not_covered: HuntNotCovered[];
}
/**
 * A part of the patch without the hunt's input, with its reason code (A22.7.4). A pixel hunt names the square; a catalogue hunt, which works on a MOC, names none and uses `patch` in its code. A unit that a failed service did not search is not here: it is `not searched`, and its archive code goes in `missing` only (A22.3.6, A22.7.4). A not covered part is never counted as searched.
 */
export interface HuntNotCovered {
  square?: number;
  code: HuntNotCoveredCode;
}
/**
 * What produced the run, for the bundle (A22.7.2).
 */
export interface RunSoftware {
  /**
   * Git sha.
   */
  app: string;
  python: string;
  /**
   * Lockfile hash.
   */
  packages: string;
}
/**
 * GET /v1/runs (Q-471): every recorded run, newest first.
 */
export interface RunList {
  runs: RunSummary[];
}
export interface RunSummary {
  run_id: RunId;
  kind: RunKind;
  region: RunRegion;
  state: RunState;
  created_at: AreaUtcTime;
  /**
   * started_at to finished_at (or now); null before it starts.
   */
  duration_s: number | null;
  totals: RunTotals;
  squares_done: number;
  squares_total: number;
}
/**
 * GET /v1/runs/{run_id}/results (Q-471): the finished squares' stored results with the duplicates merged. Read from the stored areas; nothing is computed.
 */
export interface RunResults {
  run_id: RunId;
  kind: RunKind;
  release: string;
  region: RunRegion;
  state: RunState;
  squares: RunResultSquare[];
  known: RunKnownRow[];
  tracks: RunTrackRow[];
  provenance: RunResultsProvenance;
}
export interface RunResultSquare {
  index: number;
  area_id: RunAreaId;
  state: RunSquareState;
  /**
   * The skybot: and horizons: codes of the square's stored summary: a known-object check that failed (Q-480). Empty for a square not done.
   */
  missing: AreaMissingCode[];
}
/**
 * A known object, merged by designation.
 */
export interface RunKnownRow {
  designation: string;
  number: number | null;
  object_id: string | null;
  kind: 'asteroid' | 'comet';
  v_mag: number | null;
  /**
   * A merged track carries its designation; false = predicted only.
   */
  detected: boolean;
  track_available: boolean;
  /**
   * @minItems 1
   */
  squares: [number, ...number[]];
  /**
   * Visit start times of the squares the row comes from.
   */
  visits: AreaUtcTime[];
  positions: RunPosition[];
}
/**
 * A found, unexplained or unchecked track, merged across neighbouring squares: found when a member has a SkyBoT match, else unexplained when a member was checked, else unchecked (Q-480).
 */
export interface RunTrackRow {
  kind: 'found' | 'unexplained' | 'unchecked';
  designation: string | null;
  /**
   * @minItems 1
   */
  squares: [number, ...number[]];
  /**
   * @minItems 1
   */
  tracks: [RunTrackRef, ...RunTrackRef[]];
  /**
   * Visit start times of the squares the row comes from.
   */
  visits: AreaUtcTime[];
  positions: RunPosition[];
  /**
   * The members' skybot: and horizons: codes (Q-480): required on an unchecked row, also on an unexplained row with an unchecked member.
   *
   * @minItems 1
   */
  unchecked_by?: [AreaMissingCode, ...AreaMissingCode[]];
}
export interface RunTrackRef {
  square: number;
  area_id: AreaId;
  track_id: AreaTrackId;
}
export interface RunResultsProvenance {
  merge: AreaProvenanceEntry;
  known_positions: AreaProvenanceEntry;
  track_positions: AreaProvenanceEntry;
}
export interface HuntEntry {
  id: HuntId;
  title: string;
  summary: string;
  kind: 'search' | 'characterisation' | 'context';
  level: 'off' | 'validated' | 'characterisation' | 'experimental' | 'context';
  weight: 'light' | 'heavy';
  version: string;
  releases: string[];
  routes: HuntRoute[];
  availability: HuntAvailability;
  calibration: HuntCalibrationRef | null;
}
export interface HuntRoute {
  id: string;
  url: string;
  verified_at: string;
}
export interface HuntAvailability {
  state: 'available' | 'disabled';
  reason?: string;
}
export interface HuntCalibrationRef {
  id: string;
  measured_at: string;
}
/**
 * The row's identifiers in other catalogues, by catalogue (gaia_dr3, tic, ztf, ...). A catalogue can give one id or several.
 */
export interface HuntIds {
  [k: string]: string | string[];
}
/**
 * One value of the evidence list, with its provenance tag (A22.8.1). `method` says how a derived value was made, `assumption` what a model_dependent one assumed.
 */
export interface HuntEvidence {
  key: string;
  label: string;
  value: HuntEvidenceValue;
  unit?: string;
  uncertainty?: number;
  tag: HuntTag;
  method?: string;
  assumption?: string;
  probability?: number;
  note?: string;
}
/**
 * One vetting check and its result: pass, fail or not run (A22.5 step 5). A failed check moves the row to ruled_out.
 */
export interface HuntCheck {
  id: string;
  label: string;
  result: 'pass' | 'fail' | 'not_run';
  tag: HuntTag;
  note?: string;
}
/**
 * The outcome of one known-object query (A22.5, cross-matching). Every outcome carries a tag (A22.8.1): derived, or model_dependent for H4 (R-20). `fetched_at` is null when the query failed and a time otherwise (A22.8.2). none: the query ran and found nothing, which is the only case that may be worded "not in X". match: a known object, named in `identifier`. error: the query failed, so the row is unchecked and "not checked" is never "clean" (A22.3.6).
 */
export interface HuntMatch {
  catalogue: string;
  version: string;
  result: 'none' | 'match' | 'error';
  radius_arcsec: number;
  fetched_at: HuntUtcTime | null;
  identifier?: string;
  separation_arcsec?: number;
  tag: HuntTag;
}
/**
 * At most one status-dot caution on a row (A22.3.4).
 */
export interface HuntCaution {
  code: string;
  title: string;
  line: string;
}
/**
 * Completeness and purity for this row. The whole object is null on the row when the hunt version has no table, the row falls outside it, or the hunt is experimental (A22.7.3).
 */
export interface HuntRates {
  completeness?: HuntCompleteness;
  false_candidates?: HuntFalseCandidates;
}
/**
 * The completeness of the hunt version at the row's own expected signal-to-noise (R-5): the value, its interval, where it came from and the calibration table it came from. A rate without these is not shown (A22.3.6).
 */
export interface HuntCompleteness {
  value: number;
  /**
   * @minItems 2
   * @maxItems 2
   */
  band: [number, number];
  from: string;
  calibration_id: string;
  scope: string;
}
/**
 * The false-candidate rate measured on controls, with its range (R-5, A22.10.3).
 */
export interface HuntFalseCandidates {
  /**
   * @minItems 2
   * @maxItems 2
   */
  range: [number, number];
  per: string;
  /**
   * @minItems 1
   */
  controls: [string, ...string[]];
  tuned_on_controls: boolean;
  calibration_id: string;
}
/**
 * A verified route (R-4) that takes this row; empty for most rows.
 */
export interface HuntRowRoute {
  id: string;
  verified_at: HuntDate;
}
/**
 * One named series of the row's main chart (A22.3.5), tagged. points are [x, y] pairs.
 */
export interface HuntSeries {
  name: string;
  tag: HuntTag;
  x: string;
  y: string;
  points: [number, number][];
}
/**
 * A cutout or stamp of the row, served at .../rows/{row_id}/images/{name}.png.
 */
export interface HuntImage {
  name: string;
  label: string;
}
/**
 * Where one group of the row's values comes from (A5.2): the evidence keys it covers, their tag, and the survey and release (or the method) behind them.
 */
export interface HuntProvenanceEntry {
  /**
   * @minItems 1
   */
  keys: [string, ...string[]];
  tag: HuntTag;
  source: string;
  release?: string;
  fetched_at?: HuntUtcTime;
}
/**
 * The rows of one hunt, merged across units, with stable ids (A22.7.1, issue #224): GET /v1/runs/{run_id}/hunts/{hunt_id}/rows. A22.7.1 serves rows for a hunt that is done and answers 409 hunt_not_done otherwise. This schema also models the reply of a failed, stopped or not covered hunt, with `rows` empty and the reason in `missing`; that amends A22.7.1 and is proposed in Q-530 (point 9) for Moon to confirm.
 */
export interface HuntRows {
  hunt: HuntId;
  version: HuntVersion;
  state: HuntState;
  /**
   * The releases and the hunt version, and the coverage in words (A22.3.4): "Done · ZTF DR24 and TESS · variables v1.0 · 52,000 stars".
   */
  source_line: string;
  selection: HuntSelectionCut[];
  coverage: HuntCoverage;
  totals: HuntTotals;
  rows: HuntRowSummary[];
  /**
   * The hunt's method in a sentence, written by code from a template, never by a language model.
   */
  method: string;
  missing: HuntMissingCode[];
  provenance: HuntProvenanceEntry[];
  computed_at: HuntUtcTime;
  cached_at: HuntUtcTime | null;
}
/**
 * What the results list and the sky markers need of a row; the rest is at .../rows/{row_id}.
 */
export interface HuntRowSummary {
  row_id: HuntRowId;
  status: HuntRowStatus;
  title: string;
  facts: string;
  ra: HuntRa;
  dec: HuntDec;
  squares: number[];
}
/**
 * The completeness and purity table of one hunt version (A22.10.4, issue #251): GET /v1/hunts/{hunt_id}/calibration. Shape choices in Q-534.
 */
export interface HuntCalibration {
  calibration_id: string;
  hunt: HuntId;
  hunt_version: HuntVersion;
  scope: HuntCalibrationScope;
  measured_at: HuntUtcTime;
  /**
   * @minItems 1
   */
  fields: [HuntCalibrationField, ...HuntCalibrationField[]];
  /**
   * @minItems 1
   */
  axes: [HuntCalibrationAxis, ...HuntCalibrationAxis[]];
  /**
   * @minItems 1
   */
  covariates: [HuntCalibrationCovariate, ...HuntCalibrationCovariate[]];
  curve: HuntCalibrationCurve;
  /**
   * @minItems 1
   */
  completeness: [HuntCalibrationBin, ...HuntCalibrationBin[]];
  purity: HuntCalibrationPurity;
  threshold: HuntCalibrationThreshold;
  gate: HuntCalibrationGate;
  cost: HuntCalibrationCost;
  method: HuntCalibrationMethod;
  provenance: HuntCalibrationProvenance;
}
/**
 * One field the injections ran on, with the first and last epoch it covers.
 */
export interface HuntCalibrationField {
  name: string;
  moc: string;
  /**
   * @minItems 2
   * @maxItems 2
   */
  epochs: [HuntDate, HuntDate];
  sectors?: number[];
}
export interface HuntCalibrationAxis {
  key: string;
  /**
   * @minItems 2
   */
  edges: [number, number, ...number[]];
}
/**
 * The injected range of one covariate; a row outside it has no value (R-30).
 */
export interface HuntCalibrationCovariate {
  key: string;
  /**
   * @minItems 2
   * @maxItems 2
   */
  range: [number, number];
}
/**
 * The fitted completeness curve (R-29). The parameter names depend on the form.
 */
export interface HuntCalibrationCurve {
  form: string;
  params: {
    [k: string]: number;
  };
  band: string;
  n_bootstrap: number;
}
/**
 * One bin of injections. `bin` is the bin index on each axis, in the order of `axes`.
 */
export interface HuntCalibrationBin {
  /**
   * @minItems 1
   */
  bin: [number, ...number[]];
  n_injected: number;
  n_recovered: number;
  rate: number;
  /**
   * @minItems 2
   * @maxItems 2
   */
  ci: [number, number];
  interval: 'wilson' | 'jeffreys' | 'agresti_coull' | 'clopper_pearson';
}
/**
 * Purity from controls (A22.10.3). Held-out years are not required (R-25).
 */
export interface HuntCalibrationPurity {
  /**
   * @minItems 1
   */
  controls: [HuntCalibrationControl, ...HuntCalibrationControl[]];
  /**
   * @minItems 2
   * @maxItems 2
   */
  false_rate_range: [number, number];
  held_out?: HuntCalibrationHeldOut;
}
export interface HuntCalibrationControl {
  name: string;
  n_searched: number;
  n_false: number;
  tuned_on: boolean;
}
export interface HuntCalibrationHeldOut {
  cutoff: HuntDate;
  n_candidates: number;
  n_later_catalogued: number;
}
export interface HuntCalibrationThreshold {
  statistic: string;
  value: number;
  bound: boolean;
}
export interface HuntCalibrationGate {
  kind: 'reference_fields' | 'fixture' | 'every_run';
  catalogue: string;
  n_expected: number;
  n_recovered: number;
  passed: boolean;
  inputs_hash: string;
}
export interface HuntCalibrationCost {
  machine_hours: number;
  download_gb: number;
}
export interface HuntCalibrationMethod {
  seed: number;
  templates: string;
}
/**
 * Completeness and purity are model_dependent (A22.8.1).
 */
export interface HuntCalibrationProvenance {
  tag: 'model_dependent';
  assumption: string;
}
/**
 * selection.json of a hunt's export bundle (A22.7.5, issue #247): the selection function of one hunt in one run. Every key is always present; what is not known is null or empty and has its own line in `missing`. Shape choices in Q-539.
 */
export interface HuntSelectionFile {
  schema: 'hunt-selection/1';
  run_id: RunId;
  hunt: HuntId;
  hunt_version: HuntVersion;
  state: HuntState;
  synthetic: boolean;
  region: RunRegion;
  input_releases: string[];
  cuts: HuntSelectionFileCut[];
  /**
   * Only the queries known to have been sent.
   */
  queries: HuntSelectionQuery[];
  expected_count: number | null;
  /**
   * Names of the cuts that limit a magnitude.
   */
  magnitude_limits: string[];
  /**
   * Names of the cuts that limit a signal-to-noise.
   */
  snr_limits: string[];
  required_quality_flags: string[] | null;
  calibration_id: string | null;
  published_selection_function: HuntSelectionPublished;
  coverage: HuntSelectionArea;
  pending_decisions: {
    [k: string]: string;
  };
  /**
   * Hunt codes (A22.7.4) and `<file>: <reason>` lines.
   */
  missing: string[];
}
/**
 * One cut. `adql` is its ADQL clause, or null when none was given: the exact clause sent when `queries` lists a query, otherwise the clause the hunt defines, not known to have been sent. A rule applied to measured values is tagged derived, with its `formula`.
 */
export interface HuntSelectionFileCut {
  name: string;
  op: string | null;
  value: HuntCutValue;
  adql: string | null;
  tap_url: string | null;
  release: string | null;
  tag: 'derived';
  formula: string;
  source: string;
}
export interface HuntSelectionQuery {
  kind: 'count' | 'sample';
  adql: string;
  tap_url: string | null;
  table: string | null;
  fetched_at: string | null;
}
/**
 * Whether a published selection function (for example GaiaUnlimited) was applied.
 */
export interface HuntSelectionPublished {
  applied: boolean;
  name: string | null;
}
/**
 * The area searched. `moc` is the file beside this one, or null when no honest MOC can be written. The square counts are null for a catalogue hunt, which reports the whole patch (Q-497).
 */
export interface HuntSelectionArea {
  moc: 'coverage.moc.fits' | null;
  max_depth: number;
  squares_covered: number | null;
  squares_total: number | null;
  not_covered: HuntNotCovered[];
}

export const TAGS: readonly Tag[] = [
  'measured',
  'derived',
  'model_dependent',
  'inferred_from_analog',
  'artistic',
];

export const OBJECT_TYPES: readonly ObjectType[] = [
  'asteroid_shape',
  'asteroid_procedural',
  'comet',
  'brown_dwarf',
  'brown_dwarf_binary',
  'star_mira',
  'star_ttauri',
  'star',
  'candidate',
  'planet_rocky',
  'planet_water',
  'gas_giant',
  'nebula',
  'nova',
];

export const AREA_DOT_LABELS: readonly AreaDotLabel[] = ['glitch', 'star', 'fixed', 'mover'];

export const AREA_VERDICTS: readonly AreaVerdict[] = [
  'found_blind',
  'unexplained',
  'unchecked',
  'possible',
];

export const AREA_LINKERS: readonly AreaLinker[] = ['pairs', 'rate_grid'];
