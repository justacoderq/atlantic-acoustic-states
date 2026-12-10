"""Run the three follow-up deep-dive analyses:
1. Cross-Site Proof (SB01 vs SB02 vs SB03): summer 200 Hz weekday/weekend shift
   and simultaneous checks on SB01's 400 Hz > 5 dB nocturnal spikes.
2. Physical Ground-Truthing of Verified 'Good' Raw FLAC Waveforms:
   2019-02-04 22:00 UTC (SB01_02, 109.1 dB @ 1.6 kHz) &
   2021-03-10 09:00 UTC (SB01_14, +19.0 dB @ 400 Hz) vs Oct 2 Unverified SB01_12.
3. Automated 'Sensor/Anomaly vs Vessel vs Background' acoustic-only classifier
   using Leave-One-Deployment-Out / deployment-grouped evaluation.

Run: python -m scripts.run_three_angles
"""
from __future__ import annotations

import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import welch
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

from src.data_loading import load_acoustic_spectrum
from scripts.run_wow_discoveries import build_hourly_merged_frame

ROOT = Path(__file__).resolve().parents[1]
AUDIO_DEPS = ROOT / 'results' / 'october_investigation' / 'audio_deps'
if AUDIO_DEPS.exists() and str(AUDIO_DEPS) not in sys.path:
    sys.path.insert(0, str(AUDIO_DEPS))
import soundfile as sf  # noqa: E402

EXT_DIR = ROOT / 'results' / 'wow_discoveries' / 'external_proof'
OUT_TAB = ROOT / 'results' / 'wow_discoveries' / 'tables'
OUT_FIG = ROOT / 'reports' / 'final_figures'


def load_erddap_tol_csv(path: Path, site_label: str, dep_label: str) -> pd.DataFrame:
    # ERDDAP griddap CSV has row 0 = header, row 1 = units
    df = pd.read_csv(path, skiprows=[1])
    df['time'] = pd.to_datetime(df['time'], utc=True)
    df['frequency'] = pd.to_numeric(df['frequency'], errors='coerce')
    df['spl'] = pd.to_numeric(df['sound_pressure_levels'], errors='coerce')
    piv = df.pivot_table(index='time', columns='frequency', values='spl')
    piv.columns = [f'sound_{int(round(c))}Hz' if float(c).is_integer() else f'sound_{c}Hz' for c in piv.columns]
    # Note standard TOL frequency column matching (~315, ~400, ~500, ~200, ~63)
    rename = {}
    for col in piv.columns:
        val = float(col.replace('sound_', '').replace('Hz', ''))
        if abs(val - 200) < 5:
            rename[col] = 'sound_200Hz'
        elif abs(val - 315) < 5:
            rename[col] = 'sound_315Hz'
        elif abs(val - 400) < 5:
            rename[col] = 'sound_400Hz'
        elif abs(val - 500) < 5:
            rename[col] = 'sound_500Hz'
        elif abs(val - 63) < 3:
            rename[col] = 'sound_63Hz'
        elif abs(val - 20) < 2:
            rename[col] = 'sound_20Hz'
    piv = piv.rename(columns=rename).reset_index()
    piv['site'] = site_label
    piv['deployment'] = dep_label
    piv['c400'] = piv['sound_400Hz'] - 0.5 * (piv['sound_315Hz'] + piv['sound_500Hz'])
    piv['date'] = piv['time'].dt.strftime('%Y-%m-%d')
    piv['hour'] = piv['time'].dt.hour
    piv['month'] = piv['time'].dt.month
    piv['is_weekend'] = piv['time'].dt.dayofweek >= 5
    return piv


def run_cross_site(hdf_sb01: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Angle 1: Compare summer 200 Hz diurnal clock and 400 Hz spikes across SB01, SB02, SB03."""
    frames = []
    # Load SB02 & SB03 CSVs
    for p in sorted(EXT_DIR.glob('noaaSanctSound_SB*_TOL_1h.csv')):
        parts = p.stem.split('_')  # noaaSanctSound, SB02, 10, TOL, 1h
        site, dep = parts[1], f'{parts[1]}_{parts[2]}'
        frames.append(load_erddap_tol_csv(p, site, dep))

    # Also include SB02_12 from NetCDF if xarray/scipy available
    try:
        import xarray as xr
        ds = xr.open_dataset(ROOT / 'results' / 'october_investigation' / 'SB02_12_TOL_1h.nc')
        arr = ds.sound_pressure_levels
        d12 = pd.DataFrame({
            'time': pd.to_datetime(ds.time.values, utc=True),
            'sound_20Hz': arr.sel(frequency=20).values,
            'sound_63Hz': arr.sel(frequency=63).values,
            'sound_200Hz': arr.sel(frequency=200).values,
            'sound_315Hz': arr.sel(frequency=315).values,
            'sound_400Hz': arr.sel(frequency=400).values,
            'sound_500Hz': arr.sel(frequency=500).values,
        })
        d12['site'] = 'SB02'
        d12['deployment'] = 'SB02_12'
        d12['c400'] = d12['sound_400Hz'] - 0.5 * (d12['sound_315Hz'] + d12['sound_500Hz'])
        d12['date'] = d12['time'].dt.strftime('%Y-%m-%d')
        d12['hour'] = d12['time'].dt.hour
        d12['month'] = d12['time'].dt.month
        d12['is_weekend'] = d12['time'].dt.dayofweek >= 5
        frames.append(d12)
    except Exception as e:
        print('SB02_12 nc note:', e)

    sb01_sub = hdf_sb01[hdf_sb01['deployment'].isin(['SB01_10', 'SB01_12', 'SB01_14', 'SB01_16'])].copy()
    sb01_sub['site'] = 'SB01'
    sb01_sub['c400'] = sb01_sub['sound_400Hz'] - 0.5 * (sb01_sub['sound_315Hz'] + sb01_sub['sound_500Hz'])
    all_sites = pd.concat(
        [sb01_sub[['time', 'site', 'deployment', 'date', 'hour', 'month', 'is_weekend',
                   'sound_20Hz', 'sound_63Hz', 'sound_200Hz', 'sound_400Hz', 'c400']]] +
        [f[['time', 'site', 'deployment', 'date', 'hour', 'month', 'is_weekend',
            'sound_20Hz', 'sound_63Hz', 'sound_200Hz', 'sound_400Hz', 'c400']] for f in frames],
        ignore_index=True
    )

    # 1A: Summer (June-Aug) 200 Hz diurnal swing & weekday vs weekend peak across sites
    summer = all_sites[all_sites['month'].isin([6, 7, 8])].copy()
    summer['d200'] = summer['sound_200Hz'] - summer.groupby(['site', 'date'])['sound_200Hz'].transform('mean')
    clock_rows = []
    for (site, wk), grp in summer.groupby(['site', 'is_weekend']):
        curve = grp.groupby('hour')['d200'].mean()
        clock_rows.append({
            'site': site,
            'day_type': 'Weekend' if wk else 'Weekday',
            'hours': len(grp),
            'swing_200hz_db': round(float(curve.max() - curve.min()), 2),
            'peak_hour_utc': int(curve.idxmax()),
            'trough_hour_utc': int(curve.idxmin()),
        })
    df_clock = pd.DataFrame(clock_rows)

    # 1B: Check every SB01 400 Hz > 5 dB spike where SB02 or SB03 have simultaneous coverage
    sb01_all = hdf_sb01.copy()
    sb01_all['c400'] = sb01_all['sound_400Hz'] - 0.5 * (sb01_all['sound_315Hz'] + sb01_all['sound_500Hz'])
    spikes_01 = sb01_all[sb01_all['c400'] > 5.0][['time', 'deployment', 'sound_400Hz', 'c400']].rename(
        columns={'deployment': 'sb01_dep', 'sound_400Hz': 'sb01_400hz', 'c400': 'sb01_c400'}
    )
    sb02_df = all_sites[all_sites['site'] == 'SB02'][['time', 'deployment', 'sound_400Hz', 'c400']].rename(
        columns={'deployment': 'sb02_dep', 'sound_400Hz': 'sb02_400hz', 'c400': 'sb02_c400'}
    )
    sb03_df = all_sites[all_sites['site'] == 'SB03'][['time', 'deployment', 'sound_400Hz', 'c400']].rename(
        columns={'deployment': 'sb03_dep', 'sound_400Hz': 'sb03_400hz', 'c400': 'sb03_c400'}
    )
    cross_spikes = spikes_01.merge(sb02_df, on='time', how='left').merge(sb03_df, on='time', how='left')
    # Filter to spikes with at least SB02 or SB03 overlap
    cross_spikes = cross_spikes[cross_spikes['sb02_c400'].notna() | cross_spikes['sb03_c400'].notna()].sort_values('sb01_c400', ascending=False)

    df_clock.to_csv(OUT_TAB / 'followup_cross_site_summer_clock.csv', index=False)
    cross_spikes.to_csv(OUT_TAB / 'followup_cross_site_400hz_spikes.csv', index=False)
    return df_clock, cross_spikes


def analyze_flac_window(flac_path: Path, offset_sec: float, duration_sec: float, label: str) -> dict:
    """Compute physical signal diagnostics on a 60s FLAC segment without assuming anything."""
    with sf.SoundFile(flac_path) as f:
        sr = f.samplerate
        total_sec = len(f) / sr
        start_frame = int(max(0, min(len(f) - int(duration_sec * sr), offset_sec * sr)))
        f.seek(start_frame)
        x = f.read(int(duration_sec * sr), dtype='float64')
    if x.ndim > 1:
        x = x[:, 0]
    dc = float(np.mean(x))
    xc = x - dc
    rms = float(np.sqrt(np.mean(xc ** 2)))
    peak_abs = float(np.max(np.abs(xc)))

    # 50 ms envelope burst ratio
    hop = max(1, int(0.05 * sr))
    n_win = len(xc) // hop
    env = np.sqrt(np.mean(xc[: n_win * hop].reshape(n_win, hop) ** 2, axis=1))
    burst_ratio = float(np.max(env) / max(1e-12, np.median(env)))
    peak_t_rel = float(np.argmax(env) * 0.05)

    # Welch PSD 0 - 24 kHz
    nfft = min(len(xc), sr)  # 1 Hz resolution!
    freqs, psd = welch(xc, fs=sr, nperseg=nfft, noverlap=nfft // 2, scaling='spectrum')
    def band_db(f_lo, f_hi):
        m = (freqs >= f_lo) & (freqs <= f_hi)
        return float(10.0 * np.log10(max(1e-20, np.sum(psd[m]))))

    dom_idx = int(np.argmax(psd[freqs >= 1.0]))
    dom_freq = float(freqs[freqs >= 1.0][dom_idx])

    return {
        'label': label,
        'file': flac_path.name,
        'sr_hz': int(sr),
        'file_dur_hr': round(total_sec / 3600.0, 2),
        'offset_sec': round(offset_sec, 1),
        'dc_offset': round(dc, 6),
        'rms': round(rms, 6),
        'burst_max_over_med_50ms': round(burst_ratio, 2),
        'burst_rel_sec': round(peak_t_rel, 2),
        'dom_freq_hz': round(dom_freq, 1),
        'pwr_1_10hz_db': round(band_db(1, 10), 2),
        'pwr_10_50hz_db': round(band_db(10, 50), 2),
        'pwr_350_450hz_db': round(band_db(350, 450), 2),
        'pwr_1k_4khz_db': round(band_db(1000, 4000), 2),
        'pwr_10k_24khz_db': round(band_db(10000, 24000), 2),
    }


def scan_hour_in_flac(flac_path: Path, hour_start_offset_sec: float, label_prefix: str) -> tuple[list[dict], tuple[np.ndarray, np.ndarray, str]]:
    """Scan all 60 minutes across a target UTC hour in 10s chunks to pinpoint the true peak window."""
    rows = []
    with sf.SoundFile(flac_path) as f:
        sr = f.samplerate
        total_sec = len(f) / sr
    # Scan up to 3600s in 60s steps (or clip end)
    end_sec = min(total_sec - 60.0, hour_start_offset_sec + 3600.0)
    best_band_val = -999.0
    best_offset = hour_start_offset_sec
    step = 60.0
    cur = max(0.0, hour_start_offset_sec)
    with sf.SoundFile(flac_path) as f:
        sr = f.samplerate
        while cur <= end_sec:
            f.seek(int(cur * sr))
            seg = f.read(int(60.0 * sr), dtype='float64')
            if seg.ndim > 1:
                seg = seg[:, 0]
            seg = seg - np.mean(seg)
            freqs, psd = welch(seg, fs=sr, nperseg=min(len(seg), sr), noverlap=sr // 2, scaling='spectrum')
            if '20190204' in label_prefix:
                val = 10 * np.log10(max(1e-20, np.sum(psd[(freqs >= 1000) & (freqs <= 4000)])))
            else:
                p400 = np.sum(psd[(freqs >= 355) & (freqs <= 447)])
                p315 = np.sum(psd[(freqs >= 282) & (freqs <= 355)])
                p500 = np.sum(psd[(freqs >= 447) & (freqs <= 562)])
                val = 10 * np.log10(max(1e-20, p400)) - 0.5 * (
                    10 * np.log10(max(1e-20, p315)) + 10 * np.log10(max(1e-20, p500))
                )
            if val > best_band_val:
                best_band_val = val
                best_offset = cur
            cur += step

    peak_diag = analyze_flac_window(flac_path, best_offset, 60.0, f'{label_prefix}_peak_minute')
    quiet_diag = analyze_flac_window(flac_path, max(0.0, hour_start_offset_sec), 60.0, f'{label_prefix}_hour_start')
    rows.extend([quiet_diag, peak_diag])

    # Extract full PSD of best 60s window for plotting
    with sf.SoundFile(flac_path) as f:
        sr = f.samplerate
        f.seek(int(best_offset * sr))
        seg = f.read(int(60.0 * sr), dtype='float64')
    if seg.ndim > 1:
        seg = seg[:, 0]
    seg = seg - np.mean(seg)
    freqs, psd = welch(seg, fs=sr, nperseg=sr, noverlap=sr // 2, scaling='spectrum')
    return rows, (freqs, 10.0 * np.log10(np.maximum(psd, 1e-20)), label_prefix)


def run_raw_audio_forensics() -> tuple[pd.DataFrame, dict]:
    """Angle 2: Physical ground-truthing of verified Good FLACs vs Oct 2 Unverified FLACs."""
    rows = []
    psds = {}

    f02 = EXT_DIR / 'SanctSound_SB01_02_671404073_20190204T172931Z.flac'
    # Starts 17:29:31Z -> 22:00:00Z is 4h 30m 29s = 16229 s
    if f02.exists():
        r02, psd02 = scan_hour_in_flac(f02, 16229.0, '20190204_22UTC_SB01_02_Good')
        rows.extend(r02)
        psds['2019-02-04 22UTC (SB01_02 Good)'] = psd02

    f14 = EXT_DIR / 'SanctSound_SB01_14_67678214_210310064202.flac'
    # Starts 06:42:02Z -> 09:00:00Z is 2h 17m 58s = 8278 s
    if f14.exists():
        r14, psd14 = scan_hour_in_flac(f14, 8278.0, '20210310_09UTC_SB01_14_Good')
        rows.extend(r14)
        psds['2021-03-10 09UTC (SB01_14 Good)'] = psd14

    # Compare directly against the Oct 2 SB01_12 clips on identical scale
    oct_clip_dir = ROOT / 'results' / 'october_investigation' / 'source' / 'data' / 'audio_samples' / 'clips'
    for cname, lbl in [
        ('U1-early_SB01_12_20201002T013115Z_60s.flac', '20201002_0131UTC_SB01_12_Unverified'),
        ('U1-late_SB01_12_20201002T080915Z_60s.flac', '20201002_0809UTC_SB01_12_Unverified'),
    ]:
        p = oct_clip_dir / cname
        if p.exists():
            diag = analyze_flac_window(p, 0.0, 60.0, lbl)
            rows.append(diag)
            with sf.SoundFile(p) as f:
                sr = f.samplerate
                seg = f.read(dtype='float64')
            if seg.ndim > 1:
                seg = seg[:, 0]
            seg = seg - np.mean(seg)
            freqs, psd = welch(seg, fs=sr, nperseg=sr, noverlap=sr // 2, scaling='spectrum')
            psds[lbl] = (freqs, 10.0 * np.log10(np.maximum(psd, 1e-20)), lbl)

    df_flac = pd.DataFrame(rows)
    df_flac.to_csv(OUT_TAB / 'followup_verified_good_flac_forensics.csv', index=False)
    return df_flac, psds


def run_sensor_vs_nature_classifier(hdf: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Angle 3: Leave-One-Deployment-Out acoustic-only classifier for
    (A) Unverified / SB01_12-style calm bass surges vs (B) Calm 20 kHz ship blasts.
    """
    qmeta = pd.read_csv(ROOT / 'results' / 'october_investigation' / 'source' / 'data' / 'audio_samples' / 'deployment_quality.csv')
    hdf = hdf.merge(qmeta[['deployment', 'recorder_serial', 'quality_flag']], on='deployment', how='left')
    hdf = hdf.sort_values('time').reset_index(drop=True)

    # Strictly acoustic features ONLY (no WSPD, no ship_minutes, no deployment/quality labels)
    band_cols = [c for c in hdf.columns if c.startswith('sound_') and c.endswith('Hz')]
    feats = pd.DataFrame(index=hdf.index)
    for b in ['sound_13Hz', 'sound_20Hz', 'sound_63Hz', 'sound_200Hz', 'sound_400Hz', 'sound_1600Hz', 'sound_4000Hz', 'sound_20000Hz']:
        if b in hdf.columns:
            feats[b] = hdf[b]
    feats['spectral_tilt_20_to_20k'] = hdf['sound_20000Hz'] - hdf['sound_20Hz']
    feats['lf_to_mid_ratio'] = hdf[['sound_16Hz', 'sound_20Hz', 'sound_25Hz']].mean(axis=1) - hdf[['sound_200Hz', 'sound_500Hz']].mean(axis=1)
    feats['hf_excess_20k_over_4k'] = hdf['sound_20000Hz'] - hdf['sound_4000Hz']
    feats['c400_contrast'] = hdf['sound_400Hz'] - 0.5 * (hdf['sound_315Hz'] + hdf['sound_500Hz'])
    feats['mid_roar_excess'] = hdf['sound_1600Hz'] - hdf['sound_4000Hz']
    # Temporal roughness (within-deployment hour-to-hour jump so deployment boundaries aren't artifacts)
    feats['jump_20hz_1h'] = hdf.groupby('deployment')['sound_20Hz'].diff().abs().fillna(0.0)
    feats['jump_20k_1h'] = hdf.groupby('deployment')['sound_20000Hz'].diff().abs().fillna(0.0)

    # Target 1: Detect calm (<5 m/s) 20 kHz > 95 dB Vessel Blast using acoustic shape/temporal cues EXCLUDING raw sound_20000Hz!
    # Why exclude raw sound_20000Hz? To test if spectral shape (hf_excess_20k_over_4k, spectral_tilt) + jump identifies calm vessel hours vs windy high-freq hours!
    mask_valid = hdf['WSPD'].notna() & hdf['ship_minutes'].notna()
    df_m = hdf[mask_valid].copy()
    X_cols_ship = ['sound_20Hz', 'sound_63Hz', 'sound_200Hz', 'sound_400Hz', 'hf_excess_20k_over_4k', 'lf_to_mid_ratio', 'spectral_tilt_20_to_20k', 'jump_20hz_1h', 'jump_20k_1h']
    y_calm_ship = ((df_m['WSPD'] < 5.0) & (df_m['sound_20000Hz'] > 95.0) & (df_m['ship_minutes'] > 0)).astype(int).values
    y_unverified_dep = (df_m['quality_flag'] == 'Unverified').astype(int).values

    # Evaluate LODO AUROC for Calm 20 kHz Vessel Blast on deployments that have positives
    deps = df_m['deployment'].values
    X_s = feats.loc[df_m.index, X_cols_ship].fillna(0.0).values
    oof_probs = np.zeros(len(df_m))
    for dep in np.unique(deps):
        tr = deps != dep
        te = deps == dep
        if y_calm_ship[tr].sum() < 3:
            continue
        clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500, class_weight='balanced'))
        clf.fit(X_s[tr], y_calm_ship[tr])
        oof_probs[te] = clf.predict_proba(X_s[te])[:, 1]
    auroc_calm_ship = float(roc_auc_score(y_calm_ship, oof_probs))
    ap_calm_ship = float(average_precision_score(y_calm_ship, oof_probs))

    # Target 2: Unverified-like Low-Frequency Strum/Gain Signature (13-25 Hz vs 63-200 Hz, calm bass jumps, 400 Hz contrast)
    X_cols_unv = ['spectral_tilt_20_to_20k', 'lf_to_mid_ratio', 'c400_contrast', 'mid_roar_excess', 'jump_20hz_1h', 'jump_20k_1h']
    X_u = feats.loc[df_m.index, X_cols_unv].fillna(0.0).values
    # Train on 2/3 deployments to predict held-out Unverified vs Good deployments?
    # Note: only 3 deployments are Unverified (SB01_11, 12, 13), so hold out 1 Unverified + 5 Good per fold (3-fold GroupKFold by Unverified dep!)
    unv_deps = ['SB01_11', 'SB01_12', 'SB01_13']
    oof_unv = np.zeros(len(df_m))
    for hold_u in unv_deps:
        tr = (deps != hold_u)
        te = (deps == hold_u)
        clf_u = HistGradientBoostingClassifier(max_depth=4, max_iter=100, random_state=42)
        clf_u.fit(X_u[tr], y_unverified_dep[tr])
        oof_unv[te] = clf_u.predict_proba(X_u[te])[:, 1]
    # Also score Good deployments out-of-sample (trained on the other 14 Good + 3 Unverified)
    good_deps = [d for d in np.unique(deps) if d not in unv_deps]
    for hold_g in good_deps:
        tr = (deps != hold_g)
        te = (deps == hold_g)
        clf_u = HistGradientBoostingClassifier(max_depth=4, max_iter=100, random_state=42)
        clf_u.fit(X_u[tr], y_unverified_dep[tr])
        oof_unv[te] = clf_u.predict_proba(X_u[te])[:, 1]
    auroc_unv = float(roc_auc_score(y_unverified_dep, oof_unv))

    # Rule-based interpretable Sensor/Anomaly vs Calm Ship Flag check
    calm_bass_surge = (feats['lf_to_mid_ratio'] > 12.0) & (feats['jump_20hz_1h'] > 8.0)
    hf_ship_blast = (feats['hf_excess_20k_over_4k'] > 12.0)

    df_m['prob_calm_vessel_lodo'] = oof_probs
    df_m['prob_unverified_lodo'] = oof_unv
    df_m['rule_calm_bass_surge'] = calm_bass_surge.loc[df_m.index].values
    df_m['rule_hf_ship_blast'] = hf_ship_blast.loc[df_m.index].values

    metrics = pd.DataFrame([{
        'lodo_auroc_calm_20khz_vessel': round(auroc_calm_ship, 4),
        'lodo_ap_calm_20khz_vessel': round(ap_calm_ship, 4),
        'lodo_auroc_unverified_deployment_shape': round(auroc_unv, 4),
        'rule_hf_excess_gt12_hours': int(df_m['rule_hf_ship_blast'].sum()),
        'rule_hf_excess_gt12_ship_pct': round(100.0 * float((df_m.loc[df_m['rule_hf_ship_blast'], 'ship_minutes'] > 0).mean()), 1) if df_m['rule_hf_ship_blast'].any() else 0.0,
        'rule_calm_bass_surge_hours': int(df_m['rule_calm_bass_surge'].sum()),
        'rule_calm_bass_surge_oct2_count': int(df_m.loc[df_m['date'] == '2020-10-02', 'rule_calm_bass_surge'].sum()),
    }])

    per_dep = (
        df_m.groupby(['deployment', 'quality_flag', 'recorder_serial'], sort=False)
        .agg(
            hours=('time', 'count'),
            mean_unv_prob=('prob_unverified_lodo', 'mean'),
            calm_bass_surge_hrs=('rule_calm_bass_surge', 'sum'),
            hf_ship_blast_hrs=('rule_hf_ship_blast', 'sum'),
            mean_lf_to_mid_db=('lf_to_mid_ratio', 'mean') if 'lf_to_mid_ratio' in df_m else ('sound_20Hz', 'mean'),
        )
        .reset_index()
    )
    metrics.to_csv(OUT_TAB / 'followup_sensor_vs_nature_metrics.csv', index=False)
    per_dep.to_csv(OUT_TAB / 'followup_sensor_vs_nature_by_dep.csv', index=False)
    return metrics, per_dep


def make_summary_figure(df_clock: pd.DataFrame, psds: dict, cross_spikes: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8), constrained_layout=True)

    # Panel A: Cross-site Summer 200 Hz diurnal shift (Weekday vs Weekend across SB01, SB02, SB03)
    sites = ['SB01', 'SB02', 'SB03']
    x = np.arange(len(sites))
    w = 0.35
    wkday = [df_clock[(df_clock['site'] == s) & (df_clock['day_type'] == 'Weekday')]['peak_hour_utc'].iloc[0] for s in sites]
    wkend = [df_clock[(df_clock['site'] == s) & (df_clock['day_type'] == 'Weekend')]['peak_hour_utc'].iloc[0] for s in sites]
    sw_d = [df_clock[(df_clock['site'] == s) & (df_clock['day_type'] == 'Weekday')]['swing_200hz_db'].iloc[0] for s in sites]
    sw_e = [df_clock[(df_clock['site'] == s) & (df_clock['day_type'] == 'Weekend')]['swing_200hz_db'].iloc[0] for s in sites]
    axes[0].bar(x - w/2, sw_d, width=w, color='#1D4ED8', label='Weekday swing (dB)')
    axes[0].bar(x + w/2, sw_e, width=w, color='#D97706', label='Weekend swing (dB)')
    for i in range(len(sites)):
        axes[0].text(x[i] - w/2, sw_d[i] + 0.25, f'{sw_d[i]:.1f} dB\npk {wkday[i]:02d}Z', ha='center', va='bottom', fontsize=8.5)
        axes[0].text(x[i] + w/2, sw_e[i] + 0.25, f'{sw_e[i]:.1f} dB\npk {wkend[i]:02d}Z', ha='center', va='bottom', fontsize=8.5)
    axes[0].set_xticks(x, sites)
    axes[0].set_ylim(0, max(sw_d + sw_e) + 2.6)
    axes[0].set_ylabel('Summer 200 Hz diurnal swing (dB)')
    axes[0].set_title('A. Cross-Site Regional Clock\n(SB01, SB02 & SB03 Summer)', fontweight='bold')
    axes[0].legend(fontsize=8.5)
    axes[0].grid(axis='y', alpha=0.25)

    # Panel B: Top 400 Hz > 5 dB spikes on SB01 vs simultaneous SB02 / SB03
    top_sp = cross_spikes.head(8).copy()
    idx_s = np.arange(len(top_sp))
    axes[1].barh(idx_s - 0.2, top_sp['sb01_c400'], height=0.32, color='#B91C1C', label='SB01')
    axes[1].barh(idx_s + 0.2, top_sp['sb02_c400'].fillna(top_sp['sb03_c400']), height=0.32, color='#0F766E', label='SB02 / SB03 (same UTC hr)')
    axes[1].set_yticks(idx_s, [pd.to_datetime(t).strftime('%Y-%m-%d %H:%MZ') for t in top_sp['time']], fontsize=8)
    axes[1].invert_yaxis()
    axes[1].axvline(0, color='#64748B', lw=0.8)
    axes[1].set_xlabel('400 Hz local contrast vs 315/500 Hz (dB)')
    axes[1].set_title('B. Do SB01 400 Hz Spikes Hit SB02/SB03?', fontweight='bold')
    axes[1].legend(fontsize=8.5)
    axes[1].grid(axis='x', alpha=0.25)

    # Panel C: Verified Good FLAC PSDs vs Oct 2 Unverified FLAC PSDs
    palette = {
        '2019-02-04 22UTC (SB01_02 Good)': ('#7C3AED', '-', 2.0),
        '2021-03-10 09UTC (SB01_14 Good)': ('#059669', '-', 2.0),
        '20201002_0131UTC_SB01_12_Unverified': ('#DC2626', '--', 1.8),
        '20201002_0809UTC_SB01_12_Unverified': ('#EA580C', ':', 1.9),
    }
    for key, (freqs, p_db, _) in psds.items():
        col, ls, lw = palette.get(key, ('#334155', '-', 1.5))
        m = (freqs >= 2) & (freqs <= 10000)
        axes[2].semilogx(freqs[m], p_db[m], color=col, ls=ls, lw=lw, label=key, alpha=0.9)
    axes[2].axvline(6.0, color='#DC2626', ls=':', alpha=0.45)
    axes[2].axvline(387.0, color='#059669', ls=':', alpha=0.45)
    axes[2].axvline(1600.0, color='#7C3AED', ls=':', alpha=0.45)
    axes[2].set_xlabel('Frequency (Hz, log scale)')
    axes[2].set_ylabel('Relative PSD (dB re FS²)')
    axes[2].set_title('C. Raw FLAC Spectra: Verified Good\nvs. Oct 2 Unverified', fontweight='bold')
    axes[2].legend(fontsize=7.3, loc='lower left')
    axes[2].grid(True, which='both', alpha=0.2)

    fig.savefig(OUT_FIG / 'cross_site_and_verified_flac.png', dpi=200)
    plt.close(fig)


def main() -> None:
    OUT_TAB.mkdir(parents=True, exist_ok=True)
    OUT_FIG.mkdir(parents=True, exist_ok=True)

    dataset = load_acoustic_spectrum(ROOT / 'Data Mining Project' / 'all.csv')
    hdf = build_hourly_merged_frame(dataset)

    df_clock, cross_spikes = run_cross_site(hdf)
    df_flac, psds = run_raw_audio_forensics()
    metrics, per_dep = run_sensor_vs_nature_classifier(hdf)
    make_summary_figure(df_clock, psds, cross_spikes)

    print('=== 1A. CROSS-SITE SUMMER 200 HZ CLOCK ===')
    print(df_clock.to_string(index=False))
    print('\n=== 1B. SB01 400 HZ (>5 dB) SPIKES VS SIMULTANEOUS SB02/SB03 ===')
    print(cross_spikes.to_string(index=False))
    print('\n=== 2. VERIFIED GOOD vs OCT 2 RAW FLAC DIAGNOSTICS ===')
    print(df_flac.to_string(index=False))
    print('\n=== 3. AUTOMATED SENSOR VS NATURE CLASSIFIER METRICS ===')
    print(metrics.to_string(index=False))


if __name__ == '__main__':
    main()
