"""The single-frame limit and the should-be-seen sort (A22.9.4 stages A2 and A3, issue #223,
Q-532).

**A2** ``frame_limit``: the 5 sigma point-source limit at one position of one cutout, from the
``VARIANCE`` layer and the cutout's own PSF, as an AB magnitude at that pixel's wavelength
(``WCS-WAVE``). It is the noise of a PSF-weighted fit (``LIMIT_FORMULA``), the measurement stage
A4 will make. Pixels are masked as Discovery masks them (``dots.hardware_usable``). A position
that cannot give a limit returns ``NoLimit`` with a reason; no number is guessed.

Two PSF products are read, by extension name:

- ``EPSF`` (pipeline 7: QR3, DR1): a table of **effective** (pixel-integrated) PSFs per detector
  zone, sampled at ``OVSMPX`` x ``OVSMPY`` per pixel, so a native pixel takes the model's value at
  its centre (cubic convolution between samples).
- ``PSF`` (pipeline 6: QR2): a cube of **optical** PSFs, one plane per zone, ``OVERSAMP`` samples
  per pixel, so a native pixel takes the area-weighted sum of the samples it covers.

The cached QR2 cutouts hold neither (Q-20 strips ``PSF``): they answer ``psf_missing``.

**A3** ``sort_pairs``: each (rock, frame) pair with a predicted AB magnitude (stage A1, not built
here) is ``should_be_seen``, ``marginal`` or ``too_faint`` against that frame's limit. A rock
whose every pair is ``too_faint`` is listed and is not a miss.

Pure functions of their inputs: no network, no clock, no randomness.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
from numpy.typing import NDArray

from app.core.area.config import DEFAULT_AREA_CONFIG, AreaConfig
from app.core.area.dots import hardware_usable
from app.core.find import wcs
from app.core.measure import flags, solid_angle
from app.core.measure.photometry import NONFINITE, NONPOSITIVE_VARIANCE

F64 = NDArray[np.float64]

# Reasons of ``NoLimit``.
EXTENSION = "extension"
UNIT = "unit"
FLAGS_HEADER = "flags_header"
OUTSIDE_CUTOUT = "outside_cutout"
FLAGGED_PIXEL = "flagged_pixel"
WAVELENGTH = "wavelength"
PIXEL_AREA = "pixel_area"
PSF_MISSING = "psf_missing"
PSF_ZONE = "psf_zone"  # no way to tell which zone's PSF holds the position
PSF_HEADER = "psf_header"  # the QR1/QR2 zone-order header error (IRSA notice)
PSF_INVALID = "psf_invalid"

# Reasons of an unsorted (rock, frame) pair.
NO_PREDICTION = "no_prediction"
NO_LIMIT = "no_limit"  # followed by ":<NoLimit reason>" when the limit was tried

LIMIT_FORMULA = (
    "m_AB of F_lim = k * 1e12 * Omega / sqrt(sum_i P_i^2 / V_i) uJy; P = the cutout's PSF at the "
    "position on native pixels, normalised to sum 1 over the whole PSF stamp; V = VARIANCE "
    "((MJy/sr)^2); the sum runs over the pixels inside the cutout that carry no hardware flag "
    "(Stage 2's reject list without OUTLIER) and have finite IMAGE and VARIANCE > 0; Omega = pixel "
    "solid angle (sr) at the position; k = snr_limit. PSF-weighted fit with a known background: "
    "no background-fit, confusion or flux-calibration term"
)
SORT_FORMULA = (
    "margin = limit_mag_AB - predicted_mag_AB; should_be_seen when margin > 0 (predicted above "
    "snr_limit sigma); marginal when margin >= -2.5 log10(snr_limit / snr_marginal); else too_faint"
)


@dataclass(frozen=True)
class LimitConfig:
    """Recipe settings, not physical values. Kept out of ``AreaConfig``: a change here must not
    alter the area's ``params_hash``."""

    snr_limit: float = 5.0  # A22.9.4 A2 and A3
    # [verify] Q-532 (proposed): A22.9.4 names the "marginal" class but no bound; 3 sigma is the
    # depth stage E reads dots down to.
    snr_marginal: float = 3.0

    def __post_init__(self) -> None:
        if not 0.0 < self.snr_marginal <= self.snr_limit < math.inf:
            raise ValueError("need 0 < snr_marginal <= snr_limit")

    @property
    def marginal_margin_mag(self) -> float:
        """The lowest margin still ``marginal`` (negative)."""
        return -2.5 * math.log10(self.snr_limit / self.snr_marginal)


DEFAULT_LIMIT_CONFIG = LimitConfig()


# --- A2: the frame limit -------------------------------------------------------------------


@dataclass(frozen=True)
class FrameLimit:
    mag_ab: float  # the snr_limit sigma point-source limit
    flux_uJy: float  # the same limit as a flux density
    wavelength_um: float  # at the position, from WCS-WAVE
    bandwidth_um: float
    n_eff_px: float  # 1 / sum P^2 over the whole stamp (noise-equivalent pixels)
    unused_psf_fraction: float  # PSF flux on masked pixels or off the cutout
    psf_extension: str  # "EPSF" | "PSF"
    psf_zone: int  # 0-based row (EPSF) or plane (PSF) used
    snr: float
    tag: Literal["derived"] = "derived"
    formula: str = LIMIT_FORMULA


@dataclass(frozen=True)
class NoLimit:
    reason: str
    detail: str


@dataclass(frozen=True)
class PsfStamp:
    """The PSF on native pixels: ``values[j, i]`` belongs to pixel ``(x_first + i, y_first + j)``
    (0-based, FITS orientation); the values sum to 1."""

    values: F64
    x_first: int
    y_first: int
    extension: str
    zone: int


def _unit_is_variance(header: Any) -> bool:
    from astropy import units as u

    text = header.get("BUNIT")
    if not isinstance(text, str) or not text.strip():
        return False
    try:
        return bool(u.Unit(text) == (u.MJy / u.sr) ** 2)
    except ValueError:
        return False


def _nearest_zone(xc: F64, yc: F64, x: float, y: float) -> int:
    """The zone whose centre is nearest (IRSA PSF tutorial); ties take the lowest index."""
    return int(np.argmin((xc - x) ** 2 + (yc - y) ** 2))


def _overlap(x0: float, n: int, centre: float, oversample: int) -> tuple[int, F64]:
    """Optical PSF along one axis: ``(first pixel, W)`` with ``W[pixel, sample]`` the fraction of
    each sample's cell that lies inside each native pixel."""
    u = (np.arange(n, dtype=np.float64) - centre) / oversample  # sample offsets, native px
    half = 0.5 / oversample
    first = math.floor(x0 + u[0] - half + 0.5)
    last = math.floor(x0 + u[-1] + half + 0.5)
    lo = np.arange(first, last + 1, dtype=np.float64) - x0 - 0.5
    width = np.minimum(lo[:, None] + 1.0, u[None, :] + half) - np.maximum(
        lo[:, None], u[None, :] - half
    )
    return first, np.asarray(np.clip(width * oversample, 0.0, 1.0), dtype=np.float64)


def _cubic(x0: float, n: int, oversample: int) -> tuple[int, F64]:
    """Effective PSF along one axis: ``(first pixel, W)`` with ``W[pixel, sample]`` the cubic
    convolution weights (Keys, a = -0.5) of the model's value at each native pixel centre."""
    centre = (n - 1) / 2.0
    reach = centre / oversample  # the model's half width in native pixels
    first, last = math.ceil(x0 - reach), math.floor(x0 + reach)
    at = (np.arange(first, last + 1, dtype=np.float64) - x0) * oversample + centre
    t = np.abs(at[:, None] - np.arange(n, dtype=np.float64)[None, :])
    near = (1.5 * t - 2.5) * t * t + 1.0
    far = ((-0.5 * t + 2.5) * t - 4.0) * t + 2.0
    w = np.where(t <= 1.0, near, np.where(t < 2.0, far, 0.0))
    return first, np.asarray(w, dtype=np.float64)


def _stamp(
    model: F64, ax: tuple[int, F64], ay: tuple[int, F64], extension: str, zone: int
) -> PsfStamp | NoLimit:
    if not np.isfinite(model).all():
        return NoLimit(PSF_INVALID, f"{extension} zone {zone} holds non-finite values")
    values = np.asarray(ay[1] @ model @ ax[1].T, dtype=np.float64)
    total = float(values.sum())
    if not (math.isfinite(total) and total > 0.0):
        return NoLimit(PSF_INVALID, f"{extension} zone {zone} does not sum to a positive value")
    return PsfStamp(values / total, ax[0], ay[0], extension, zone)


def _effective_stamp(hdu: Any, x0: float, y0: float, det: tuple[float, float]) -> Any:
    try:
        sx, sy = int(hdu.header["OVSMPX"]), int(hdu.header["OVSMPY"])
        table = hdu.data
        xc = np.asarray(table["XCENTER"], dtype=np.float64)
        yc = np.asarray(table["YCENTER"], dtype=np.float64)
        models = table["EPSF"]
    except (KeyError, ValueError, TypeError) as exc:
        return NoLimit(PSF_INVALID, f"EPSF table: {exc}")
    if sx < 1 or sy < 1 or xc.size == 0 or not (np.isfinite(xc) & np.isfinite(yc)).all():
        return NoLimit(PSF_INVALID, "EPSF oversampling or zone centres are unusable")
    zone = _nearest_zone(xc, yc, *det)  # XCENTER, YCENTER are 0-based detector pixels
    model = np.asarray(models[zone], dtype=np.float64)
    if model.ndim != 2:
        return NoLimit(PSF_INVALID, "EPSF model is not 2-D")
    return _stamp(
        model, _cubic(x0, model.shape[1], sx), _cubic(y0, model.shape[0], sy), "EPSF", zone
    )


def _optical_stamp(hdu: Any, x0: float, y0: float, det: tuple[float, float]) -> Any:
    cube = np.asarray(hdu.data)
    header = hdu.header
    if cube.ndim != 3:
        return NoLimit(PSF_INVALID, "PSF is not a cube")
    try:
        oversample = int(header["OVERSAMP"])
        cx, cy = float(header["CRPIX1"]) - 1.0, float(header["CRPIX2"]) - 1.0
    except (KeyError, ValueError, TypeError) as exc:
        return NoLimit(PSF_INVALID, f"PSF header: {exc}")
    try:
        n = range(1, cube.shape[0] + 1)
        xc = np.array([float(header[f"XCTR_{i}"]) for i in n], dtype=np.float64)
        yc = np.array([float(header[f"YCTR_{i}"]) for i in n], dtype=np.float64)
    except (KeyError, ValueError, TypeError) as exc:
        return NoLimit(PSF_ZONE, f"PSF zone centres: {exc}")
    if oversample < 1:
        return NoLimit(PSF_INVALID, "PSF oversampling is unusable")
    # The planes are stored x-fastest. The QR1/QR2 header error lists the zone centres y-fastest,
    # which picks the wrong plane (IRSA "PSF Extension Header Error"), so such a header is refused.
    if not np.array_equal(np.lexsort((xc, yc)), np.arange(xc.size)):
        return NoLimit(PSF_HEADER, "PSF zone centres are not listed x-fastest (re-pull the frame)")
    # XCTR, YCTR count detector pixels from 1.
    zone = _nearest_zone(xc, yc, det[0] + 1.0, det[1] + 1.0)
    model = np.asarray(cube[zone], dtype=np.float64)
    return _stamp(
        model,
        _overlap(x0, model.shape[1], cx, oversample),
        _overlap(y0, model.shape[0], cy, oversample),
        "PSF",
        zone,
    )


def psf_stamp(hdul: Any, x0: float, y0: float) -> PsfStamp | NoLimit:
    """The cutout's PSF at ``(x0, y0)`` (0-based, FITS orientation) on native pixels."""
    name = next((n for n in ("EPSF", "PSF") if n in hdul), None)
    if name is None:
        return NoLimit(PSF_MISSING, "the cutout has no EPSF or PSF extension")
    header = hdul["IMAGE"].header
    try:
        # "0-based active pixel coordinates" (alternate WCS A): detector = FITS pixel - CRPIXnA.
        det = (
            x0 + 1.0 - float(header["CRPIX1A"]),
            y0 + 1.0 - float(header["CRPIX2A"]),
        )
    except (KeyError, ValueError, TypeError) as exc:
        return NoLimit(PSF_ZONE, f"no detector position of the cutout: {exc}")
    reader = _effective_stamp if name == "EPSF" else _optical_stamp
    out: PsfStamp | NoLimit = reader(hdul[name], x0, y0, det)
    return out


def frame_limit(
    hdul: Any,
    x0: float,
    y0: float,
    cfg: LimitConfig = DEFAULT_LIMIT_CONFIG,
    area_cfg: AreaConfig = DEFAULT_AREA_CONFIG,
) -> FrameLimit | NoLimit:
    """A22.9.4 A2 at ``(x0, y0)`` (0-based, FITS orientation) in one open cutout."""
    from astropy import units as u

    for ext in ("IMAGE", "FLAGS", "VARIANCE"):
        if ext not in hdul:
            return NoLimit(EXTENSION, f"no {ext} extension")
    if not _unit_is_variance(hdul["VARIANCE"].header):
        bunit = hdul["VARIANCE"].header.get("BUNIT")
        return NoLimit(UNIT, f"VARIANCE BUNIT {bunit!r} is not (MJy/sr)^2")
    shapes = {np.shape(hdul[n].data) for n in ("IMAGE", "FLAGS", "VARIANCE")}
    if len(shapes) != 1 or len(next(iter(shapes))) != 2:
        return NoLimit(EXTENSION, "IMAGE, VARIANCE and FLAGS shapes differ")
    bits = flags.bits_by_name(hdul["FLAGS"].header)
    if not bits:
        return NoLimit(FLAGS_HEADER, "FLAGS header names no bits")
    image, var, flag_arr, usable = hardware_usable(hdul, area_cfg)
    ny, nx = image.shape
    if not (math.isfinite(x0) and math.isfinite(y0) and wcs.inside(x0, y0, nx, ny)):
        return NoLimit(OUTSIDE_CUTOUT, f"({x0}, {y0}) is outside the {nx} x {ny} cutout")
    ix, iy = math.floor(x0 + 0.5), math.floor(y0 + 0.5)
    if not usable[iy, ix]:
        names = flags.names_set([int(flag_arr[iy, ix])], area_cfg.measure.reject_flags, bits)
        if not (math.isfinite(image[iy, ix]) and math.isfinite(var[iy, ix])):
            names.append(NONFINITE)
        elif var[iy, ix] <= 0.0:
            names.append(NONPOSITIVE_VARIANCE)
        return NoLimit(FLAGGED_PIXEL, ", ".join(names))
    wave = wcs.wavelength_at(hdul, x0, y0) if "WCS-WAVE" in hdul else None
    if wave is None:
        return NoLimit(WAVELENGTH, "no wavelength from WCS-WAVE at the position")
    omega = solid_angle.pixel_solid_angle_sr(hdul["IMAGE"].header, x0, y0)
    if omega is None:
        return NoLimit(PIXEL_AREA, "no pixel solid angle from the WCS")
    stamp = psf_stamp(hdul, x0, y0)
    if isinstance(stamp, NoLimit):
        return stamp

    sh, sw = stamp.values.shape
    xa, xb = max(stamp.x_first, 0), min(stamp.x_first + sw, nx)
    ya, yb = max(stamp.y_first, 0), min(stamp.y_first + sh, ny)
    p = stamp.values[
        ya - stamp.y_first : yb - stamp.y_first, xa - stamp.x_first : xb - stamp.x_first
    ]
    good = usable[ya:yb, xa:xb]
    # np.where, never p^2 / V over the whole window: a masked V can be NaN or zero.
    information = float(np.sum(np.where(good, p * p / np.where(good, var[ya:yb, xa:xb], 1.0), 0.0)))
    if not (math.isfinite(information) and information > 0.0):
        return NoLimit(PSF_INVALID, "the PSF has no weight on a usable pixel")
    flux = cfg.snr_limit * float((1.0 * u.MJy).to_value(u.uJy)) * omega / math.sqrt(information)
    if not (math.isfinite(flux) and flux > 0.0):
        return NoLimit(PSF_INVALID, "the limit is not a positive finite flux")
    return FrameLimit(
        mag_ab=float((flux * u.uJy).to_value(u.ABmag)),
        flux_uJy=flux,
        wavelength_um=wave[0],
        bandwidth_um=wave[1],
        n_eff_px=float(1.0 / np.sum(stamp.values**2)),
        unused_psf_fraction=max(1.0 - float(np.sum(np.where(good, p, 0.0))), 0.0),
        psf_extension=stamp.extension,
        psf_zone=stamp.zone,
        snr=cfg.snr_limit,
    )


# --- A3: the sort --------------------------------------------------------------------------

Verdict = Literal["should_be_seen", "marginal", "too_faint"]
SHOULD_BE_SEEN: Verdict = "should_be_seen"
MARGINAL: Verdict = "marginal"
TOO_FAINT: Verdict = "too_faint"


@dataclass(frozen=True)
class Prediction:
    """Stage A1's output for one (rock, frame): the AB magnitude **at that frame's wavelength at
    the rock's position** (not a V magnitude), or ``None`` when it could not be predicted."""

    rock_id: str
    frame_id: str
    mag_ab: float | None
    assumption: str  # the flux model (provenance of a model_dependent value)
    tag: Literal["model_dependent"] = "model_dependent"


@dataclass(frozen=True)
class SortedPair:
    """One (rock, frame). ``verdict`` and ``margin_mag`` rest on the prediction, so they carry its
    tag and assumption; an unsorted pair has neither, and a ``reason``."""

    prediction: Prediction
    limit: FrameLimit | None
    verdict: Verdict | None
    margin_mag: float | None  # limit - predicted; positive = brighter than the limit
    reason: str | None = None
    tag: Literal["model_dependent"] = "model_dependent"


@dataclass(frozen=True)
class AuditSort:
    pairs: tuple[SortedPair, ...]  # by (rock_id, frame_id)
    # Rocks with every pair sorted ``too_faint``: listed, never counted as misses. A rock with an
    # unsorted pair is not here, since that frame might have shown it.
    too_faint_everywhere: tuple[str, ...]
    snr_limit: float  # the values of SORT_FORMULA's thresholds
    snr_marginal: float
    # The list rests on the predictions; each pair holds its own assumption.
    tag: Literal["model_dependent"] = "model_dependent"
    formula: str = SORT_FORMULA


def classify(margin_mag: float, cfg: LimitConfig = DEFAULT_LIMIT_CONFIG) -> Verdict:
    if margin_mag > 0.0:
        return SHOULD_BE_SEEN
    if margin_mag >= cfg.marginal_margin_mag:
        return MARGINAL
    return TOO_FAINT


def _sort_one(p: Prediction, limit: FrameLimit | NoLimit | None, cfg: LimitConfig) -> SortedPair:
    found = limit if isinstance(limit, FrameLimit) else None
    if p.mag_ab is None or not math.isfinite(p.mag_ab):
        return SortedPair(p, found, None, None, NO_PREDICTION)
    if not p.assumption.strip():
        raise ValueError(f"a predicted magnitude needs an assumption: {p.rock_id} {p.frame_id}")
    if found is None:
        why = f"{NO_LIMIT}:{limit.reason}" if isinstance(limit, NoLimit) else NO_LIMIT
        return SortedPair(p, None, None, None, why)
    if found.snr != cfg.snr_limit:
        raise ValueError("the limit and the sort use different signal-to-noise values")
    margin = found.mag_ab - p.mag_ab
    return SortedPair(p, found, classify(margin, cfg), margin)


def sort_pairs(
    predictions: Sequence[Prediction],
    limits: Mapping[tuple[str, str], FrameLimit | NoLimit],
    cfg: LimitConfig = DEFAULT_LIMIT_CONFIG,
) -> AuditSort:
    """A22.9.4 A3. ``limits`` is keyed by ``(rock_id, frame_id)``: a limit belongs to the rock's
    position in that frame. A pair listed twice is an error."""
    ordered = sorted(predictions, key=lambda p: (p.rock_id, p.frame_id))
    keys = [(p.rock_id, p.frame_id) for p in ordered]
    if len(set(keys)) != len(keys):
        raise ValueError("a (rock, frame) pair is predicted twice")
    pairs = tuple(_sort_one(p, limits.get(k), cfg) for k, p in zip(keys, ordered, strict=True))
    rocks: dict[str, bool] = {}
    for s in pairs:
        rock = s.prediction.rock_id
        rocks[rock] = rocks.get(rock, True) and s.verdict == TOO_FAINT
    never = tuple(r for r, faint in rocks.items() if faint)
    return AuditSort(pairs, never, cfg.snr_limit, cfg.snr_marginal)
