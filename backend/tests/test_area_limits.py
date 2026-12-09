"""Frame limit and should-be-seen sort (A22.9.4 A2, A3; issue #223, Q-532). Synthetic frames
with a known variance and PSF, and the recorded cutouts. Network blocked (conftest).

The expected limits are worked out here from the Gaussian's own pixel integrals (``erf``) and the
pixel scale, not from the module's PSF code.
"""

from __future__ import annotations

import io
import math
import random
from typing import Any

import numpy as np
import pytest
from astropy.io import fits

from app.core.area import limits as lim
from app.core.area.limits import FrameLimit, LimitConfig, NoLimit, Prediction, frame_limit
from app.core.find import wcs
from tests.area_synth import AreaSynth, gaussian_pixels
from tests.helpers import entries
from tests.measure_synth import PIXEL_ARCSEC

SIGMA = 0.9  # native px, the synthetic PSF's width
VAR = 1.0e-3  # (MJy/sr)^2
OMEGA = math.radians(PIXEL_ARCSEC / 3600.0) ** 2
# AB zero point: m = -2.5 log10(f_nu / erg s-1 cm-2 Hz-1) - 48.6 (Oke and Gunn 1983); 1 uJy = 1e-29.
AB_ZERO_UJY = 10 ** (-48.6 / 2.5) / 1e-29
CRPIXA = (-499.0, -699.0)  # cutout pixel (0, 0) is detector pixel (500, 700)
TOL_MAG = 0.01  # the stated tolerance of the synthetic limits


def expected_mag(
    x0: float, y0: float, var: Any = VAR, usable: Any = None, sigma: float = SIGMA
) -> float:
    """5 sigma AB limit of a PSF-weighted fit, from the analytic pixel-integrated Gaussian."""
    p = gaussian_pixels(40, 40, x0, y0, 1.0, sigma)
    w = p**2 / np.broadcast_to(var, p.shape)
    if usable is not None:
        w = np.where(usable, w, 0.0)
    flux_ujy = 5.0 * 1e12 * OMEGA / math.sqrt(float(w.sum()))
    return -2.5 * math.log10(flux_ujy / AB_ZERO_UJY)


def optical_psf(
    oversample: int = 10, n: int = 101, zones: int = 2, widths: tuple[float, ...] = ()
) -> fits.ImageHDU:
    """A QR2-style cube: each sample is the Gaussian integrated over its own cell."""
    s = widths or (SIGMA,) * (zones * zones)
    c = (n - 1) / 2.0
    cube = np.stack([gaussian_pixels(n, n, c, c, 1.0, w * oversample) for w in s])
    h = fits.Header()
    h["CRPIX1"], h["CRPIX2"] = c + 1.0, c + 1.0
    h["OVERSAMP"] = oversample
    size = 2040.0 / zones
    for j in range(zones):
        for i in range(zones):
            k = j * zones + i + 1  # x-fastest, as the fixed headers list them
            h[f"XCTR_{k}"] = (i + 0.5) * size + 0.5
            h[f"YCTR_{k}"] = (j + 0.5) * size + 0.5
    return fits.ImageHDU(cube, h, name="PSF")


def effective_psf(
    oversample: int = 5, n: int = 33, widths: tuple[float, ...] = (SIGMA,)
) -> fits.BinTableHDU:
    """A QR3/DR1-style table: each sample is the pixel-integrated Gaussian at its offset, the
    grid normalised to sum 1 as the archive's is. One zone per width, along x."""
    off = (np.arange(n) - (n - 1) / 2.0) / oversample
    models = []
    for w in widths:
        one = np.array(
            [
                0.5 * (math.erf((u + 0.5) / (w * math.sqrt(2))))
                - 0.5 * (math.erf((u - 0.5) / (w * math.sqrt(2))))
                for u in off
            ]
        )
        m = np.outer(one, one)
        models.append(m / m.sum())
    size = 2040.0 / len(widths)
    cols = [
        fits.Column("XCENTER", "E", array=[(i + 0.5) * size - 0.5 for i in range(len(widths))]),
        fits.Column("YCENTER", "E", array=[1019.5] * len(widths)),
        fits.Column("EPSF", f"{n * n}D", dim=f"({n},{n})", array=np.stack(models)),
    ]
    hdu = fits.BinTableHDU.from_columns(cols, name="EPSF")
    hdu.header["OVSMPX"] = oversample
    hdu.header["OVSMPY"] = oversample
    return hdu


# A lopsided PSF, (weight, dx, dy) per Gaussian: a wing offset by different amounts in x and y, so a
# transposed or mirrored model gives different pixel values.
LOPSIDED = ((0.7, 0.0, 0.0), (0.3, 1.0, 0.4))


def lopsided_optical_psf(oversample: int = 10, n: int = 121) -> fits.ImageHDU:
    hdu = optical_psf(oversample, n, zones=1)
    c = (n - 1) / 2.0
    hdu.data = sum(
        gaussian_pixels(n, n, c + dx * oversample, c + dy * oversample, w, SIGMA * oversample)
        for w, dx, dy in LOPSIDED
    )[None]
    return hdu


def lopsided_effective_psf(oversample: int = 5, n: int = 61) -> fits.BinTableHDU:
    hdu = effective_psf(oversample, n)
    off = (np.arange(n) - (n - 1) / 2.0) / oversample

    def axis(centre: float) -> Any:
        k = SIGMA * math.sqrt(2)
        return np.array(
            [
                0.5 * (math.erf((u - centre + 0.5) / k) - math.erf((u - centre - 0.5) / k))
                for u in off
            ]
        )

    model = sum(w * np.outer(axis(dy), axis(dx)) for w, dx, dy in LOPSIDED)
    hdu.data["EPSF"][0] = model / model.sum()
    return hdu


def frame(psf: Any = None, s: AreaSynth | None = None, crpixa: Any = CRPIXA) -> fits.HDUList:
    """A synthetic cutout read back from bytes (as the pipeline opens it)."""
    h = (s or AreaSynth(nx=40, ny=40, var=VAR)).hdul()
    if crpixa is not None:
        h["IMAGE"].header["CRPIX1A"], h["IMAGE"].header["CRPIX2A"] = crpixa
    if psf is not None:
        h.append(psf)
    buf = io.BytesIO()
    h.writeto(buf)
    return wcs.open_fits(buf.getvalue())


def ok(result: FrameLimit | NoLimit) -> FrameLimit:
    assert isinstance(result, FrameLimit), result
    return result


PHASES = [(19.0, 20.0), (19.25, 20.0), (19.5, 20.5), (18.63, 21.37)]


# ------------------------------------------------------------------- A2: the limit


@pytest.mark.parametrize("psf", [optical_psf, effective_psf], ids=["PSF", "EPSF"])
@pytest.mark.parametrize("xy", PHASES)
def test_limit_matches_the_analytic_five_sigma(psf: Any, xy: tuple[float, float]) -> None:
    got = ok(frame_limit(frame(psf()), *xy))
    assert got.mag_ab == pytest.approx(expected_mag(*xy), abs=TOL_MAG)
    assert got.flux_uJy == pytest.approx(AB_ZERO_UJY * 10 ** (-0.4 * got.mag_ab), rel=1e-3)
    assert got.snr == 5.0 and got.tag == "derived" and "VARIANCE" in got.formula
    assert got.unused_psf_fraction == pytest.approx(0.0, abs=1e-6)


@pytest.mark.parametrize("psf", [lopsided_optical_psf, lopsided_effective_psf], ids=["PSF", "EPSF"])
def test_a_lopsided_psf_keeps_its_orientation(psf: Any) -> None:
    x0, y0 = 19.25, 20.4
    stamp = lim.psf_stamp(frame(psf()), x0, y0)
    assert isinstance(stamp, lim.PsfStamp), stamp
    got = np.zeros((40, 40))
    h, w = stamp.values.shape
    got[stamp.y_first : stamp.y_first + h, stamp.x_first : stamp.x_first + w] = stamp.values
    want = sum(gaussian_pixels(40, 40, x0 + dx, y0 + dy, wt, SIGMA) for wt, dx, dy in LOPSIDED)
    assert np.abs(got - want).max() < 1e-3


def test_noise_equivalent_pixels_of_a_wide_gaussian() -> None:
    """Well sampled, N_eff tends to 4 pi sigma_pix^2 with sigma_pix^2 = sigma^2 + 1/12 (the pixel's
    own width). The oversample-10, 101-sample cube holds +-5 px, so sigma 1.2 px fits."""
    sigma = 1.2
    got = ok(frame_limit(frame(optical_psf(widths=(sigma,) * 4)), 19.2, 20.4))
    assert got.n_eff_px == pytest.approx(4 * math.pi * (sigma**2 + 1 / 12), rel=0.01)


def test_limit_follows_the_noise_level() -> None:
    quiet = ok(frame_limit(frame(effective_psf()), 19.0, 20.0))
    loud = ok(frame_limit(frame(effective_psf(), AreaSynth(nx=40, ny=40, var=4 * VAR)), 19.0, 20.0))
    assert quiet.mag_ab - loud.mag_ab == pytest.approx(2.5 * math.log10(2.0), abs=1e-4)


def test_limit_is_the_scatter_of_a_psf_fit_to_noise() -> None:
    """Seeded noise of the stated variance: the fitted flux scatters by limit / 5."""
    x0, y0 = 19.3, 20.2
    got = ok(frame_limit(frame(optical_psf()), x0, y0))
    p = gaussian_pixels(40, 40, x0, y0, 1.0, SIGMA)
    noise = np.random.default_rng(5).normal(0.0, math.sqrt(VAR), (20000, 40, 40))
    fitted = np.tensordot(noise, p, axes=2) / np.sum(p**2) * OMEGA * 1e12
    assert 5.0 * fitted.std() == pytest.approx(got.flux_uJy, rel=0.02)


def test_varying_variance_is_weighted_per_pixel() -> None:
    s = AreaSynth(nx=40, ny=40, var=VAR)
    s.variance[:, 20:] *= 9.0
    got = ok(frame_limit(frame(effective_psf(), s), 19.4, 20.0))
    assert got.mag_ab == pytest.approx(expected_mag(19.4, 20.0, var=s.variance), abs=TOL_MAG)


def test_masked_neighbours_are_left_out_and_cost_depth() -> None:
    s = AreaSynth(nx=40, ny=40, var=VAR).set_flag(20, 20, "HOT")
    s.variance[21, 19] = 0.0
    s.image[19, 19] = np.nan
    got = ok(frame_limit(frame(effective_psf(), s), 19.0, 20.0))
    usable = np.ones((40, 40), dtype=bool)
    for x, y in ((20, 20), (19, 21), (19, 19)):
        usable[y, x] = False
    assert got.mag_ab == pytest.approx(expected_mag(19.0, 20.0, usable=usable), abs=TOL_MAG)
    assert got.mag_ab < expected_mag(19.0, 20.0)
    assert got.unused_psf_fraction > 0.2


def test_position_near_the_edge_uses_the_pixels_there_are() -> None:
    got = ok(frame_limit(frame(effective_psf()), 0.0, 20.0))
    assert got.mag_ab == pytest.approx(expected_mag(0.0, 20.0), abs=TOL_MAG)
    assert got.unused_psf_fraction > 0.2


def test_outlier_is_not_masked() -> None:
    s = AreaSynth(nx=40, ny=40, var=VAR).set_flag(19, 20, "OUTLIER", "SOURCE")
    assert ok(frame_limit(frame(effective_psf(), s), 19.0, 20.0)).unused_psf_fraction < 1e-6


@pytest.mark.parametrize(
    ("change", "detail"),
    [("flag", "HOT"), ("nan", "NONFINITE"), ("variance", "NONPOSITIVE_VARIANCE")],
)
def test_a_flagged_pixel_gives_a_reason_not_a_number(change: str, detail: str) -> None:
    s = AreaSynth(nx=40, ny=40, var=VAR)
    if change == "flag":
        s.set_flag(19, 20, "HOT")
    elif change == "nan":
        s.image[20, 19] = np.nan
    else:
        s.variance[20, 19] = 0.0
    got = frame_limit(frame(effective_psf(), s), 19.2, 19.8)
    assert got == NoLimit(lim.FLAGGED_PIXEL, detail)


@pytest.mark.parametrize("xy", [(-0.6, 5.0), (5.0, 39.6), (math.nan, 5.0)])
def test_outside_the_cutout(xy: tuple[float, float]) -> None:
    got = frame_limit(frame(effective_psf()), *xy)
    assert isinstance(got, NoLimit) and got.reason == lim.OUTSIDE_CUTOUT


def _reason(h: fits.HDUList) -> str:
    got = frame_limit(h, 19.0, 20.0)
    assert isinstance(got, NoLimit), got
    return got.reason


def test_missing_inputs_give_reasons() -> None:
    assert _reason(frame()) == lim.PSF_MISSING
    assert _reason(frame(effective_psf(), crpixa=None)) == lim.PSF_ZONE
    assert _reason(frame(effective_psf(), AreaSynth(nx=40, ny=40, mp_keys=False))) == (
        lim.FLAGS_HEADER
    )
    assert _reason(frame(effective_psf(), AreaSynth(nx=40, ny=40, var_bunit="MJy / sr"))) == (
        lim.UNIT
    )
    h = frame(effective_psf())
    del h["WCS-WAVE"]
    assert _reason(h) == lim.WAVELENGTH
    h = frame(effective_psf())
    del h["VARIANCE"]
    assert _reason(h) == lim.EXTENSION
    bad = effective_psf()
    del bad.header["OVSMPX"]
    assert _reason(frame(bad)) == lim.PSF_INVALID
    nan = optical_psf()
    nan.data[:] = np.nan
    assert _reason(frame(nan)) == lim.PSF_INVALID


def test_the_qr2_header_error_is_refused() -> None:
    """IRSA's error lists the zone centres y-fastest while the planes are stored x-fastest."""
    psf = optical_psf()
    for key in ("XCTR", "YCTR"):
        psf.header[f"{key}_2"], psf.header[f"{key}_3"] = (
            psf.header[f"{key}_3"],
            psf.header[f"{key}_2"],
        )
    assert _reason(frame(psf)) == lim.PSF_HEADER


@pytest.mark.parametrize(
    ("psf", "zone"),
    [
        (lambda: optical_psf(widths=(0.7, 0.9, 1.1, 1.3)), 1),
        (lambda: effective_psf(widths=(0.7, 0.9)), 1),
    ],
    ids=["PSF", "EPSF"],
)
def test_the_zone_comes_from_the_detector_position(psf: Any, zone: int) -> None:
    """The cutout sits at detector x 1500, y 700: the second zone along x, the first along y."""
    got = ok(frame_limit(frame(psf(), crpixa=(-1499.0, -699.0)), 19.0, 20.0))
    assert got.psf_zone == zone
    assert got.mag_ab == pytest.approx(expected_mag(19.0, 20.0, sigma=0.9), abs=TOL_MAG)


def test_wavelength_is_the_cutouts_own_at_the_position() -> None:
    h = frame(effective_psf())
    got = ok(frame_limit(h, 5.0, 30.0))
    assert (got.wavelength_um, got.bandwidth_um) == wcs.wavelength_at(h, 5.0, 30.0)


def test_limit_is_deterministic() -> None:
    a = frame_limit(frame(optical_psf()), 19.3, 20.1)
    b = frame_limit(frame(optical_psf()), 19.3, 20.1)
    assert repr(a) == repr(b)


def test_recorded_cutouts_hold_no_psf_so_give_no_number() -> None:
    """Q-20: the cache strips the PSF, so no recorded cutout can give a limit."""
    recorded = entries("irsa_cutout")
    assert recorded
    for _, body in recorded:
        with wcs.open_fits(body) as h:
            assert "PSF" not in h and "EPSF" not in h
            ny, nx = h["IMAGE"].data.shape
            got = frame_limit(h, (nx - 1) / 2, (ny - 1) / 2)
        assert isinstance(got, NoLimit)
        assert got.reason in (lim.PSF_MISSING, lim.FLAGGED_PIXEL)


def _flat(var: float) -> FrameLimit:
    s = AreaSynth(nx=40, ny=40, var=var)
    return ok(frame_limit(frame(effective_psf(), s), 19.0, 20.0))


def test_recorded_cutout_with_a_synthetic_psf() -> None:
    """Real IMAGE, FLAGS, VARIANCE, WCS and WCS-WAVE with the synthetic PSF added: the limit
    follows from the real variance (no recorded cutout holds a PSF)."""
    found = 0
    for _, body in entries("irsa_cutout"):
        h = wcs.open_fits(body)
        h.append(effective_psf())
        ny, nx = h["IMAGE"].data.shape
        x0, y0 = (nx - 1) / 2 + 7.0, (ny - 1) / 2 + 5.0
        got = frame_limit(h, x0, y0)
        if not isinstance(got, FrameLimit) or got.unused_psf_fraction > 1e-3:
            continue
        found += 1
        var = np.asarray(h["VARIANCE"].data, dtype=float)
        near = var[int(y0) - 2 : int(y0) + 3, int(x0) - 2 : int(x0) + 3]
        # Between the limits of a flat frame at the largest and smallest variance nearby, with
        # half a magnitude of room for the PSF wings and the pixel scale.
        assert _flat(float(near.max())).mag_ab - 0.5 <= got.mag_ab
        assert got.mag_ab <= _flat(float(near.min())).mag_ab + 0.5
    assert found > 0


# ------------------------------------------------------------------- A3: the sort


def limit_at(mag: float) -> FrameLimit:
    return FrameLimit(mag, 1.0, 1.5, 0.04, 3.4, 0.0, "EPSF", 0, 5.0)


def predicted(rock: str, frame_id: str, mag: float | None) -> Prediction:
    return Prediction(rock, frame_id, mag, "flat reflectance (test)")


def audit() -> tuple[list[Prediction], dict[tuple[str, str], FrameLimit | NoLimit]]:
    preds = [
        predicted("bright", "f1", 17.0),
        predicted("bright", "f2", 21.0),
        predicted("edge", "f1", 19.3),
        predicted("faint", "f1", 21.0),
        predicted("faint", "f2", 22.5),
        predicted("holes", "f1", 23.0),
        predicted("holes", "f2", 23.0),
        predicted("unpredicted", "f1", None),
        predicted("unpredicted", "f2", math.nan),
    ]
    limits: dict[tuple[str, str], FrameLimit | NoLimit] = {
        (p.rock_id, p.frame_id): limit_at(19.0) for p in preds
    }
    limits[("holes", "f2")] = NoLimit(lim.FLAGGED_PIXEL, "HOT")
    return preds, limits


def test_sort_returns_the_three_classes_and_the_never_visible_list() -> None:
    got = lim.sort_pairs(*audit())
    by = {(s.prediction.rock_id, s.prediction.frame_id): s for s in got.pairs}
    assert by[("bright", "f1")].verdict == "should_be_seen"
    assert by[("bright", "f1")].margin_mag == pytest.approx(2.0)
    assert by[("bright", "f2")].verdict == "too_faint"
    assert by[("edge", "f1")].verdict == "marginal"
    assert by[("edge", "f1")].margin_mag == pytest.approx(-0.3)
    assert by[("faint", "f2")].margin_mag == pytest.approx(-3.5)
    assert got.too_faint_everywhere == ("faint",)
    assert (got.tag, got.snr_limit, got.snr_marginal) == ("model_dependent", 5.0, 3.0)
    assert all(s.tag == s.prediction.tag == "model_dependent" for s in got.pairs)
    assert all(s.limit is None or s.limit.tag == "derived" for s in got.pairs)


def test_an_unsorted_pair_has_a_reason_and_keeps_the_rock_off_the_list() -> None:
    preds, limits = audit()
    del limits[("holes", "f1")]
    got = lim.sort_pairs(preds, limits)
    reasons = {(s.prediction.rock_id, s.prediction.frame_id): s.reason for s in got.pairs}
    assert reasons[("holes", "f1")] == "no_limit"
    assert reasons[("holes", "f2")] == "no_limit:flagged_pixel"
    assert reasons[("unpredicted", "f1")] == reasons[("unpredicted", "f2")] == "no_prediction"
    for s in got.pairs:
        assert (s.verdict is None) == (s.margin_mag is None) == (s.reason is not None)
    assert "holes" not in got.too_faint_everywhere
    assert "unpredicted" not in got.too_faint_everywhere


def test_class_bounds() -> None:
    cfg = LimitConfig()
    floor = -2.5 * math.log10(5.0 / 3.0)
    assert cfg.marginal_margin_mag == pytest.approx(floor)
    assert lim.classify(1e-9) == "should_be_seen"
    assert lim.classify(0.0) == "marginal"
    assert lim.classify(cfg.marginal_margin_mag) == "marginal"
    assert lim.classify(cfg.marginal_margin_mag - 1e-9) == "too_faint"
    with pytest.raises(ValueError):
        LimitConfig(snr_marginal=6.0)


def test_sort_is_deterministic_in_any_input_order() -> None:
    preds, limits = audit()
    first = lim.sort_pairs(preds, limits)
    for seed in range(5):
        shuffled = preds[:]
        random.Random(seed).shuffle(shuffled)
        items = list(limits.items())
        random.Random(seed).shuffle(items)
        assert repr(lim.sort_pairs(shuffled, dict(items))) == repr(first)


def test_sort_refuses_bad_input() -> None:
    p = predicted("a", "f1", 18.0)
    with pytest.raises(ValueError, match="twice"):
        lim.sort_pairs([p, p], {})
    with pytest.raises(ValueError, match="assumption"):
        lim.sort_pairs([Prediction("a", "f1", 18.0, " ")], {("a", "f1"): limit_at(19.0)})
    with pytest.raises(ValueError, match="signal-to-noise"):
        lim.sort_pairs([p], {("a", "f1"): limit_at(19.0)}, LimitConfig(snr_limit=4.0))


def test_no_predictions() -> None:
    got = lim.sort_pairs([], {})
    assert got.pairs == () and got.too_faint_everywhere == ()
