"""H8 thresholds (A22.9.8 steps 1 and 2; issue #228). Every number the sample uses is named here, so
the ADQL, the recorded cuts and the tests read one source. Changing any of them is a hunt version
bump (A22.5 step 4): ``VERSION`` keys the cache and the calibration table.

Values marked ASSUMPTION are not fixed by the spec; the PR for issue #228 lists them for Atish.
"""

from __future__ import annotations

from dataclasses import dataclass

HUNT_ID = "runaways"
VERSION = "0.1.0"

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
