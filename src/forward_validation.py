"""Forward-looking (past-only) isolation scores for daily acoustic objects.

The distance-first analysis scores each day by its mean distance to its ten
closest eligible days, where eligible days may lie before *or after* it and the
band scaling is fitted on every observed hour. This module recomputes the same
score while restricting what each day is allowed to see:

* ``reference``: which days may be used as neighbours (e.g. only days before a
  cutoff, or only days before the scored day);
* the band scaling, which callers control through
  ``build_complete_daily_windows(..., scaler_fit_mask=...)``.

The distance (RMS Euclidean), k and the calendar-separation rule are unchanged,
so any difference from the current scores is caused only by removing hindsight.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.metrics import pairwise_distances


@dataclass(frozen=True)
class Split:
    name: str
    cutoff: pd.Timestamp  # first test day; scaling and reference use days before it
    test_end: pd.Timestamp  # exclusive


def day_numbers(dates: pd.Series) -> np.ndarray:
    """Whole UTC days since the epoch, for calendar-separation arithmetic."""
    floored = pd.to_datetime(dates, utc=True).dt.floor("D")
    return (floored - pd.Timestamp("1970-01-01", tz="UTC")).dt.days.to_numpy()


def isolation_scores(
    vectors: np.ndarray,
    days: np.ndarray,
    sources: np.ndarray,
    reference_mask: np.ndarray | None = None,
    *,
    k: int = 10,
    separation_days: int = 14,
    causal: bool = False,
) -> pd.DataFrame:
    """Mean RMS distance from each source day to its ``k`` closest eligible days.

    A candidate is eligible when it is in ``reference_mask`` (default: every
    day), is at least ``separation_days`` calendar days from the source, and,
    if ``causal`` is true, lies strictly before the source day. Sources with
    fewer than ``k`` eligible candidates receive NaN rather than a score built
    from fewer neighbours.
    """
    sources = np.asarray(sources, dtype=int)
    reference = np.ones(len(vectors), dtype=bool) if reference_mask is None else np.asarray(reference_mask, dtype=bool)
    candidates = np.flatnonzero(reference)
    distance = pairwise_distances(vectors[sources], vectors[candidates]) / np.sqrt(vectors.shape[1])
    gap = days[sources][:, None] - days[candidates][None, :]
    eligible = np.abs(gap) >= separation_days
    if causal:
        eligible &= gap > 0
    distance = np.where(eligible, distance, np.inf)
    eligible_count = eligible.sum(axis=1)
    nearest = np.sort(distance, axis=1)[:, :k]
    with np.errstate(invalid="ignore"):
        mean_knn = nearest.mean(axis=1)
    mean_knn[eligible_count < k] = np.nan
    return pd.DataFrame(
        {
            "window_id": sources,
            "isolation": mean_knn,
            "nearest_distance": np.where(eligible_count > 0, nearest[:, 0], np.nan),
            "eligible_reference_days": eligible_count,
        }
    )


def top_fraction_flags(scores: pd.Series, fraction: float = 0.05) -> pd.Series:
    """True for the highest-scoring ``fraction`` of days (at least one day)."""
    count = max(1, int(round(fraction * scores.notna().sum())))
    ranks = scores.rank(ascending=False, method="first")
    return ranks.le(count) & scores.notna()


def classify_agreement(current_top: pd.Series, forward_top: pd.Series) -> pd.Series:
    """Label each day by whether it is unusual with hindsight, without it, or both."""
    labels = np.select(
        [current_top & forward_top, forward_top & ~current_top, current_top & ~forward_top],
        ["rare (unusual both ways)", "novel (unusual only forward)", "hindsight-only (unusual only with full data)"],
        default="typical",
    )
    return pd.Series(labels, index=current_top.index)
