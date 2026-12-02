"""Validate whether recurring daily acoustic motifs beat a season-only baseline.

Run from the repository root:  .venv/bin/python -m scripts.motif_validation
All outputs go to results/motif_validation/. Context (ships, wind, waves, animals)
is joined only after the acoustic distances are computed and is descriptive only.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.daily_similarity import build_complete_daily_windows, daily_distance_matrix, nonoverlap_neighbors, outlier_table
from src.data_loading import load_acoustic_spectrum

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "motif_validation"
MASTER_SEED = 20261201
SEEDS = [11, 22, 33, 44, 55]
SEASON_DAYS = 30
MIN_SEP = 14
N_PERM = 300

# (label, metric, date A, date B); ids come from the existing motif tables.
PAIRS = [
    ("P1", "shape", "2021-11-27", "2019-11-29"),
    ("P2", "shape", "2021-01-04", "2021-12-03"),
    ("P3", "shape", "2020-12-18", "2021-01-05"),
    ("P4", "shape", "2021-04-23", "2019-05-14"),
    ("P5", "level", "2021-12-13", "2021-01-04"),
    ("P6", "level", "2020-03-30", "2020-11-24"),
]
UNUSUAL_FIXED = ["2020-10-02", "2021-07-09", "2021-07-11", "2021-07-12"]
WHALES = ["fin_whale", "humpback_whale", "minke_whale", "north_atlantic_right_whale", "sei_whale"]


# ---------------------------------------------------------------- data
def load():
    ds = load_acoustic_spectrum(ROOT / "Data Mining Project" / "all.csv")
    w = build_complete_daily_windows(ds.observations, ds.spectrum)
    meta = w.metadata.copy()
    meta["date"] = pd.to_datetime(meta["date"], utc=True)
    D = {"shape": daily_distance_matrix(w.shape_vectors), "level": daily_distance_matrix(w.level_vectors)}
    return ds, w, meta, D


def wid(meta, date):
    hit = meta.index[meta["date"].dt.strftime("%Y-%m-%d") == date]
    assert len(hit) == 1, date
    return int(hit[0])


def circ_doy(doy):
    d = np.abs(doy[:, None] - doy[None, :])
    return np.minimum(d, 366 - d)


# ---------------------------------------------------------------- plots
def freq_ticks(ax, freqs):
    t = np.linspace(0, len(freqs) - 1, 6, dtype=int)
    ax.set_yticks(t, [f"{freqs[i]:g}" for i in t])


ZLIM = 3.0  # ONE z-score color scale for every standardized figure (values beyond are clipped)


def panel(ax, mat, freqs, title, vmin, vmax, cmap):
    im = ax.imshow(mat.T, aspect="auto", origin="lower", cmap=cmap, vmin=vmin, vmax=vmax)
    freq_ticks(ax, freqs)
    ax.set(title=title, xlabel="Hour (UTC)", ylabel="Frequency (Hz)")
    return im


def pair_figures(w, meta, freqs, pairs_df):
    all_ids = [int(i) for i in list(pairs_df.id_a) + list(pairs_df.id_b)]
    glo = float(min(w.raw_matrices[i].min() for i in all_ids))  # one dB scale across all pair figures
    ghi = float(max(w.raw_matrices[i].max() for i in all_ids))
    for _, p in pairs_df.iterrows():
        ia, ib = int(p.id_a), int(p.id_b)
        tag = f"{p.pair}_{p.date_a}_vs_{p.date_b}"
        title = lambda i: f"{meta.date[i].date()} ({meta.deployment[i]})"
        # raw dB, one shared scale
        ra, rb = w.raw_matrices[ia], w.raw_matrices[ib]
        lo, hi = glo, ghi
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
        for ax, i, m in zip(axes, (ia, ib), (ra, rb)):
            im = panel(ax, m, freqs, title(i), lo, hi, "viridis")
        fig.colorbar(im, ax=axes, label=f"Sound level (dB re 1 uPa), shared scale {lo:.1f} to {hi:.1f}")
        fig.suptitle(f"{p.pair}, raw dB")
        fig.savefig(OUT / f"{tag}_rawdB.png", dpi=150, bbox_inches="tight"); plt.close(fig)
        # standardized vectors used by the distance, one symmetric shared scale
        vec = w.shape_vectors if p.metric == "shape" else w.level_vectors
        za, zb = vec[ia].reshape(24, -1), vec[ib].reshape(24, -1)
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
        for ax, i, m in zip(axes, (ia, ib), (za, zb)):
            im = panel(ax, m, freqs, title(i), -ZLIM, ZLIM, "RdBu_r")
        fig.colorbar(im, ax=axes, extend="both", label="z")
        what = "hourly broadband mean removed, then z-scored per band" if p.metric == "shape" else "z-scored per band over all hours"
        fig.suptitle(f"{p.pair} ({p.metric}), distance {p.dist_metric:.4f}")
        fig.savefig(OUT / f"{tag}_{p.metric}_z.png", dpi=150, bbox_inches="tight"); plt.close(fig)


def contact_sheet(w, meta, freqs, pairs_df):
    n = len(pairs_df)
    fig, axes = plt.subplots(n, 2, figsize=(11, 2.6 * n), sharex=True)
    for r, (_, p) in enumerate(pairs_df.iterrows()):
        vec = w.shape_vectors if p.metric == "shape" else w.level_vectors
        for c, i in enumerate((int(p.id_a), int(p.id_b))):
            im = panel(axes[r, c], vec[i].reshape(24, -1), freqs,
                       f"{p.pair} {p.metric}: {meta.date[i].date()} ({meta.deployment[i]})", -ZLIM, ZLIM, "RdBu_r")
    fig.subplots_adjust(hspace=0.55)
    fig.colorbar(im, ax=axes, extend="both", label="z")
    fig.savefig(OUT / "overview_contact_sheet.png", dpi=110, bbox_inches="tight"); plt.close(fig)


# ---------------------------------------------------------------- context
def load_context():
    ships = pd.read_csv(ROOT / "Data Mining Project" / "ships_hourly.csv", usecols=["hour_utc", "ship_minutes"])
    ships["hour_utc"] = pd.to_datetime(ships.hour_utc, utc=True)
    wx = pd.read_csv(ROOT / "data" / "processed" / "weather_hourly_SB01_01-18.csv",
                     usecols=["hour_utc", "WSPD", "WVHT_44098", "ATMP", "DEWP"])
    wx["hour_utc"] = pd.to_datetime(wx.hour_utc, utc=True)
    hourly = ships.set_index("hour_utc").join(wx.set_index("hour_utc"), how="outer")
    ah = pd.read_csv(ROOT / "data" / "processed" / "animals_hourly.csv")
    ah["time"] = pd.to_datetime(ah.time, utc=True)
    ad = pd.read_csv(ROOT / "data" / "processed" / "animals_daily.csv")
    ad["date"] = pd.to_datetime(ad.date, utc=True)
    return hourly, ah, ad


def day_context(date, deployment, hourly, ah, ad):
    d = pd.Timestamp(date, tz="UTC")
    hrs = pd.date_range(d, periods=24, freq="h")
    sub = hourly.reindex(hrs)
    row = {"date": date, "deployment": deployment, "acoustic_hours": 24}
    for col, name in (("ship_minutes", "ship_minutes"), ("WSPD", "wind_WSPD"), ("WVHT_44098", "waves_WVHT_44098")):
        row[f"{name}_hours_available"] = int(sub[col].notna().sum())
        row[f"{name}_mean"] = float(sub[col].mean()) if sub[col].notna().any() else np.nan
    animals = []
    day_h = ah[ah.time.isin(hrs)]
    for sp, label in (("dolphins", "dolphins"), ("atlantic_cod", "atlantic_cod")):
        g = day_h[day_h.animal == sp]
        animals.append({"date": date, "deployment": deployment, "species": label, "resolution": "hourly",
                        "units_available": int(len(g)), "units_possible": 24, "units_present": int(g.presence.sum()),
                        "note": "" if len(g) else "no product rows for this day"})
    day_d = ad[ad.date == d]
    for sp in WHALES:
        g = day_d[day_d.animal == sp]
        animals.append({"date": date, "deployment": deployment, "species": sp, "resolution": "daily",
                        "units_available": int(len(g)), "units_possible": 1, "units_present": int(g.presence.sum()) if len(g) else 0,
                        "note": "" if len(g) else "no daily product row (outside species coverage)"})
    return row, animals


def pair_context(meta, pairs_df, ctx):
    rows, arows = [], []
    for _, p in pairs_df.iterrows():
        for side, i in (("A", int(p.id_a)), ("B", int(p.id_b))):
            r, a = day_context(str(meta.date[i].date()), meta.deployment[i], *ctx)
            rows.append({"pair": p.pair, "side": side, **r})
            arows += [{"pair": p.pair, "side": side, **x} for x in a]
    return pd.DataFrame(rows), pd.DataFrame(arows)


# ---------------------------------------------------------------- baseline
def pools(meta):
    n = len(meta)
    day = (meta.date.dt.tz_localize(None).astype("datetime64[s]").astype("int64") // 86400).to_numpy()
    doy = meta.date.dt.day_of_year.to_numpy()
    dep = meta.deployment.to_numpy()
    iu = np.triu_indices(n, 1)
    elig = np.abs(day[:, None] - day[None, :]) >= MIN_SEP
    seas = circ_doy(doy) <= SEASON_DAYS
    same = dep[:, None] == dep[None, :]
    return iu, day, doy, dep, elig, seas, same


def pool_masks(elig, seas, same):
    return {"any_season_eligible": elig, "season_only": elig & seas,
            "season_diff_deployment": elig & seas & ~same, "season_same_deployment": elig & seas & same}


def greedy_top(D, mask, k=10):
    iu = np.triu_indices(len(D), 1)
    keep = mask[iu]
    a, b, d = iu[0][keep], iu[1][keep], D[iu][keep]
    order = np.argsort(d, kind="stable")
    used, out = set(), []
    for o in order:
        if a[o] in used or b[o] in used:
            continue
        used.update((a[o], b[o])); out.append((int(a[o]), int(b[o]), float(d[o])))
        if len(out) == k:
            break
    return out


def baseline(meta, D, pairs_df, rng_seed_list):
    iu, day, doy, dep, elig, seas, same = pools(meta)
    masks = pool_masks(elig, seas, same)
    rows, sel_rows, null_rows = [], [], []
    for _, p in pairs_df.iterrows():
        Dm = D[p.metric]; ia, ib = int(p.id_a), int(p.id_b); dist = Dm[ia, ib]
        # pair-specific season null: day 1 near A's time of year and day 2 near B's, or swapped
        near = lambda i: circ_doy(np.array([doy[i]] + list(doy)))[0, 1:] <= SEASON_DAYS
        na, nb = near(ia), near(ib)
        specific = elig & ((na[:, None] & nb[None, :]) | (nb[:, None] & na[None, :]))
        specific[ia, ib] = specific[ib, ia] = False
        allm = dict(masks); allm["pair_season_specific"] = specific
        for name, m0 in allm.items():
            m = m0.copy(); m[ia, ib] = m[ib, ia] = False  # null excludes the motif pair itself
            vals = Dm[iu][m[iu]]
            pct = float((vals <= dist).mean()) * 100 if len(vals) else np.nan
            seed_pcts = []
            for s in rng_seed_list:
                r = np.random.default_rng(MASTER_SEED + s)
                sm = r.choice(vals, size=min(5000, len(vals)), replace=False) if len(vals) else vals
                seed_pcts.append(float((sm <= dist).mean()) * 100)
            in_pool = bool(m0[ia, ib])
            rows.append({"pair": p.pair, "metric": p.metric, "distance": dist, "null": name, "n_null_pairs": int(len(vals)),
                         "null_median": float(np.median(vals)), "null_p01": float(np.quantile(vals, .01)),
                         "n_null_pairs_closer_or_equal": int((vals <= dist).sum()), "percentile_exact": pct, "percentile_seed_min": min(seed_pcts), "percentile_seed_max": max(seed_pcts),
                         "seeds": ",".join(str(MASTER_SEED + s) for s in rng_seed_list), "pair_itself_in_pool": in_pool,
                         "pair_is_season_matched": bool(seas[ia, ib])})
    return pd.DataFrame(rows), masks


def selection_effect(meta, D, masks):
    """(a) closest and top-10 distances per pool; (b) nn vs median ratios; permutation null for season."""
    iu, day, doy, dep, elig, seas, same = pools(meta)
    out = []
    for metric, Dm in D.items():
        for name, m in masks.items():
            top = greedy_top(Dm, m, 10)
            vals = Dm[iu][m[iu]]
            out.append({"metric": metric, "pool": name, "n_pairs": int(len(vals)), "closest": top[0][2],
                        "top10_mean": float(np.mean([t[2] for t in top])), "top10_max": top[-1][2],
                        "pool_median": float(np.median(vals)),
                        "top10_pairs": "; ".join(f"{meta.date[a].date()}~{meta.date[b].date()}:{d:.4f}" for a, b, d in top)})
    return pd.DataFrame(out)


def perm_null(meta, D, rng_seed):
    """Shuffle date labels (breaks any real season-acoustics link, keeps distances and deployments)."""
    iu, day, doy, dep, elig0, seas0, same = pools(meta)
    rng = np.random.default_rng(rng_seed)
    rows = []
    obs = {}
    def stats(Dm, el, se, sa):
        ms = pool_masks(el, se, sa)
        res = {}
        for name in ("season_only", "season_diff_deployment", "season_same_deployment"):
            v = np.sort(Dm[iu][ms[name][iu]])
            res[name] = (len(v), v[0], v[9], float(np.median(v)))
        # per-day nn / median ratio over season-matched candidates (needs >=5)
        m = ms["season_only"]
        masked = np.where(m, Dm, np.nan); cnt = m.sum(1)
        nn = np.nanmin(np.where(cnt[:, None] >= 5, masked, np.nan), axis=1)
        md = np.nanmedian(np.where(cnt[:, None] >= 5, masked, np.nan), axis=1)
        res["ratio_median"] = float(np.nanmedian(nn / md))
        return res
    for metric, Dm in D.items():
        obs[metric] = stats(Dm, elig0, seas0, same)
        for k in range(N_PERM):
            perm = rng.permutation(len(day))
            dp, op = day[perm], doy[perm]
            el = np.abs(dp[:, None] - dp[None, :]) >= MIN_SEP
            se = circ_doy(op) <= SEASON_DAYS
            res = stats(Dm, el, se, same)
            for name in ("season_only", "season_diff_deployment", "season_same_deployment"):
                n, mn, t10, md = res[name]
                rows.append({"metric": metric, "perm": k, "pool": name, "n": n, "min": mn, "tenth": t10, "median": md})
            rows.append({"metric": metric, "perm": k, "pool": "ratio", "n": 0, "min": res["ratio_median"], "tenth": np.nan, "median": np.nan})
    permdf = pd.DataFrame(rows)
    summ = []
    for metric in D:
        for name in ("season_only", "season_diff_deployment", "season_same_deployment"):
            n, mn, t10, md = obs[metric][name]
            g = permdf[(permdf.metric == metric) & (permdf.pool == name)]
            for stat, o in (("min", mn), ("tenth", t10), ("median", md)):
                summ.append({"metric": metric, "pool": name, "statistic": stat, "observed": o, "n_pairs_observed": n,
                             "perm_mean": g[stat].mean(), "perm_p2.5": g[stat].quantile(.025), "perm_p97.5": g[stat].quantile(.975),
                             "frac_perm_le_observed": float((g[stat] <= o).mean()), "n_perm": len(g), "seed": rng_seed})
        g = permdf[(permdf.metric == metric) & (permdf.pool == "ratio")]
        o = obs[metric]["ratio_median"]
        summ.append({"metric": metric, "pool": "season_only", "statistic": "median_nn_over_median_ratio", "observed": o,
                     "n_pairs_observed": np.nan, "perm_mean": g["min"].mean(), "perm_p2.5": g["min"].quantile(.025),
                     "perm_p97.5": g["min"].quantile(.975), "frac_perm_le_observed": float((g["min"] <= o).mean()),
                     "n_perm": len(g), "seed": rng_seed})
    return pd.DataFrame(summ)


def nn_ratio(meta, D, pairs_df, seed):
    """(b) how much closer a day's nearest season-matched neighbor is than its median season-matched candidate."""
    iu, day, doy, dep, elig, seas, same = pools(meta)
    rng = np.random.default_rng(seed)
    out_days, boot = [], []
    for metric, Dm in D.items():
        for name, extra in (("season_only", np.ones_like(same)), ("season_diff_deployment", ~same)):
            m = elig & seas & extra
            cnt = m.sum(1)
            masked = np.where(m & (cnt[:, None] >= 5), Dm, np.nan)
            nn = np.nanmin(masked, axis=1); md = np.nanmedian(masked, axis=1)
            ratio = nn / md
            ok = ~np.isnan(ratio)
            bs = [np.median(rng.choice(ratio[ok], ok.sum())) for _ in range(1000)]
            boot.append({"metric": metric, "pool": name, "n_days": int(ok.sum()), "median_ratio": float(np.nanmedian(ratio)),
                         "ci_low": float(np.percentile(bs, 2.5)), "ci_high": float(np.percentile(bs, 97.5)), "bootstrap_seed": seed})
            for _, p in pairs_df.iterrows():
                if p.metric != metric:
                    continue
                for side, i in (("A", int(p.id_a)), ("B", int(p.id_b))):
                    if np.isnan(ratio[i]):
                        out_days.append({"pair": p.pair, "side": side, "date": str(meta.date[i].date()), "metric": metric, "pool": name,
                                         "n_candidates": int(cnt[i]), "nn": np.nan, "median_candidate": np.nan, "ratio": np.nan, "pct_of_days_with_smaller_ratio": np.nan})
                        continue
                    out_days.append({"pair": p.pair, "side": side, "date": str(meta.date[i].date()), "metric": metric, "pool": name,
                                     "n_candidates": int(cnt[i]), "nn": float(nn[i]), "median_candidate": float(md[i]),
                                     "ratio": float(ratio[i]), "pct_of_days_with_smaller_ratio": float((ratio[ok] < ratio[i]).mean() * 100)})
    return pd.DataFrame(out_days), pd.DataFrame(boot)


# ---------------------------------------------------------------- unusual days
def unusual(ds, w, meta, D, ctx):
    nb = nonoverlap_neighbors(D["shape"], meta, k=10, separation_days=MIN_SEP)
    ot = outlier_table(nb, meta, k=10)  # uses date/deployment from meta
    ot["date"] = pd.to_datetime(ot.date, utc=True)
    ref = pd.read_csv(ROOT / "results" / "distance_first" / "tables" / "shape_outlier_context.csv", usecols=["date", "mean_knn_distance", "outlier_rank"])
    ref["date"] = pd.to_datetime(ref.date, utc=True)
    chk = ot.merge(ref, on="date", suffixes=("", "_ref"))
    assert np.allclose(chk.mean_knn_distance, chk.mean_knn_distance_ref) and (chk.outlier_rank == chk.outlier_rank_ref).all()
    other = ot[~ot.deployment.isin(["SB01_12", "SB01_16"])].iloc[0]
    dates = UNUSUAL_FIXED + [str(other.date.date())]
    iso = ot.set_index("date")
    top5 = set(ot.nsmallest(int(round(0.05 * len(ot))), "outlier_rank").date)  # top 5% most isolated
    obs = ds.observations.copy(); obs["time"] = pd.to_datetime(obs.time, utc=True)
    obs = obs.sort_values("time").reset_index(drop=True)
    gap = obs.time.diff()
    brk = (gap != pd.Timedelta(hours=1)) & (obs.deployment == obs.deployment.shift())  # within-deployment gap
    gaps = [(obs.deployment[i], obs.time[i - 1], obs.time[i]) for i in obs.index[brk]]
    span = obs.groupby("deployment").time.agg(["min", "max"])
    obs["date"] = obs.time.dt.floor("D")
    hours = obs.groupby("date").size()
    rows = []
    for ds_ in dates:
        d = pd.Timestamp(ds_, tz="UTC"); i = wid(meta, ds_); dep = meta.deployment[i]
        s, e = span.loc[dep, "min"], span.loc[dep, "max"]
        to_start = (d - s) / pd.Timedelta(days=1); to_end = (e + pd.Timedelta(hours=1) - (d + pd.Timedelta(days=1))) / pd.Timedelta(days=1)
        dg = [min(abs((d - g1) / pd.Timedelta(days=1)), abs((g0 - (d + pd.Timedelta(days=1))) / pd.Timedelta(days=1)))
              for gd, g0, g1 in gaps if gd == dep and (g1 <= d or g0 >= d + pd.Timedelta(days=1))]
        near = [(abs((meta.date[j] - d).days), j) for j in range(len(meta)) if j != i and abs((meta.date[j] - d).days) <= 7]
        iso_here = float(iso.loc[d, "mean_knn_distance"]); rk = int(iso.loc[d, "outlier_rank"])
        nbr = [(int((meta.date[j] - d).days), int(iso.loc[meta.date[j], "outlier_rank"])) for _, j in sorted(near)]
        r, a = day_context(ds_, dep, *ctx)
        within_top5 = [off for off, rk2 in nbr if iso.index[iso.outlier_rank == rk2][0] in top5]
        notes = []
        if d >= pd.Timestamp("2021-07-09", tz="UTC"):
            notes.append("ATMP/DEWP source outage from 2021-07-09 (docs); not used here")
        if int(dep[-2:]) > 12:
            notes.append("no fin/humpback/right/sei whale products after SB01_12")
        if int(dep[-2:]) >= 15 or int(dep[-2:]) in (10, 11):
            notes.append("no cod product for this deployment" if int(dep[-2:]) in (10, 11, 15, 16, 17, 18) else "")
        if int(dep[-2:]) > 15:
            notes.append("no minke product after SB01_15")
        rows.append({"date": ds_, "deployment": dep, "shape_isolation_mean_10nn": iso_here, "isolation_rank": rk, "n_days": len(meta),
                     "complete_acoustic_hours_this_day": 24, "obs_hours_prev_day": int(hours.get(d - pd.Timedelta(days=1), 0)),
                     "obs_hours_next_day": int(hours.get(d + pd.Timedelta(days=1), 0)),
                     "days_to_deployment_start": round(to_start, 2), "days_to_deployment_end": round(to_end, 2),
                     "days_to_nearest_internal_gap": round(min(dg), 2) if dg else np.nan, "n_internal_gaps_in_deployment": len(dg),
                     "n_complete_days_within_7d": len(near), "neighbor_offsets_in_top5pct_isolated_days": ";".join(map(str, sorted(within_top5))),
                     "ship_hours": r["ship_minutes_hours_available"], "wind_hours": r["wind_WSPD_hours_available"], "wave_hours": r["waves_WVHT_44098_hours_available"],
                     "dolphin_hours": [x for x in a if x["species"] == "dolphins"][0]["units_available"],
                     "cod_hours": [x for x in a if x["species"] == "atlantic_cod"][0]["units_available"],
                     "whale_species_with_daily_product": ",".join(x["species"] for x in a if x["resolution"] == "daily" and x["units_available"]),
                     "known_quality_notes": "; ".join(n for n in notes if n)})
    top20 = ot.head(20)[["outlier_rank", "date", "deployment", "mean_knn_distance"]]
    return pd.DataFrame(rows), top20, other


# ---------------------------------------------------------------- U1 figure
def u1_figures(w, meta, D, freqs, ctx, date="2020-10-02"):
    Dm = D["shape"]; i = wid(meta, date)
    day = (meta.date.dt.tz_localize(None).astype("datetime64[s]").astype("int64") // 86400).to_numpy()
    doy = meta.date.dt.day_of_year.to_numpy()
    nb = nonoverlap_neighbors(Dm, meta, k=10, separation_days=MIN_SEP)
    ot = outlier_table(nb, meta, k=10).set_index("window_id")
    assert ot.loc[i, "outlier_rank"] == 1 and abs(ot.loc[i, "mean_knn_distance"] - 1.5434) < 5e-5, ot.loc[i]
    elig = (np.abs(day - day[i]) >= MIN_SEP) & (circ_doy(doy)[i] <= SEASON_DAYS)
    allowed = np.abs(day - day[i]) >= MIN_SEP
    jb = int(np.argmin(np.where(allowed, Dm[i], np.inf)))
    cand = np.flatnonzero(elig); cand = cand[np.argsort(Dm[i, cand], kind="stable")]
    jc = int(cand[(len(cand) - 1) // 2])
    ids = [i, jb, jc]; names = ["A", "B: nearest day", "C: median same-season day"]
    dist = [0.0, Dm[i, jb], Dm[i, jc]]
    mats = [w.shape_vectors[k].reshape(24, -1) for k in ids]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharey=True)
    for ax, k, m, nm, d in zip(axes, ids, mats, names, dist):
        t = f"{nm}\n{meta.date[k].date()} ({meta.deployment[k]})" + ("" if d == 0 else f"\ndistance {d:.3f}")
        im = panel(ax, m, freqs, t, -ZLIM, ZLIM, "RdBu_r")
    fig.colorbar(im, ax=axes, extend="both", label="z")
    fig.suptitle(f"{date} and two comparison days (shape)", y=1.14)
    fig.savefig(OUT / f"U1_{date}_shape_z.png", dpi=150, bbox_inches="tight"); plt.close(fig)

    hourly = ctx[0]; hrs = pd.date_range(pd.Timestamp(date, tz="UTC"), periods=24, freq="h")
    sub = hourly.reindex(hrs)
    cols = [("ship_minutes", "Ship minutes"), ("WSPD", "WSPD (m/s)"), ("WVHT_44098", "WVHT_44098 (m)")]
    fig, axes = plt.subplots(3, 1, figsize=(8, 7), sharex=True)
    for ax, (c, lab) in zip(axes, cols):
        ax.plot(range(24), sub[c].to_numpy(), "o-", ms=4, color="C0")
        ax.axhline(hourly[c].median(), ls="--", color="gray", label=f"all-hours median {hourly[c].median():.1f}")
        ax.set_ylabel(lab); ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=8)
    axes[-1].set(xlabel="Hour (UTC)", xticks=range(0, 24, 2))
    nw = int(sub["WSPD"].notna().sum())
    fig.suptitle(f"{date}: ship, wind and waves")
    fig.savefig(OUT / f"U1_{date}_context.png", dpi=150, bbox_inches="tight"); plt.close(fig)

    rows = []
    for nm, k, d in zip("ABC", ids, dist):
        r, _ = day_context(str(meta.date[k].date()), meta.deployment[k], *ctx)
        rows.append({"panel": nm, "date": r["date"], "deployment": r["deployment"], "distance_to_2020-10-02": d,
                     "mean_ship_minutes": r["ship_minutes_mean"], "mean_wind_WSPD": r["wind_WSPD_mean"],
                     "mean_wave_WVHT_44098": r["waves_WVHT_44098_mean"], "wind_hours": r["wind_WSPD_hours_available"],
                     "n_eligible_same_season": len(cand)})
    pd.DataFrame(rows).to_csv(OUT / "unusual_day_U1.csv", index=False)
    print("U1", pd.DataFrame(rows).to_string())


# ---------------------------------------------------------------- main
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ds, w, meta, D = load()
    freqs = ds.frequencies
    # reproduce reference numbers
    i, j = wid(meta, "2021-11-27"), wid(meta, "2019-11-29")
    ref = {"shape": D["shape"][i, j], "level": D["level"][i, j]}
    assert abs(ref["shape"] - 0.2831) < 5e-5 and abs(ref["level"] - 0.3604) < 5e-5, ref
    print("reproduced", ref, "windows", len(meta))
    rows = []
    for lab, metric, a, b in PAIRS:
        ia, ib = wid(meta, a), wid(meta, b)
        da, db = meta.date[ia], meta.date[ib]
        rows.append({"pair": lab, "metric": metric, "date_a": a, "date_b": b, "id_a": ia, "id_b": ib,
                     "dep_a": meta.deployment[ia], "dep_b": meta.deployment[ib],
                     "same_deployment": meta.deployment[ia] == meta.deployment[ib],
                     "cross_year": da.year != db.year, "days_apart": abs((da - db).days),
                     "doy_circular_gap": int(circ_doy(np.array([da.day_of_year, db.day_of_year]))[0, 1]),
                     "dist_metric": D[metric][ia, ib], "shape_distance": D["shape"][ia, ib], "level_distance": D["level"][ia, ib]})
    pairs_df = pd.DataFrame(rows); pairs_df.to_csv(OUT / "pairs.csv", index=False)
    # check against existing motif tables
    for metric, f in (("shape", "shape_motifs.csv"), ("level", "level_motifs.csv")):
        mt = pd.read_csv(ROOT / "results" / "distance_first" / "tables" / f)
        for _, p in pairs_df[pairs_df.metric == metric].iterrows():
            hit = mt[(mt.source_window_id.isin([p.id_a, p.id_b])) & (mt.neighbor_window_id.isin([p.id_a, p.id_b]))]
            assert len(hit) == 1 and abs(hit.distance.iloc[0] - p.dist_metric) < 1e-9, (p.pair, hit)
    pair_figures(w, meta, freqs, pairs_df); contact_sheet(w, meta, freqs, pairs_df)

    # how far each pair day is from the all-days mean pattern (same RMS units), vs all days
    mrows = []
    for metric, vec in (("shape", w.shape_vectors), ("level", w.level_vectors)):
        dm = np.sqrt(((vec - vec.mean(0)) ** 2).mean(1))
        for _, p in pairs_df[pairs_df.metric == metric].iterrows():
            for side, i in (("A", p.id_a), ("B", p.id_b)):
                mrows.append({"pair": p.pair, "side": side, "metric": metric, "date": str(meta.date[i].date()),
                              "rms_distance_to_mean_pattern": dm[i], "pair_distance": p.dist_metric,
                              "median_all_days_to_mean": float(np.median(dm)),
                              "pct_of_days_closer_to_mean": float((dm < dm[i]).mean() * 100)})
    pd.DataFrame(mrows).to_csv(OUT / "pair_days_vs_mean_pattern.csv", index=False)

    ctx = load_context()
    c, a = pair_context(meta, pairs_df, ctx)
    c.to_csv(OUT / "pair_context.csv", index=False); a.to_csv(OUT / "pair_animals_native.csv", index=False)

    base, masks = baseline(meta, D, pairs_df, SEEDS)
    base.to_csv(OUT / "baseline_percentiles.csv", index=False)
    selection_effect(meta, D, masks).to_csv(OUT / "selection_pool_top10.csv", index=False)
    perm_null(meta, D, MASTER_SEED).to_csv(OUT / "selection_permutation_null.csv", index=False)
    nd, nb = nn_ratio(meta, D, pairs_df, MASTER_SEED)
    nd.to_csv(OUT / "nn_ratio_motif_days.csv", index=False); nb.to_csv(OUT / "nn_ratio_population.csv", index=False)

    un, top20, other = unusual(ds, w, meta, D, ctx)
    un.to_csv(OUT / "unusual_days.csv", index=False); top20.to_csv(OUT / "top20_shape_isolated_days.csv", index=False)
    u1_figures(w, meta, D, freqs, ctx)
    print("other unusual day:", other.date.date(), other.deployment)
    print("done")


if __name__ == "__main__":
    main()
