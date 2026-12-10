"""Reproducible discovery pipeline for multi-representation ocean clocks, COVID shifts, and anomaly forensics.

Extends the distance-first daily analysis by adding a third acoustic-only
representation (within-day Diurnal-Evolution) alongside Level-sensitive and
Shape-only distances, quantifying the 24-hour anthropogenic vs. biological
shift change, analyzing the Spring 2020 pandemic shipping paradox, and
characterizing October 2 forensics alongside four distinct anomaly archetypes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.signal import butter, sosfiltfilt, welch
from scipy.stats import spearmanr
from sklearn.decomposition import PCA
from sklearn.metrics import pairwise_distances
from sklearn.preprocessing import StandardScaler

from src.daily_similarity import (
    build_complete_daily_windows,
    build_diurnal_vectors,
    daily_distance_matrix,
    motif_pairs,
    mutual_knn_components,
    nonoverlap_neighbors,
    outlier_table,
)
from src.data_loading import load_acoustic_spectrum

ROOT = Path(__file__).resolve().parents[1]
AUDIO_DEPS = ROOT / "results" / "october_investigation" / "audio_deps"
if AUDIO_DEPS.exists() and str(AUDIO_DEPS) not in sys.path:
    sys.path.insert(0, str(AUDIO_DEPS))

import soundfile as sf  # noqa: E402

OUT_DIR = ROOT / "results" / "wow_discoveries"
TABLE_DIR = OUT_DIR / "tables"
FIG_DIR = OUT_DIR / "figures"
REPORT_FIG_DIR = ROOT / "reports" / "final_figures"

plt.rcParams.update(
    {
        "font.size": 10.5,
        "axes.titlesize": 12,
        "axes.labelsize": 10.5,
        "figure.dpi": 150,
    }
)


def compute_five_way_representations(
    windows,
    separation_days: int = 14,
    neighbors_k: int = 10,
) -> tuple[dict[str, np.ndarray], dict[str, pd.DataFrame], pd.DataFrame, pd.DataFrame]:
    """Compare Level, Shape, Shape Cosine, Shape PCA90, and Diurnal-Evolution."""
    diurnal_vectors = build_diurnal_vectors(windows.raw_matrices)
    pca = PCA(n_components=0.90, svd_solver="full")
    shape_pca90 = pca.fit_transform(windows.shape_vectors)

    distances = {
        "Level + Euclidean": daily_distance_matrix(windows.level_vectors),
        "Shape + Euclidean": daily_distance_matrix(windows.shape_vectors),
        "Shape + Cosine": pairwise_distances(windows.shape_vectors, metric="cosine"),
        "Shape + PCA90": daily_distance_matrix(shape_pca90),
        "Diurnal-Evolution": daily_distance_matrix(diurnal_vectors),
    }

    neighbors: dict[str, pd.DataFrame] = {}
    rank1: dict[str, pd.Series] = {}
    outliers: dict[str, pd.DataFrame] = {}
    graph_rows = []

    for name, dist in distances.items():
        nn = nonoverlap_neighbors(dist, windows.metadata, k=neighbors_k, separation_days=separation_days)
        neighbors[name] = nn
        rank1[name] = nn.loc[nn["neighbor_rank"].eq(1)].set_index("source_window_id")["neighbor_window_id"]
        out = outlier_table(nn, windows.metadata, k=neighbors_k)
        outliers[name] = out
        comp, _ = mutual_knn_components(nn, len(windows.metadata), k=neighbors_k)
        sizes = comp["mutual_knn_component"].value_counts()
        graph_rows.append(
            {
                "representation": name,
                "components": int(len(sizes)),
                "largest_component": int(sizes.max()),
                "singletons": int((sizes == 1).sum()),
                "pca_components": int(shape_pca90.shape[1]) if name == "Shape + PCA90" else np.nan,
            }
        )

    names = list(distances.keys())
    agree_mat = pd.DataFrame(index=names, columns=names, dtype=float)
    iso_spearman = pd.DataFrame(index=names, columns=names, dtype=float)
    for a in names:
        iso_a = outliers[a].sort_values("window_id")["mean_knn_distance"].to_numpy()
        for b in names:
            agree_mat.loc[a, b] = float((rank1[a] == rank1[b]).mean())
            iso_b = outliers[b].sort_values("window_id")["mean_knn_distance"].to_numpy()
            iso_spearman.loc[a, b] = float(spearmanr(iso_a, iso_b).statistic)

    return distances, neighbors, agree_mat, pd.DataFrame(graph_rows)


def compute_diurnal_forward_validation(windows, neighbors_k: int = 10, separation_days: int = 14) -> pd.DataFrame:
    """Check past-only stability of Diurnal-Evolution isolation across 5 cutoffs."""
    diurnal_full = build_diurnal_vectors(windows.raw_matrices)
    dist_full = daily_distance_matrix(diurnal_full)
    nn_full = nonoverlap_neighbors(dist_full, windows.metadata, k=neighbors_k, separation_days=separation_days)
    out_full = outlier_table(nn_full, windows.metadata, k=neighbors_k).set_index("window_id")["mean_knn_distance"].sort_index()

    dates = pd.to_datetime(windows.metadata["date"], utc=True)
    cutoffs = ["2019-07-01", "2020-01-01", "2020-07-01", "2021-01-01", "2021-07-01"]
    rows = []
    for idx, cutoff_str in enumerate(cutoffs):
        cutoff = pd.Timestamp(cutoff_str, tz="UTC")
        end = pd.Timestamp(cutoffs[idx + 1], tz="UTC") if idx + 1 < len(cutoffs) else pd.Timestamp("2022-01-01", tz="UTC")
        ref_mask = (dates < cutoff).to_numpy()
        test_mask = ((dates >= cutoff) & (dates < end)).to_numpy()
        raw_dem = windows.raw_matrices - windows.raw_matrices.mean(axis=1, keepdims=True)
        n_bands = raw_dem.shape[2]
        scaler = StandardScaler().fit(raw_dem[ref_mask].reshape(-1, n_bands))
        ref_vec = scaler.transform(raw_dem[ref_mask].reshape(-1, n_bands)).reshape(ref_mask.sum(), -1)
        test_vec = scaler.transform(raw_dem[test_mask].reshape(-1, n_bands)).reshape(test_mask.sum(), -1)
        cross = pairwise_distances(test_vec, ref_vec, metric="euclidean") / np.sqrt(test_vec.shape[1])
        ref_days = (dates.iloc[ref_mask] - dates.min()).dt.days.to_numpy()
        test_days = (dates.iloc[test_mask] - dates.min()).dt.days.to_numpy()
        fwd_scores = []
        for t_i in range(len(test_days)):
            sep_days = np.abs(ref_days - test_days[t_i])
            eligible = np.sort(cross[t_i, sep_days >= separation_days])[:neighbors_k]
            fwd_scores.append(float(np.mean(eligible)))
        cur_scores = out_full.loc[np.flatnonzero(test_mask)].to_numpy()
        rho = float(spearmanr(cur_scores, fwd_scores).statistic)
        cur_top10 = set(np.argsort(-cur_scores)[:10])
        fwd_top10 = set(np.argsort(-np.asarray(fwd_scores))[:10])
        rows.append(
            {
                "split": f"S{idx}",
                "cutoff": cutoff_str,
                "reference_days": int(ref_mask.sum()),
                "test_days": int(test_mask.sum()),
                "spearman_current_vs_forward": rho,
                "top10_overlap": int(len(cur_top10 & fwd_top10)),
            }
        )
    return pd.DataFrame(rows)


def build_hourly_merged_frame(dataset) -> pd.DataFrame:
    obs = dataset.observations.copy()
    obs["time"] = pd.to_datetime(obs["time"], utc=True)
    obs["hour"] = obs["time"].dt.hour
    obs["date"] = obs["time"].dt.floor("D")
    obs["month"] = obs["time"].dt.month
    obs["year"] = obs["time"].dt.year
    obs["is_weekend"] = obs["time"].dt.dayofweek >= 5
    hdf = pd.concat([obs, dataset.spectrum], axis=1)

    ships = pd.read_csv(ROOT / "Data Mining Project" / "ships_hourly.csv")
    ships["time"] = pd.to_datetime(ships["hour_utc"], utc=True)
    weather = pd.read_csv(ROOT / "Data Mining Project" / "weather_hourly.csv")
    weather["time"] = pd.to_datetime(weather["hour_utc"], utc=True)
    animals_h = pd.read_csv(ROOT / "data" / "processed" / "animals_hourly.csv")
    animals_h["time"] = pd.to_datetime(animals_h["time"], utc=True)
    anim_piv = animals_h.pivot(index="time", columns="animal", values="presence").reset_index()

    hdf = hdf.merge(ships[["time", "ship_minutes"]], on="time", how="left")
    hdf = hdf.merge(weather[["time", "WSPD", "WVHT_44098"]], on="time", how="left")
    hdf = hdf.merge(anim_piv, on="time", how="left")
    return hdf


def analyze_diurnal_clocks_and_masking(hdf: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Quantify the 24h Ocean Shift-Change clock and dolphin masking separation."""
    hourly_curve = (
        hdf.groupby("hour")
        .agg(
            sound_200Hz=("sound_200Hz", "mean"),
            sound_4000Hz=("sound_4000Hz", "mean"),
            sound_20000Hz=("sound_20000Hz", "mean"),
            ship_minutes=("ship_minutes", "mean"),
            WSPD=("WSPD", "mean"),
            dolphins_pct=("dolphins", lambda s: s.mean() * 100.0),
            cod_pct=("atlantic_cod", lambda s: s.mean() * 100.0),
        )
        .reset_index()
    )

    # Weekday vs Weekend 200Hz and shipping curves (within-day centered for sound)
    hdf_c = hdf.copy()
    hdf_c["d200_within"] = hdf_c["sound_200Hz"] - hdf_c.groupby("date")["sound_200Hz"].transform("mean")
    hdf_c["ship_within"] = hdf_c["ship_minutes"] - hdf_c.groupby("date")["ship_minutes"].transform("mean")
    wk_curves = (
        hdf_c.groupby(["is_weekend", "hour"])
        .agg(d200_within=("d200_within", "mean"), ship_within=("ship_within", "mean"), ship_mean=("ship_minutes", "mean"))
        .reset_index()
    )

    # Monthly diurnal swing
    month_rows = []
    for month in range(1, 13):
        sub = hdf_c[hdf_c["month"] == month]
        by_hr = sub.groupby("hour")["d200_within"].mean()
        sh_hr = sub.groupby("hour")["ship_within"].mean()
        month_rows.append(
            {
                "month": month,
                "swing_200Hz_db": float(by_hr.max() - by_hr.min()),
                "peak_hour_utc_200Hz": int(by_hr.idxmax()),
                "swing_ship_minutes": float(sh_hr.max() - sh_hr.min()),
            }
        )
    monthly_swing = pd.DataFrame(month_rows)

    # Noise-stratified Day vs Night dolphin & cod detections
    sub_dn = hdf[hdf["hour"].isin([0, 1, 2, 3, 4, 5, 6, 7, 13, 14, 15, 16, 17, 18, 19, 20])].copy()
    sub_dn["period"] = np.where(sub_dn["hour"] <= 7, "Night (00-07 UTC)", "Day (13-20 UTC)")
    sub_dn["noise_quartile"] = pd.qcut(sub_dn["sound_4000Hz"], q=4, labels=["Q1 (Quietest)", "Q2", "Q3", "Q4 (Loudest)"])
    masking_rows = []
    for sp in ["dolphins", "atlantic_cod"]:
        sp_df = sub_dn[sub_dn[sp].notna()]
        grouped = sp_df.groupby(["noise_quartile", "period"], observed=True)[sp].agg(["count", "mean"]).reset_index()
        grouped["species"] = sp
        grouped["detect_pct"] = grouped["mean"] * 100.0
        masking_rows.append(grouped[["species", "noise_quartile", "period", "count", "detect_pct"]])
    masking_table = pd.concat(masking_rows, ignore_index=True)

    return hourly_curve, wk_curves, monthly_swing, masking_table


def analyze_covid_paradox(hdf: pd.DataFrame) -> pd.DataFrame:
    spring = hdf[hdf["month"].isin([3, 4, 5])].copy()
    overall = (
        spring.groupby("year")
        .agg(
            hours=("time", "count"),
            WSPD=("WSPD", "mean"),
            ship_minutes=("ship_minutes", "mean"),
            sound_63Hz=("sound_63Hz", "mean"),
            sound_200Hz=("sound_200Hz", "mean"),
            sound_4000Hz=("sound_4000Hz", "mean"),
        )
        .reset_index()
    )
    overall["segment"] = "All Spring hours"

    by_wk = (
        spring.groupby(["year", "is_weekend"])
        .agg(
            hours=("time", "count"),
            WSPD=("WSPD", "mean"),
            ship_minutes=("ship_minutes", "mean"),
            sound_63Hz=("sound_63Hz", "mean"),
            sound_200Hz=("sound_200Hz", "mean"),
            sound_4000Hz=("sound_4000Hz", "mean"),
        )
        .reset_index()
    )
    by_wk["segment"] = np.where(by_wk["is_weekend"], "Spring Weekend", "Spring Weekday")
    return pd.concat([overall, by_wk.drop(columns=["is_weekend"])], ignore_index=True)


def analyze_oct2_audio_and_400hz(hdf: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Forensic full-spectrum audio audit of Oct 2 clips + archive-wide 400Hz spikes."""
    clips = sorted((ROOT / "results/october_investigation/source/data/audio_samples/clips").glob("*.flac"))
    clip_rows = []
    for p in clips:
        x, fs = sf.read(p)
        x = np.asarray(x, dtype=float)
        dc = float(np.mean(x))
        x_ac = x - dc
        f, pxx = welch(x_ac, fs=fs, nperseg=fs * 2)
        sos = butter(4, [350, 450], btype="bandpass", fs=fs, output="sos")
        xf = sosfiltfilt(sos, x_ac)
        hop = int(0.05 * fs)
        env50 = np.sqrt(np.mean(xf[: len(xf) // hop * hop].reshape(-1, hop) ** 2, axis=1))
        med_env = float(np.median(env50))
        peak_idx = int(np.argmax(env50))
        peak_t = peak_idx * 0.05
        s0, s1 = max(0, int((peak_t - 0.5) * fs)), min(len(x_ac), int((peak_t + 1.0) * fs))
        f_ev, p_ev = welch(x_ac[s0:s1], fs=fs, nperseg=min(fs, s1 - s0))
        valid_ev = (f_ev >= 350) & (f_ev <= 450)
        peak_350_450_hz = float(f_ev[valid_ev][np.argmax(p_ev[valid_ev])])

        def band_db(lo: float, hi: float) -> float:
            m = (f >= lo) & (f < hi)
            return float(10.0 * np.log10(np.trapezoid(pxx[m], f[m]) + 1e-20))

        clip_rows.append(
            {
                "clip": p.name,
                "dc_offset": dc,
                "ac_rms": float(np.sqrt(np.mean(x_ac**2))),
                "dominant_fullband_hz": float(f[np.argmax(pxx)]),
                "power_10_50hz_db": band_db(10, 50),
                "power_350_450hz_db": band_db(350, 450),
                "burst_350_450hz_peak_over_median": float(env50.max() / med_env),
                "burst_peak_hz": peak_350_450_hz,
                "burst_time_sec": peak_t,
            }
        )

    qual = pd.read_csv(ROOT / "results/october_investigation/source/data/audio_samples/deployment_quality.csv")
    hdf_q = hdf.merge(qual[["deployment", "quality_flag"]], on="deployment", how="left")
    hdf_q["c400_db"] = hdf_q["sound_400Hz"] - 0.5 * (hdf_q["sound_315Hz"] + hdf_q["sound_500Hz"])
    spikes = hdf_q[hdf_q["c400_db"] > 4.0][
        ["time", "deployment", "quality_flag", "hour", "c400_db", "sound_315Hz", "sound_400Hz", "sound_500Hz", "ship_minutes", "WSPD", "dolphins", "atlantic_cod"]
    ].sort_values("c400_db", ascending=False)

    return pd.DataFrame(clip_rows), spikes


def find_twins_and_opposites(windows, ctx: pd.DataFrame, dist_level: np.ndarray, dist_shape: np.ndarray) -> tuple[pd.DataFrame, pd.DataFrame]:
    dates = pd.to_datetime(windows.metadata["date"], utc=True)
    n = len(dates)
    iu = np.triu_indices(n, k=1)
    day_diff = np.abs((dates.to_numpy()[:, None] - dates.to_numpy()[None, :]).astype("timedelta64[D]").astype(int))
    good_mask = (ctx["quality_flag"] == "Good").to_numpy()
    elig = good_mask[iu[0]] & good_mask[iu[1]] & (day_diff[iu] >= 14)

    # Same shape (<0.48) with largest broadband dB gap
    s_vals = dist_shape[iu]
    l_vals = dist_level[iu]
    bb = ctx["broadband_mean_level"].to_numpy()
    twins_idx = np.where(elig & (s_vals < 0.48))[0]
    twins_idx = twins_idx[np.argsort(l_vals[twins_idx])[::-1][:10]]
    twin_rows = []
    for k in twins_idx:
        a, b = int(iu[0][k]), int(iu[1][k])
        ra, rb = ctx.iloc[a], ctx.iloc[b]
        twin_rows.append(
            {
                "date_a": str(ra["date"])[:10],
                "dep_a": ra["deployment"],
                "bb_a": ra["broadband_mean_level"],
                "wspd_a": ra["WSPD"],
                "date_b": str(rb["date"])[:10],
                "dep_b": rb["deployment"],
                "bb_b": rb["broadband_mean_level"],
                "wspd_b": rb["WSPD"],
                "shape_distance": float(dist_shape[a, b]),
                "level_distance": float(dist_level[a, b]),
                "broadband_diff_db": float(abs(ra["broadband_mean_level"] - rb["broadband_mean_level"])),
            }
        )

    # Equal volume (<0.8 dB diff) with maximum shape distance
    opp_idx = np.where(elig & (np.abs(bb[iu[0]] - bb[iu[1]]) < 0.8))[0]
    opp_idx = opp_idx[np.argsort(s_vals[opp_idx])[::-1][:10]]
    opp_rows = []
    for k in opp_idx:
        a, b = int(iu[0][k]), int(iu[1][k])
        ra, rb = ctx.iloc[a], ctx.iloc[b]
        opp_rows.append(
            {
                "date_a": str(ra["date"])[:10],
                "dep_a": ra["deployment"],
                "bb_a": ra["broadband_mean_level"],
                "slope_a": ra["spectral_slope_per_log10_hz"],
                "wspd_a": ra["WSPD"],
                "date_b": str(rb["date"])[:10],
                "dep_b": rb["deployment"],
                "bb_b": rb["broadband_mean_level"],
                "slope_b": rb["spectral_slope_per_log10_hz"],
                "wspd_b": rb["WSPD"],
                "shape_distance": float(dist_shape[a, b]),
                "level_distance": float(dist_level[a, b]),
            }
        )
    return pd.DataFrame(twin_rows), pd.DataFrame(opp_rows)


def plot_three_representations_and_opposites(
    agree_mat: pd.DataFrame,
    windows,
    ctx: pd.DataFrame,
    freqs: tuple[float, ...],
    dist_shape: np.ndarray,
    dist_level: np.ndarray,
    out_agree: Path,
    out_opposites: Path,
) -> None:
    # Figure A: 5x5 Rank-1 Agreement Matrix
    fig, ax = plt.subplots(figsize=(7.6, 5.8))
    vals = agree_mat.to_numpy(float) * 100.0
    im = ax.imshow(vals, cmap="YlGnBu", vmin=0, vmax=100)
    labels = list(agree_mat.index)
    ax.set_xticks(range(len(labels)), labels, rotation=24, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, f"{vals[i, j]:.1f}%", ha="center", va="center", color="white" if vals[i, j] > 50 else "black", fontsize=9.5, fontweight="bold" if i != j else "normal")
    ax.set_title("How often do representations pick the same nearest day?")
    fig.colorbar(im, ax=ax, label="Rank-1 nearest-neighbor agreement (%)")
    fig.tight_layout()
    fig.savefig(out_agree, dpi=220)
    plt.close(fig)

    # Figure B: Equal-Volume Opposites (2019-05-11 vs 2021-10-30, ~83.3 dB) & Same-Shape Twins (2019-02-26 vs 2020-02-08)
    dates = pd.to_datetime(windows.metadata["date"], utc=True)
    freq_arr = np.asarray(freqs)
    ticks = np.array([0, 6, 12, 18, 24, 32])

    def idx_of(d: str) -> int:
        return int(np.flatnonzero(dates.eq(pd.Timestamp(d, tz="UTC")))[0])

    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.6), sharex=True, sharey=True, constrained_layout=True)
    pairs = [
        (idx_of("2019-05-11"), idx_of("2021-10-30"), "Equal-Volume Opposites (~83.3 dB): shape distance 2.317"),
        (idx_of("2019-02-26"), idx_of("2020-02-08"), "Spectral-Shape Twins (3.9 dB apart): shape distance 0.416"),
    ]
    for r, (ia, ib, row_title) in enumerate(pairs):
        for c, idx in enumerate([ia, ib]):
            ax = axes[r, c]
            row_ctx = ctx.iloc[idx]
            mat = windows.raw_matrices[idx]
            im = ax.imshow(mat.T, origin="lower", aspect="auto", cmap="magma", vmin=65, vmax=105, extent=(-0.5, 23.5, -0.5, len(freq_arr) - 0.5))
            ax.set_yticks(ticks, [f"{freq_arr[t]:g}" for t in ticks])
            ax.set_xticks([0, 6, 12, 18, 23])
            role = "Low-freq tilted" if (r == 0 and c == 0) else "Mid/high-freq tilted" if (r == 0 and c == 1) else "Louder winter storm" if (r == 1 and c == 0) else "Quieter twin (1 yr later)"
            ax.set_title(
                f"{role}: {str(row_ctx['date'])[:10]} ({row_ctx['deployment']})\n"
                f"Mean {row_ctx['broadband_mean_level']:.1f} dB | slope {row_ctx['spectral_slope_per_log10_hz']:+.2f} | wind {row_ctx['WSPD']:.1f} m/s",
                fontsize=9.5,
            )
            if r == 1:
                ax.set_xlabel("Hour of day (UTC)")
            if c == 0:
                ax.set_ylabel("Frequency (Hz)")
        axes[r, 0].text(0.02, 0.90, row_title, transform=axes[r, 0].transAxes, color="white", fontsize=8.8, fontweight="bold", bbox=dict(facecolor="black", alpha=0.55, pad=2))
    fig.colorbar(im, ax=axes, label="Sound level (dB re 1 µPa)", shrink=0.88)
    fig.suptitle("Same Loudness ≠ Same Soundscape; Same Shape ≠ Same Loudness", fontsize=13.5, fontweight="bold")
    fig.savefig(out_opposites, dpi=220)
    plt.close(fig)


def plot_ocean_shift_change(hdf: pd.DataFrame, wk_curves: pd.DataFrame, hourly_curve: pd.DataFrame, masking_table: pd.DataFrame, out_path: Path) -> None:
    """Two-panel figure: Daytime Vessel Shift (with Weekday/Weekend) + Nocturnal Wildlife & Masking."""
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.6), constrained_layout=True)

    # Panel 1: Summer (Jun-Aug) 200Hz vs Wind (flat) across 24h
    summer = hdf[hdf["month"].isin([6, 7, 8])].copy()
    s_200 = summer.groupby("hour")["sound_200Hz"].mean()
    s_wspd = summer.groupby("hour")["WSPD"].mean()
    ax = axes[0]
    ax.plot(s_200.index, s_200.values, color="#d95f02", lw=2.5, marker="o", ms=4, label="200 Hz sound (dB)")
    ax.set_xlabel("Hour of day (UTC)")
    ax.set_ylabel("Summer 200 Hz level (dB re 1 µPa)", color="#d95f02")
    ax.set_xticks([0, 4, 8, 12, 16, 20, 23])
    ax.axvspan(12, 20, color="#fee8c8", alpha=0.5, label="Daytime EDT")
    ax2 = ax.twinx()
    ax2.plot(s_wspd.index, s_wspd.values, color="#4d4d4d", lw=2, ls="--", label="Wind speed (m/s)")
    ax2.set_ylabel("Summer wind speed (m/s)", color="#4d4d4d")
    ax2.set_ylim(2.0, 6.5)
    swing = s_200.max() - s_200.min()
    ax.set_title(f"A. Wind has no 24h clock;\nsummer 200 Hz swings {swing:.1f} dB!", fontsize=11, fontweight="bold")
    l1a, lb1a = ax.get_legend_handles_labels()
    l2a, lb2a = ax2.get_legend_handles_labels()
    ax.legend(l1a + l2a, lb1a + lb2a, fontsize=7.8, loc="upper left", framealpha=0.9)
    ax.grid(alpha=0.25)

    # Panel 2: Weekday vs Weekend Shipping Shift + Wildlife Night Shift
    ax = axes[1]
    wk_f = wk_curves[~wk_curves["is_weekend"]]
    wk_t = wk_curves[wk_curves["is_weekend"]]
    ax.plot(wk_f["hour"], wk_f["ship_mean"], color="#1b9e77", lw=2.3, label="Weekday ships (pk 13 UTC)")
    ax.plot(wk_t["hour"], wk_t["ship_mean"], color="#7570b3", lw=2.3, label="Weekend ships (pk 18 UTC)")
    ax.set_xlabel("Hour of day (UTC)")
    ax.set_ylabel("Mean vessel-detection minutes / hr", color="#1b9e77")
    ax.set_xticks([0, 4, 8, 12, 16, 20, 23])
    ax_dol = ax.twinx()
    ax_dol.plot(hourly_curve["hour"], hourly_curve["dolphins_pct"], color="#e7298a", lw=2.3, ls="-.", label="Dolphins (pk 04 UTC)")
    ax_dol.set_ylabel("Dolphin detection rate (%)", color="#e7298a")
    ax_dol.set_ylim(12.0, 28.0)
    ax.set_ylim(22.5, 36.5)
    ax.set_title("B. Weekend shipping shifts 5h later;\ndolphins take the night shift (04 UTC)", fontsize=11, fontweight="bold")
    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax_dol.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, fontsize=7.8, loc="upper right", framealpha=0.9)
    ax.grid(alpha=0.25)

    # Panel 3: Dolphin Night vs Day holding 4kHz noise constant!
    ax = axes[2]
    dol = masking_table[masking_table["species"] == "dolphins"]
    q_labels = ["Q1 (Quietest)", "Q2", "Q3", "Q4 (Loudest)"]
    night_vals = [float(dol.loc[(dol["noise_quartile"] == q) & (dol["period"].str.startswith("Night")), "detect_pct"].iloc[0]) for q in q_labels]
    day_vals = [float(dol.loc[(dol["noise_quartile"] == q) & (dol["period"].str.startswith("Day")), "detect_pct"].iloc[0]) for q in q_labels]
    x = np.arange(len(q_labels))
    w = 0.36
    ax.bar(x - w / 2, night_vals, w, color="#2b5c8f", label="Night (00–07 UTC)")
    ax.bar(x + w / 2, day_vals, w, color="#e69f00", label="Day (13–20 UTC)")
    ax.set_xticks(x, ["Q1\n(Quiet)", "Q2", "Q3", "Q4\n(Loud)"])
    ax.set_xlabel("4 kHz background noise quartile")
    ax.set_ylabel("Dolphin detection rate (%)")
    ax.set_title("C. True nocturnal biology + masking:\nholding noise fixed, night beats day", fontsize=11, fontweight="bold")
    ax.legend(fontsize=8.5)
    ax.grid(axis="y", alpha=0.25)

    fig.suptitle("The Ocean's Shift Change: Human Day Traffic vs. Nocturnal Marine Life", fontsize=13.5, fontweight="bold")
    fig.savefig(out_path, dpi=220)
    plt.close(fig)


def plot_four_anomaly_archetypes(
    windows,
    ctx: pd.DataFrame,
    freqs: tuple[float, ...],
    spikes_400: pd.DataFrame,
    hdf: pd.DataFrame,
    out_path: Path,
) -> None:
    """2x2 showcase of the 4 distinct ocean anomaly archetypes + 400Hz burst context."""
    dates = pd.to_datetime(windows.metadata["date"], utc=True)
    freq_arr = np.asarray(freqs)
    ticks = np.array([0, 6, 12, 18, 24, 32])

    cases = [
        ("2020-10-02", "Archetype 1: Unverified Ultra-Low + 387 Hz Burst\n2020-10-02 (SB01_12, Unverified | Shape Rank #1)"),
        ("2019-02-04", "Archetype 2: Calm-Wind 1–4 kHz Roar (109 dB)\n2019-02-04 (SB01_02, Verified Good | Shape Rank #5)"),
        ("2021-07-09", "Archetype 3: 20 kHz High-Freq + Quiet-Night Shift\n2021-07-09 (SB01_16, Verified Good | Shape Rank #2)"),
        ("2021-04-18", "Archetype 4: +35 dB Calm-Day Vessel-Transit Blast\n2021-04-18 (SB01_15, Verified Good | Diurnal Rank #5)"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(12.0, 7.6), sharex=True, sharey=True, constrained_layout=True)
    for ax, (dstr, title) in zip(axes.ravel(), cases):
        idx = int(np.flatnonzero(dates.eq(pd.Timestamp(dstr, tz="UTC")))[0])
        row_ctx = ctx.iloc[idx]
        mat = windows.raw_matrices[idx]
        im = ax.imshow(mat.T, origin="lower", aspect="auto", cmap="inferno", vmin=65, vmax=108, extent=(-0.5, 23.5, -0.5, len(freq_arr) - 0.5))
        ax.set_yticks(ticks, [f"{freq_arr[t]:g}" for t in ticks])
        ax.set_xticks([0, 6, 12, 18, 23])
        ax.set_title(f"{title}\nWind {row_ctx['WSPD']:.1f} m/s | Ship {row_ctx['ship_minutes_mean']:.0f} min/h | BB {row_ctx['broadband_mean_level']:.1f} dB", fontsize=9.5)
    axes[1, 0].set_xlabel("Hour of day (UTC)")
    axes[1, 1].set_xlabel("Hour of day (UTC)")
    axes[0, 0].set_ylabel("Frequency band (Hz)")
    axes[1, 0].set_ylabel("Frequency band (Hz)")
    fig.colorbar(im, ax=axes, label="Sound level (dB re 1 µPa)", shrink=0.9)
    fig.suptitle("Four Distinct Anomaly Archetypes Uncovered Across Representations", fontsize=13.5, fontweight="bold")
    fig.savefig(out_path, dpi=220)
    plt.close(fig)


def plot_covid_paradox(covid_df: pd.DataFrame, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), constrained_layout=True)
    wk = covid_df[covid_df["segment"].isin(["Spring Weekday", "Spring Weekend"])]
    years = [2019, 2020, 2021]
    x = np.arange(len(years))
    w = 0.34
    wd_ship = [float(wk.loc[(wk["year"] == y) & (wk["segment"] == "Spring Weekday"), "ship_minutes"].iloc[0]) for y in years]
    we_ship = [float(wk.loc[(wk["year"] == y) & (wk["segment"] == "Spring Weekend"), "ship_minutes"].iloc[0]) for y in years]
    axes[0].bar(x - w / 2, wd_ship, w, color="#4e79a7", label="Weekday")
    axes[0].bar(x + w / 2, we_ship, w, color="#e15759", label="Weekend")
    axes[0].set_xticks(x, ["Spring 2019\n(Pre-COVID)", "Spring 2020\n(Lockdown)", "Spring 2021\n(Rebound)"])
    axes[0].set_ylabel("Mean vessel-detection minutes / hr")
    axes[0].set_title("A. Weekend vessel activity plunged\n-27% vs. 2019 (-40% vs. 2021)", fontweight="bold")
    axes[0].legend()
    axes[0].grid(axis="y", alpha=0.25)

    all_sp = covid_df[covid_df["segment"] == "All Spring hours"].set_index("year")
    axes[1].plot(years, [all_sp.loc[y, "sound_63Hz"] for y in years], marker="o", lw=2.3, color="#2b5c8f", label="63 Hz shipping band (dB)")
    axes[1].plot(years, [all_sp.loc[y, "sound_4000Hz"] for y in years], marker="s", lw=2.3, color="#59a14f", label="4,000 Hz wind-sensitive band (dB)")
    ax_w = axes[1].twinx()
    ax_w.plot(years, [all_sp.loc[y, "WSPD"] for y in years], marker="^", ls="--", lw=2.0, color="#7f7f7f", label="Mean wind speed (m/s)")
    axes[1].set_xticks(years, ["2019", "2020", "2021"])
    axes[1].set_ylabel("Mean sound level (dB re 1 µPa)")
    ax_w.set_ylabel("Wind speed (m/s)", color="#555555")
    axes[1].set_title("B. Windier Spring 2020 masked total dB,\nwhile 63 Hz dropped -1.9 dB", fontweight="bold")
    l1, lb1 = axes[1].get_legend_handles_labels()
    l2, lb2 = ax_w.get_legend_handles_labels()
    axes[1].legend(l1 + l2, lb1 + lb2, fontsize=8, loc="lower left", framealpha=0.92)
    axes[1].grid(alpha=0.25)

    fig.suptitle("The Pandemic Quiet-Ocean Paradox (Stellwagen Bank, March–May)", fontsize=13, fontweight="bold")
    fig.savefig(out_path, dpi=220)
    plt.close(fig)


def main() -> None:
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_FIG_DIR.mkdir(parents=True, exist_ok=True)

    dataset = load_acoustic_spectrum(ROOT / "Data Mining Project" / "all.csv")
    windows = build_complete_daily_windows(dataset.observations, dataset.spectrum)

    ctx = pd.read_csv(ROOT / "results" / "extended_study" / "daily_context.csv")
    ctx["date"] = pd.to_datetime(ctx["date"], utc=True)
    qual = pd.read_csv(ROOT / "results" / "october_investigation" / "source" / "data" / "audio_samples" / "deployment_quality.csv")
    ctx = ctx.merge(qual[["deployment", "quality_flag"]], on="deployment", how="left")

    distances, neighbors, agree_mat, graph_summary = compute_five_way_representations(windows)
    diurnal_fwd = compute_diurnal_forward_validation(windows)
    diurnal_outliers = outlier_table(neighbors["Diurnal-Evolution"], windows.metadata, k=10).merge(
        ctx[["window_id", "quality_flag", "WSPD", "ship_minutes_mean", "broadband_mean_level", "animal_humpback_whale", "animal_sei_whale"]],
        on="window_id",
        how="left",
    )
    diurnal_motifs = motif_pairs(neighbors["Diurnal-Evolution"], count=10)

    hdf = build_hourly_merged_frame(dataset)
    hourly_curve, wk_curves, monthly_swing, masking_table = analyze_diurnal_clocks_and_masking(hdf)
    covid_df = analyze_covid_paradox(hdf)
    oct2_clips, spikes_400 = analyze_oct2_audio_and_400hz(hdf)
    twins_df, opposites_df = find_twins_and_opposites(windows, ctx, distances["Level + Euclidean"], distances["Shape + Euclidean"])

    # Calm 20 kHz > 95 dB check
    calm_hi20k = hdf[(hdf["sound_20000Hz"] > 95) & (hdf["WSPD"] < 5)]
    calm_hi20k_summary = pd.DataFrame(
        [
            {
                "hours_20khz_gt_95_total": int((hdf["sound_20000Hz"] > 95).sum()),
                "calm_hours_20khz_gt_95": int(len(calm_hi20k)),
                "calm_hours_with_ship_gt_0": int((calm_hi20k["ship_minutes"] > 0).sum()),
                "calm_median_ship_minutes": float(calm_hi20k["ship_minutes"].median()),
            }
        ]
    )

    agree_mat.to_csv(TABLE_DIR / "five_way_neighbor_agreement.csv")
    graph_summary.to_csv(TABLE_DIR / "five_way_graph_summary.csv", index=False)
    diurnal_fwd.to_csv(TABLE_DIR / "diurnal_forward_validation.csv", index=False)
    diurnal_outliers.to_csv(TABLE_DIR / "diurnal_outliers.csv", index=False)
    diurnal_motifs.to_csv(TABLE_DIR / "diurnal_motifs.csv", index=False)
    hourly_curve.to_csv(TABLE_DIR / "diurnal_clock_hourly.csv", index=False)
    wk_curves.to_csv(TABLE_DIR / "diurnal_weekday_weekend.csv", index=False)
    monthly_swing.to_csv(TABLE_DIR / "diurnal_monthly_swing.csv", index=False)
    masking_table.to_csv(TABLE_DIR / "dolphin_cod_masking.csv", index=False)
    covid_df.to_csv(TABLE_DIR / "covid_spring_paradox.csv", index=False)
    oct2_clips.to_csv(TABLE_DIR / "oct2_flac_forensics.csv", index=False)
    spikes_400.to_csv(TABLE_DIR / "band_400hz_spikes.csv", index=False)
    twins_df.to_csv(TABLE_DIR / "same_shape_loudness_twins.csv", index=False)
    opposites_df.to_csv(TABLE_DIR / "equal_volume_opposites.csv", index=False)
    calm_hi20k_summary.to_csv(TABLE_DIR / "calm_20khz_vessel_summary.csv", index=False)

    # Generate figures into results/wow_discoveries/figures/ and reports/final_figures/
    plot_three_representations_and_opposites(
        agree_mat,
        windows,
        ctx,
        dataset.frequencies,
        distances["Shape + Euclidean"],
        distances["Level + Euclidean"],
        FIG_DIR / "five_way_neighbor_agreement.png",
        FIG_DIR / "equal_volume_opposites_and_twins.png",
    )
    plot_ocean_shift_change(hdf, wk_curves, hourly_curve, masking_table, FIG_DIR / "ocean_shift_change_clock.png")
    plot_four_anomaly_archetypes(windows, ctx, dataset.frequencies, spikes_400, hdf, FIG_DIR / "four_anomaly_archetypes.png")
    plot_covid_paradox(covid_df, FIG_DIR / "covid_spring_paradox.png")

    for png in FIG_DIR.glob("*.png"):
        (REPORT_FIG_DIR / png.name).write_bytes(png.read_bytes())

    print("=== WOW DISCOVERIES SUMMARY ===")
    print("5-way rank-1 neighbor agreement (%):")
    print((agree_mat * 100).round(1).to_string())
    print("\nDiurnal-Evolution forward validation:")
    print(diurnal_fwd.round(3).to_string(index=False))
    print("\nCalm 20kHz > 95 dB check:")
    print(calm_hi20k_summary.to_string(index=False))
    print("\nOct 2 FLAC forensics:")
    print(oct2_clips.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
