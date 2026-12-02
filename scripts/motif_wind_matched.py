"""Wind-matched baseline for the daily motif pairs (new outputs only, wind_matched_*).

Run from repo root:  .venv/bin/python -m scripts.motif_wind_matched
Wind is descriptive matching only; no causal reading.
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from scripts.motif_validation import (MASTER_SEED, MIN_SEP, N_PERM, OUT, ROOT, SEASON_DAYS,
                                      circ_doy, load, pool_masks, pools)

WINDY, CALIPER, MIN_HOURS = 9.0, 1.0, 20


def wind_series(meta):
    dc = pd.read_csv(ROOT / "results" / "extended_study" / "daily_context.csv", usecols=["window_id", "date", "WSPD"])
    dc["date"] = pd.to_datetime(dc.date, utc=True)
    wx = pd.read_csv(ROOT / "data" / "processed" / "weather_hourly_SB01_01-18.csv", usecols=["hour_utc", "WSPD"])
    wx["hour_utc"] = pd.to_datetime(wx.hour_utc, utc=True)
    cnt = wx.dropna().groupby(wx.dropna().hour_utc.dt.floor("D")).size()
    m = meta[["date"]].merge(dc[["date", "WSPD"]], on="date", how="left")
    assert len(m) == len(meta)
    hrs = m.date.map(cnt).fillna(0).to_numpy()
    w = m.WSPD.to_numpy(float)
    n_wind = int(np.isfinite(w).sum())
    w = np.where(hrs >= MIN_HOURS, w, np.nan)
    print(f"days with wind {n_wind}; with >= {MIN_HOURS} hourly values {int(np.isfinite(w).sum())}")
    return w, n_wind


def main():
    ds, wdw, meta, D = load()
    w, n_wind = wind_series(meta)
    ok = np.isfinite(w); n = len(meta)
    wf = np.where(ok, w, 0.0)
    both = ok[:, None] & ok[None, :]
    windy = (wf >= WINDY) & ok
    iu, day, doy, dep, elig, seas, same = pools(meta)
    dW = np.abs(wf[:, None] - wf[None, :])
    pools_m = {
        "all_season": elig & seas,
        "all_any": elig,
        "windy_season": elig & seas & windy[:, None] & windy[None, :],
        "windy_any": elig & windy[:, None] & windy[None, :],
        "caliper_season": elig & seas & both & (dW <= CALIPER),
        "caliper_any": elig & both & (dW <= CALIPER),
    }
    pairs = pd.read_csv(OUT / "pairs.csv")
    p1 = pairs.iloc[0]
    assert abs(D["shape"][p1.id_a, p1.id_b] - 0.2831) < 5e-5
    assert (D["shape"][iu][pools_m["all_season"][iu]] < D["shape"][p1.id_a, p1.id_b]).sum() == 0
    print("P1 reproduced: shape 0.2831, 0 closer season-only pairs")

    # pools table
    prow = []
    for name, m in pools_m.items():
        a, b = np.where(np.triu(m, 1))
        prow.append({"pool": name, "n_pairs": len(a), "n_days": len(np.unique(np.r_[a, b])),
                     "under_200_pairs": len(a) < 200,
                     "median_shape": float(np.median(D["shape"][a, b])), "median_level": float(np.median(D["level"][a, b]))})
    pd.DataFrame(prow).to_csv(OUT / "wind_matched_pools.csv", index=False)

    # pair ranks (exact enumeration, motif pair itself excluded from the pool)
    rrow = []
    for _, p in pairs.iterrows():
        ia, ib = int(p.id_a), int(p.id_b); Dm = D[p.metric]; d = Dm[ia, ib]
        for name, m0 in pools_m.items():
            m = m0.copy(); m[ia, ib] = m[ib, ia] = False
            v = Dm[iu][m[iu]]
            closer = int((v < d).sum())
            rrow.append({"pair": p.pair, "metric": p.metric, "distance": d, "pool": name, "pair_in_pool": bool(m0[ia, ib]),
                         "n_pool_pairs": len(v), "n_closer": closer, "rank": closer + 1,
                         "pool_median": float(np.median(v)) if len(v) else np.nan,
                         "pool_p01": float(np.quantile(v, .01)) if len(v) else np.nan,
                         "pool_p50": float(np.median(v)) if len(v) else np.nan,
                         "percentile_of_motif": float((v <= d).mean() * 100) if len(v) else np.nan,
                         "wind_a": w[ia], "wind_b": w[ib], "pair_season_matched": bool(seas[ia, ib])})
    rk = pd.DataFrame(rrow); rk.to_csv(OUT / "wind_matched_pair_ranks.csv", index=False)

    # scramble: windy-day set fixed on real wind, season assignment scrambled
    rng = np.random.default_rng(MASTER_SEED)
    wm = windy[:, None] & windy[None, :]
    srow = []
    for metric, Dm in D.items():
        obs_v = np.sort(Dm[iu][(elig & seas & wm)[iu]])
        obs = {"min": obs_v[0], "tenth": obs_v[9], "median": float(np.median(obs_v))}
        res = {k: [] for k in obs}
        for _ in range(N_PERM):
            perm = rng.permutation(n)
            dp, op = day[perm], doy[perm]
            m = (np.abs(dp[:, None] - dp[None, :]) >= MIN_SEP) & (circ_doy(op) <= SEASON_DAYS) & wm
            v = np.sort(Dm[iu][m[iu]])
            res["min"].append(v[0]); res["tenth"].append(v[9]); res["median"].append(np.median(v))
        for k in obs:
            r = np.array(res[k])
            srow.append({"metric": metric, "statistic": k, "observed": obs[k], "n_pool_pairs_observed": len(obs_v),
                         "perm_mean": r.mean(), "perm_p2.5": np.quantile(r, .025), "perm_p97.5": np.quantile(r, .975),
                         "frac_perm_le_observed": float((r <= obs[k]).mean()), "n_perm": N_PERM, "seed": MASTER_SEED})
    pd.DataFrame(srow).to_csv(OUT / "wind_matched_scramble.csv", index=False)

    # descriptive: distance vs wind difference / mean wind
    vrow = []
    for metric, Dm in D.items():
        for scope, base in (("all_eligible", elig), ("season_matched_eligible", elig & seas)):
            m = base & both
            a, b = np.where(np.triu(m, 1))
            d = Dm[a, b]
            for what, x in (("abs_wind_diff", dW[a, b]), ("pair_mean_wind", (wf[a] + wf[b]) / 2)):
                rho, pv = spearmanr(d, x)
                vrow.append({"metric": metric, "scope": scope, "wind_variable": what, "spearman_rho": rho, "p": pv, "n_pairs": len(a)})
        for name in ("all_any", "all_season", "windy_any", "windy_season"):
            v = Dm[iu][pools_m[name][iu]]
            vrow.append({"metric": metric, "scope": name, "wind_variable": "median_pair_distance", "spearman_rho": np.nan,
                         "p": np.nan, "n_pairs": len(v), "median_distance": float(np.median(v))})
    pd.DataFrame(vrow).to_csv(OUT / "wind_matched_wind_vs_distance.csv", index=False)

    # figure
    show = [("all_season", "all days, season-matched", "C0"), ("windy_season", "windy (>=9 m/s) days, season-matched", "C1"),
            ("windy_any", "windy days, any season", "C2")]
    fig, ax = plt.subplots(figsize=(9, 8))
    y = 0; ticks, labs = [], []
    for _, p in pairs.iterrows():
        for name, lab, c in show:
            r = rk[(rk.pair == p.pair) & (rk.pool == name)].iloc[0]
            m = pools_m[name].copy(); m[int(p.id_a), int(p.id_b)] = m[int(p.id_b), int(p.id_a)] = False
            v = D[p.metric][iu][m[iu]]
            ax.hlines(y, np.quantile(v, .01), np.quantile(v, .5), color=c, lw=7, alpha=.35,
                      label=f"pool 1st to 50th percentile: {lab}" if p.pair == "P1" else None)
            ax.plot(p.dist_metric, y, "k|" if not r.pair_in_pool else "kD", ms=10 if not r.pair_in_pool else 6,
                    label="motif pair distance (| = pair not in this pool)" if (p.pair == "P1" and name == "all_season") else None)
            ax.text(max(v.max() * 0, 0) + .01, y, "", va="center")
            y += 1
        ticks.append(y - 2); labs.append(f"{p.pair} ({p.metric})"); y += .6
    ax.set_yticks(ticks, labs); ax.invert_yaxis()
    ax.set(xlabel="pair distance (shape for P1 to P4, level for P5 and P6)",
           title="Motif pair distance vs the 1st to 50th percentile band of each pool")
    ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=1)
    fig.tight_layout(); fig.savefig(OUT / "wind_matched_ranks.png", dpi=150); plt.close(fig)
    print("done")


if __name__ == "__main__":
    main()
