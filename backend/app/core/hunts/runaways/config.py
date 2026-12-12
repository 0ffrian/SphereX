"""H8 thresholds (A22.9.8 steps 1 to 4; issues #228 and #229). Every number the sample, the speeds
and the selection use is named here, so the ADQL, the recorded cuts and the tests read one source.
Changing any of them is a hunt version bump (A22.5 step 4): ``VERSION`` keys the cache and the
calibration table.

Values marked ASSUMPTION are not fixed by the spec; the PRs for issues #228 and #229 list them.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

HUNT_ID = "runaways"
VERSION = "0.2.0"

# A22.9.8 step 1, starting values.
RUWE_MAX = 1.4
PARALLAX_OVER_ERROR_MIN = 10.0  # parallax better than 10 %; removes most OB stars beyond ~1 kpc
# ASSUMPTION: the spec says "no excess astrometric noise" without a number. Gaia's own
# significance of the excess noise (``astrometric_excess_noise_sig``) is 2 or less when the
# excess is not significant (Gaia DR3 datamodel).
EXCESS_NOISE_SIG_MAX = 2.0

# A22.9.8 step 2. The correction leaves residuals for bright blue stars (G < 11 to 13).
BRIGHT_G_MAX = 13.0
# ASSUMPTION: the spec gives no colour for "blue". OB stars are bluer than this even when
# reddened by a few tenths of a magnitude. A star with no colour counts as possibly blue.
BLUE_BP_RP_MAX = 0.5
# The spec says "a widened error" for these stars without a factor, and no sourced factor is chosen
# yet (Atish, PR #260 review). Until one is, the flag is set and the error stays the published
# Gaia error. Candidate sources, neither checked: El-Badry, Rix & Heintz 2021 (MNRAS 506, 2269)
# and Maiz Apellaniz 2022. ``pending()`` carries this into the selection function.

# R-6: no silent caps. A patch whose count passes this is refused as ``sample_limited``, never cut.
# ASSUMPTION: sized to what one synchronous TAP call and the cache hold comfortably.
ROW_LIMIT = 100_000
ROW_LIMIT_CRITERION = "row_limit"
# The data query answered a different number of stars than the count query (Q-537 point 11).
COUNT_MISMATCH_CRITERION = "count_mismatch"
# A circle that holds the box, sent with it so the archive can use its sky index (Q-537 point 7).
CIRCLE_MARGIN_DEG = 1e-4


# --- speeds (A22.9.8 step 3; issue #229) ---------------------------------------------------------

# km/s for 1 AU per Julian year (149 597 870.7 km / 31 557 600 s): 4.74 x mu (mas/yr) / parallax
# (mas) is the speed across the sky.
KM_S_PER_AU_YR = 4.740470463

# Galactic rotation and the Sun's motion: Reid et al. 2019, ApJ 885, 131 (arXiv:1910.03357), fit
# A5, the paper's adopted model (Table 3).
R0_KPC = 8.15  # Sun to Galactic centre
THETA0_KM_S = 236.0  # circular speed at the Sun
SUN_U_KM_S = 10.6  # towards the Galactic centre
SUN_V_KM_S = 10.7  # in the direction of rotation
SUN_W_KM_S = 7.6  # towards the north Galactic pole
# ASSUMPTION: the rotation curve is flat (THETA0_KM_S at every radius) and the Sun's height above
# the plane is 0. The errors of the Galaxy constants and the correlations between Gaia's
# astrometric quantities are not propagated.

MC_DRAWS = 1000  # A22.9.8 step 3
STREAM_TAG = 8  # keeps H8's random stream apart from other seeded code

# --- selection (A22.9.8 step 4, "Two classes, kept apart", R-43) ---------------------------------

RUNAWAY_2D_KM_S = 25.0  # peculiar speed across the sky, no radial velocity; strictly above
RUNAWAY_3D_KM_S = 30.0  # full peculiar speed; strictly above
# ASSUMPTION: R-43 asks for significance (speed / its error) but gives no number.
SIGNIFICANCE_MIN = 3.0
# ASSUMPTION: the spec says "upper main sequence" without limits. Absolute G (no extinction
# correction) brighter than 1.0 and BP-RP bluer than 0.5.
UPPER_MS_ABS_G_MAX = 1.0
UPPER_MS_BP_RP_MAX = 0.5
FAST_ROBUST_SIGMAS = 5.0  # A22.9.8 step 4
MAD_TO_SIGMA = 1.4826  # median absolute deviation to standard deviation, for a normal spread
# ASSUMPTION: below this many stars the patch's spread is not worth a threshold.
FAST_MIN_STARS = 20


@dataclass(frozen=True)
class Cut:
    """One selection cut: what the selection function records (A22.5)."""

    name: str
    value: float
    adql: str  # the exact clause as sent to the archive


def cuts() -> tuple[Cut, ...]:
    return (
        Cut("ruwe_max", RUWE_MAX, f"ruwe < {RUWE_MAX}"),
        Cut(
            "parallax_over_error_min",
            PARALLAX_OVER_ERROR_MIN,
            f"parallax_over_error > {PARALLAX_OVER_ERROR_MIN}",
        ),
        Cut(
            "astrometric_excess_noise_sig_max",
            EXCESS_NOISE_SIG_MAX,
            f"astrometric_excess_noise_sig <= {EXCESS_NOISE_SIG_MAX}",
        ),
    )


def pending() -> dict[str, str]:
    """Choices the hunt has not made, for the selection function (A22.5) to state as such."""
    return {"bright_blue_error_factor": "not decided"}


def selection_cuts() -> tuple[dict[str, Any], ...]:
    """The speed and selection thresholds, for the selection function (A22.5)."""
    named = {
        "runaway_2d_km_s_above": RUNAWAY_2D_KM_S,
        "runaway_3d_km_s_above": RUNAWAY_3D_KM_S,
        "significance_min": SIGNIFICANCE_MIN,
        "upper_ms_abs_g_below": UPPER_MS_ABS_G_MAX,
        "upper_ms_bp_rp_below": UPPER_MS_BP_RP_MAX,
        "fast_robust_sigmas_above": FAST_ROBUST_SIGMAS,
        "fast_min_stars": float(FAST_MIN_STARS),
        "monte_carlo_draws": float(MC_DRAWS),
        "r0_kpc": R0_KPC,
        "theta0_km_s": THETA0_KM_S,
        "sun_u_km_s": SUN_U_KM_S,
        "sun_v_km_s": SUN_V_KM_S,
        "sun_w_km_s": SUN_W_KM_S,
    }
    return tuple({"name": k, "value": v} for k, v in named.items())
