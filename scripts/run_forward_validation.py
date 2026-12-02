"""Forward-looking validation of the distance-first unusual-day results.

Question: would we still call a day unusual if we could only use data recorded
before it? For several chronological splits, the band scaling is fitted on
hours before the cutoff and each test day is scored only against earlier days.
The forward scores are then compared with the current full-data scores, and
the wind/wave/ship context model is refitted without hindsight.

Score variants for every test day (same distance, k, and 14-day separation):

* ``current``     full-data scaling, neighbours from all days (existing result)
* ``past_ref``    full-data scaling, neighbours only from days before the cutoff
* ``forward``     scaling fitted before the cutoff, neighbours before the cutoff
* ``forward_online`` scaling fitted before the cutoff, neighbours from any day
  at least 14 days before the scored day (so earlier test days count)

``current`` -> ``past_ref`` isolates the effect of future neighbours;
``past_ref`` -> ``forward`` isolates the effect of future data in the scaling.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.daily_similarity import build_complete_daily_windows
from src.data_loading import load_acoustic_spectrum
from src.forward_validation import Split, classify_agreement, day_numbers, isolation_scores, top_fraction_flags

ROOT = Path(__file__).resolve().parents[1]
UTC = "UTC"
SPLITS = [
    Split("S0", pd.Timestamp("2019-07-01", tz=UTC), pd.Timestamp("2020-01-01", tz=UTC)),
    Split("S1", pd.Timestamp("2020-01-01", tz=UTC), pd.Timestamp("2020-07-01", tz=UTC)),
    Split("S2", pd.Timestamp("2020-07-01", tz=UTC), pd.Timestamp("2021-01-01", tz=UTC)),
    Split("S3", pd.Timestamp("2021-01-01", tz=UTC), pd.Timestamp("2021-07-01", tz=UTC)),
    Split("S4", pd.Timestamp("2021-07-01", tz=UTC), pd.Timestamp("2022-01-01", tz=UTC)),
]
SPLIT_BY_NAME = {split.name: split for split in SPLITS}
REPRESENTATIONS = ("shape", "level")
CONTEXT_COLUMNS = ["WSPD", "WVHT_44098", "ship_minutes"]
MIN_CONTEXT_HOURS = 20
TOP_FRACTION = 0.05
# Days discussed in the report and in the motif validation (Parker's top shape outliers).
WATCHED_DAYS = ["2020-10-02", "2021-07-09", "2021-07-11", "2021-07-12", "2019-02-04"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--input", type=Path, default=ROOT / "Data Mining Project" / "all.csv")
    parser.add_argument("--results-dir", type=Path, default=ROOT / "results" / "forward_validation")
    parser.add_argument("--neighbors", type=int, default=10)
    parser.add_argument("--separation-days", type=int, default=14)
    return parser.parse_args()


def daily_context(root: Path) -> pd.DataFrame:
    """Daily means of wind speed, wave height and ship minutes, with hour counts."""
    weather = pd.read_csv(root / "Data Mining Project" / "weather_hourly.csv", usecols=["hour_utc", "WSPD", "WVHT_44098"])
    ships = pd.read_csv(root / "Data Mining Project" / "ships_hourly.csv", usecols=["hour_utc", "ship_minutes"])
    hourly = weather.merge(ships, on="hour_utc", how="outer")
    hourly["date"] = pd.to_datetime(hourly["hour_utc"], utc=True).dt.floor("D")
    grouped = hourly.groupby("date")[CONTEXT_COLUMNS]
    context = grouped.mean().join(grouped.count().add_suffix("_hours")).reset_index()
    covered = np.logical_and.reduce([context[f"{c}_hours"] >= MIN_CONTEXT_HOURS for c in CONTEXT_COLUMNS])
    context["context_ok"] = covered & context[CONTEXT_COLUMNS].notna().all(axis=1)
    return context


def score_splits(dataset, windows, args) -> tuple[pd.DataFrame, dict]:
    """Return one row per (representation, split, test day) with all score variants."""
    meta = windows.metadata.copy()
    meta["date"] = pd.to_datetime(meta["date"], utc=True)
    days = day_numbers(meta["date"])
    hour_times = pd.to_datetime(dataset.observations["time"], utc=True)
    kwargs = dict(k=args.neighbors, separation_days=args.separation_days)
    current = {rep: isolation_scores(getattr(windows, f"{rep}_vectors"), days, np.arange(len(meta)), **kwargs) for rep in REPRESENTATIONS}
    frozen_vectors: dict[str, np.ndarray] = {}
    rows = []
    for split in SPLITS:
        before = (meta["date"] < split.cutoff).to_numpy()
        test = ((meta["date"] >= split.cutoff) & (meta["date"] < split.test_end)).to_numpy()
        sources = np.flatnonzero(test)
        past_windows = build_complete_daily_windows(
            dataset.observations, dataset.spectrum, scaler_fit_mask=(hour_times < split.cutoff).to_numpy()
        )
        for rep in REPRESENTATIONS:
            full_vec = getattr(windows, f"{rep}_vectors")
            past_vec = getattr(past_windows, f"{rep}_vectors")
            frozen_vectors[(split.name, rep)] = past_vec
            variants = {
                "current": current[rep].set_index("window_id").loc[sources].reset_index(),
                "past_ref": isolation_scores(full_vec, days, sources, before, **kwargs),
                "forward": isolation_scores(past_vec, days, sources, before, **kwargs),
                "forward_online": isolation_scores(past_vec, days, sources, None, causal=True, **kwargs),
            }
            frame = meta.loc[sources, ["window_id", "date", "deployment"]].reset_index(drop=True)
            frame.insert(0, "split", split.name)
            frame.insert(1, "representation", rep)
            frame["reference_days"] = int(before.sum())
            for name, scores in variants.items():
                frame[name] = scores["isolation"].to_numpy()
            frame["forward_eligible_reference_days"] = variants["forward"]["eligible_reference_days"].to_numpy()
            current_top = top_fraction_flags(frame["current"], TOP_FRACTION)
            forward_top = top_fraction_flags(frame["forward"], TOP_FRACTION)
            frame["current_rank_in_split"] = frame["current"].rank(ascending=False, method="first")
            frame["forward_rank_in_split"] = frame["forward"].rank(ascending=False, method="first")
            frame["category"] = classify_agreement(current_top, forward_top)
            # Most category changes are swaps at the top-5% line (rank 9 vs 10). A move is
            # "clear" only if the day falls outside the top 10% under the other score.
            n_top = int(current_top.sum())
            other_rank = np.where(forward_top & ~current_top, frame["current_rank_in_split"], frame["forward_rank_in_split"])
            frame["clear_move"] = (frame["category"].isin(["novel (unusual only forward)", "hindsight-only (unusual only with full data)"])) & (other_rank > 2 * n_top)
            rows.append(frame)
    return pd.concat(rows, ignore_index=True), frozen_vectors


def top_overlap(frame: pd.DataFrame, a: str, b: str, n: int) -> int:
    return len(set(frame.nlargest(n, a)["window_id"]) & set(frame.nlargest(n, b)["window_id"]))


def summarize(scores: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (rep, split), frame in scores.groupby(["representation", "split"], sort=False):
        n_top = max(1, int(round(TOP_FRACTION * len(frame))))
        rho = lambda a, b: spearmanr(frame[a], frame[b]).statistic
        counts = frame["category"].value_counts()
        rows.append(
            {
                "representation": rep,
                "split": split,
                "cutoff": SPLIT_BY_NAME[split].cutoff.date(),
                "test_end_exclusive": SPLIT_BY_NAME[split].test_end.date(),
                "reference_days": int(frame["reference_days"].iloc[0]),
                "test_days": len(frame),
                "spearman_current_vs_past_ref": rho("current", "past_ref"),
                "spearman_past_ref_vs_forward": rho("past_ref", "forward"),
                "spearman_current_vs_forward": rho("current", "forward"),
                "spearman_current_vs_forward_online": rho("current", "forward_online"),
                "top10_overlap_current_vs_forward": top_overlap(frame, "current", "forward", 10),
                "top5pct_size": n_top,
                "top5pct_overlap_current_vs_forward": top_overlap(frame, "current", "forward", n_top),
                "median_current": frame["current"].median(),
                "median_forward": frame["forward"].median(),
                "n_rare": int(counts.get("rare (unusual both ways)", 0)),
                "n_novel": int(counts.get("novel (unusual only forward)", 0)),
                "n_hindsight_only": int(counts.get("hindsight-only (unusual only with full data)", 0)),
                "n_clear_moves": int(frame["clear_move"].sum()),
            }
        )
    return pd.DataFrame(rows)


def context_models(
    scores: pd.DataFrame,
    meta: pd.DataFrame,
    full_current: pd.Series,
    frozen_vectors: dict,
    context: pd.DataFrame,
    args,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Fit wind/wave/ship models on earlier days, test on the split, with and without hindsight.

    * ``hindsight`` targets: current full-data isolation for train and test days
      (the existing analysis's setup, repeated at each split).
    * ``forward`` targets: train days scored within the training period only
      (scaling and neighbours from before the cutoff); test days use ``forward``.
    """
    meta = meta.copy()
    meta["date"] = pd.to_datetime(meta["date"], utc=True)
    days = day_numbers(meta["date"])
    shape_current = scores.query("representation == 'shape'")
    kwargs = dict(k=args.neighbors, separation_days=args.separation_days)
    ctx = meta.merge(context, on="date", how="left")
    ctx["context_ok"] = ctx["context_ok"].fillna(False).astype(bool)
    models = {
        "training_mean": lambda: DummyRegressor(strategy="mean"),
        "linear_ridge": lambda: make_pipeline(StandardScaler(), Ridge(alpha=1.0)),
        "nonlinear_hist_gradient_boosting": lambda: HistGradientBoostingRegressor(
            max_iter=150, max_leaf_nodes=7, l2_regularization=10, min_samples_leaf=30, random_state=2026
        ),
    }
    results, coefficients = [], []
    for split in SPLITS:
        before = (meta["date"] < split.cutoff).to_numpy()
        train_ids = np.flatnonzero(before & ctx["context_ok"].to_numpy())
        test_frame = shape_current.query("split == @split.name").set_index("window_id")
        test_ids = np.array([i for i in test_frame.index if ctx.loc[i, "context_ok"]], dtype=int)
        past_vec = frozen_vectors[(split.name, "shape")]
        within_past = isolation_scores(past_vec, days, train_ids, before, **kwargs).set_index("window_id")["isolation"]
        targets = {
            "hindsight": (full_current.loc[train_ids].to_numpy(), test_frame.loc[test_ids, "current"].to_numpy()),
            "forward": (within_past.loc[train_ids].to_numpy(), test_frame.loc[test_ids, "forward"].to_numpy()),
        }
        x_train, x_test = ctx.loc[train_ids, CONTEXT_COLUMNS].to_numpy(), ctx.loc[test_ids, CONTEXT_COLUMNS].to_numpy()
        for target_name, (y_train, y_test) in targets.items():
            for model_name, make in models.items():
                model = make().fit(x_train, y_train)
                prediction = model.predict(x_test)
                results.append(
                    {
                        "split": split.name,
                        "cutoff": split.cutoff.date(),
                        "targets": target_name,
                        "model": model_name,
                        "n_train": len(train_ids),
                        "n_test": len(test_ids),
                        "mae": mean_absolute_error(y_test, prediction),
                        "r2": r2_score(y_test, prediction),
                        "spearman_pred_vs_actual": spearmanr(prediction, y_test).statistic if model_name != "training_mean" else np.nan,
                    }
                )
                if model_name == "linear_ridge":
                    ridge = model[-1]
                    coefficients.append({"split": split.name, "targets": target_name, **dict(zip(CONTEXT_COLUMNS, ridge.coef_))})
    return pd.DataFrame(results), pd.DataFrame(coefficients)


def plot_scatter(scores: pd.DataFrame, output: Path) -> None:
    shape = scores.query("representation == 'shape'")
    fig, axes = plt.subplots(1, len(SPLITS), figsize=(4 * len(SPLITS), 4.2), sharey=False)
    for axis, split in zip(axes, SPLITS):
        frame = shape.query("split == @split.name")
        colors = frame["category"].map(CATEGORY_COLORS)
        axis.scatter(frame["current"], frame["forward"], c=colors, s=12, alpha=0.8)
        lo, hi = np.nanmin(frame[["current", "forward"]].to_numpy()), np.nanmax(frame[["current", "forward"]].to_numpy())
        axis.plot([lo, hi], [lo, hi], color="#888888", lw=0.8, ls="--")
        rho = spearmanr(frame["current"], frame["forward"]).statistic
        axis.set(title=f"{split.name}: test from {split.cutoff.date()}\nSpearman {rho:.2f}, n={len(frame)}", xlabel="Current isolation (full data)")
        for offset, (_, row) in enumerate(frame.nlargest(2, "forward").iterrows()):
            axis.annotate(
                row["date"].strftime("%Y-%m-%d"), (row["current"], row["forward"]), fontsize=7,
                xytext=(-60, -12 - 11 * offset), textcoords="offset points", arrowprops=dict(arrowstyle="-", lw=0.5),
            )
    axes[0].set_ylabel("Forward isolation (past data only)")
    handles = [plt.Line2D([], [], marker="o", ls="", color=c, label=l) for l, c in CATEGORY_COLORS.items()]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False)
    fig.suptitle("Shape-only isolation: full-data score vs past-only score for each split")
    fig.tight_layout(rect=(0, 0.07, 1, 0.95))
    fig.savefig(output, dpi=170)
    plt.close(fig)


def plot_timeline(scores: pd.DataFrame, meta: pd.DataFrame, output: Path) -> None:
    shape = scores.query("representation == 'shape'").sort_values("date")
    fig, axis = plt.subplots(figsize=(13, 4.5))
    axis.scatter(shape["date"], shape["current"], s=6, color="#bbbbbb", label="current (full data)")
    for label, color in CATEGORY_COLORS.items():
        part = shape.query("category == @label")
        if label == "typical":
            axis.scatter(part["date"], part["forward"], s=6, color=color, label="forward (past only)")
        else:
            axis.scatter(part["date"], part["forward"], s=28, color=color, edgecolor="black", linewidth=0.4, label=label, zorder=3)
    dates = pd.to_datetime(meta["date"], utc=True)
    for deployment, group in meta.assign(date=dates).groupby("deployment"):
        axis.axvline(group["date"].min(), color="#dddddd", lw=0.6, zorder=0)
    for split in SPLITS:
        axis.axvline(split.cutoff, color="black", lw=1, ls=":")
        axis.text(split.cutoff, axis.get_ylim()[1], f" {split.name}", va="top", fontsize=8)
    axis.set(title="Shape-only isolation over time: current vs forward (dotted = split cutoffs, grey = deployment starts)", ylabel="Mean distance to 10 nearest eligible days")
    axis.legend(fontsize=7, loc="upper left", ncol=2)
    fig.tight_layout()
    fig.savefig(output, dpi=170)
    plt.close(fig)


def plot_leak_sources(summary: pd.DataFrame, output: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for axis, rep in zip(axes, REPRESENTATIONS):
        frame = summary.query("representation == @rep")
        x = np.arange(len(frame))
        width = 0.27
        axis.bar(x - width, frame["spearman_current_vs_past_ref"], width, label="remove future neighbours")
        axis.bar(x, frame["spearman_past_ref_vs_forward"], width, label="then remove future scaling")
        axis.bar(x + width, frame["spearman_current_vs_forward"], width, label="both (current vs forward)")
        for offset, column in zip((-width, 0, width), ("spearman_current_vs_past_ref", "spearman_past_ref_vs_forward", "spearman_current_vs_forward")):
            for xi, value in zip(x, frame[column]):
                axis.text(xi + offset, value + 0.003, f"{value:.2f}", ha="center", fontsize=6)
        axis.set(xticks=x, xticklabels=frame["split"], title=f"{rep} representation", ylim=(0.8, 1.01))
    axes[0].set_ylabel("Spearman rank agreement")
    axes[0].legend(fontsize=7, loc="lower left")
    fig.suptitle("Which kind of hindsight changes the rankings?")
    fig.tight_layout()
    fig.savefig(output, dpi=170)
    plt.close(fig)


CATEGORY_COLORS = {
    "typical": "#4c78a8",
    "rare (unusual both ways)": "#e45756",
    "novel (unusual only forward)": "#f2a900",
    "hindsight-only (unusual only with full data)": "#9d6fb0",
}


def main() -> None:
    args = parse_args()
    out = args.results_dir
    (out / "figures").mkdir(parents=True, exist_ok=True)
    dataset = load_acoustic_spectrum(args.input)
    windows = build_complete_daily_windows(dataset.observations, dataset.spectrum)
    meta = windows.metadata.copy()
    meta["date"] = pd.to_datetime(meta["date"], utc=True)
    days = day_numbers(meta["date"])
    full_current = isolation_scores(
        windows.shape_vectors, days, np.arange(len(meta)), k=args.neighbors, separation_days=args.separation_days
    ).set_index("window_id")["isolation"]

    scores, frozen_vectors = score_splits(dataset, windows, args)
    summary = summarize(scores)
    context = daily_context(ROOT)
    model_results, coefficients = context_models(scores, meta, full_current, frozen_vectors, context, args)
    watched = scores[scores["date"].dt.strftime("%Y-%m-%d").isin(WATCHED_DAYS)].sort_values(["representation", "date"])

    scores.to_csv(out / "forward_scores.csv", index=False)
    summary.to_csv(out / "split_summary.csv", index=False)
    model_results.to_csv(out / "context_model_comparison.csv", index=False)
    coefficients.to_csv(out / "context_ridge_coefficients.csv", index=False)
    watched.to_csv(out / "watched_days.csv", index=False)
    pd.DataFrame(
        [{"split": s.name, "train_and_reference_before": s.cutoff.date(), "test_from": s.cutoff.date(), "test_before": s.test_end.date()} for s in SPLITS]
    ).to_csv(out / "splits.csv", index=False)
    plot_scatter(scores, out / "figures" / "current_vs_forward_scatter.png")
    plot_timeline(scores, meta, out / "figures" / "forward_isolation_timeline.png")
    plot_leak_sources(summary, out / "figures" / "hindsight_sources.png")

    pd.set_option("display.width", 200)
    print(summary.to_string(index=False))
    print(model_results.to_string(index=False))
    print(watched[["representation", "split", "date", "current", "forward", "current_rank_in_split", "forward_rank_in_split", "category"]].to_string(index=False))
    print(f"Wrote forward validation to {out}")


if __name__ == "__main__":
    main()
