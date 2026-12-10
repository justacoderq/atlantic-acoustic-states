"""Execute the three follow-up analytical checks using local repository data:
1. Cross-site SB01 vs SB02_12 comparison on Oct 2, 2020 and deployment SB02_12.
2. Context & spectral deep dive on verified 'Good' anomalies (2019-02-04, 2021-03-10).
3. Deployment-level 'Sensor/Deployment vs Nature/Vessel' signature check across all 18 deployments.

Run: python -m scripts.run_followup_checks
"""
from pathlib import Path
import pandas as pd
import numpy as np
from src.data_loading import load_acoustic_spectrum
from scripts.run_wow_discoveries import build_hourly_merged_frame

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / 'results' / 'wow_discoveries' / 'tables'
OCT_DIR = ROOT / 'results' / 'october_investigation'


def run():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dataset = load_acoustic_spectrum(ROOT / 'Data Mining Project' / 'all.csv')
    hdf = build_hourly_merged_frame(dataset).sort_values('time').reset_index(drop=True)

    qmeta = pd.read_csv(OCT_DIR / 'source' / 'data' / 'audio_samples' / 'deployment_quality.csv')
    hdf = hdf.merge(qmeta[['deployment', 'recorder_serial', 'quality_flag']], on='deployment', how='left')
    hdf['c400'] = hdf['sound_400Hz'] - 0.5 * (hdf['sound_315Hz'] + hdf['sound_500Hz'])

    # --- Q1: Cross-site SB01 vs SB02_12 ---
    sb02 = pd.read_csv(OCT_DIR / 'SB02_hourly_contrast.csv')
    cross = pd.read_csv(OCT_DIR / 'october2_cross_site_hourly.csv')
    oct2_sb01 = hdf[hdf['date'] == '2020-10-02']

    q1_summary = {
        'sb02_hours_total': len(sb02),
        'sb02_400hz_gt_3db_hours': int((sb02['SB02_contrast'] > 3.0).sum()),
        'sb02_400hz_gt_5db_hours': int((sb02['SB02_contrast'] > 5.0).sum()),
        'sb02_400hz_max_db': float(sb02['SB02_contrast'].max()),
        'sb02_400hz_max_ts': str(sb02.loc[sb02['SB02_contrast'].idxmax(), 'time']),
        'sb01_oct2_01utc_20hz': float(oct2_sb01.loc[oct2_sb01['hour'] == 1, 'sound_20Hz'].iloc[0]),
        'sb01_oct2_04utc_20hz': float(oct2_sb01.loc[oct2_sb01['hour'] == 4, 'sound_20Hz'].iloc[0]),
        'sb01_oct2_21utc_400_contrast': float(cross.loc[cross['time'].str.contains('21:00'), '400_contrast_db'].iloc[0]),
        'sb02_oct2_21utc_400_contrast': float(cross.loc[cross['time'].str.contains('21:00'), 'SB02_contrast'].iloc[0]),
    }

    # Try checking SB02_12_TOL_1h.nc for 20 Hz calm surge on Oct 2 if scipy.io / netCDF4 works
    try:
        from scipy.io import netcdf_file
        with netcdf_file(OCT_DIR / 'SB02_12_TOL_1h.nc', 'r', mmap=False) as nc:
            q1_summary['sb02_nc_vars'] = ','.join(nc.variables.keys())
    except Exception as e:
        try:
            import xarray as xr
            ds = xr.open_dataset(OCT_DIR / 'SB02_12_TOL_1h.nc')
            q1_summary['sb02_nc_vars'] = ','.join(ds.data_vars.keys())
        except Exception as e2:
            q1_summary['sb02_nc_note'] = f'{type(e).__name__}: {e2}'

    pd.DataFrame([q1_summary]).to_csv(OUT_DIR / 'followup_q1_cross_site.csv', index=False)

    # --- Q2: Verified Good Anomalies Deep Dive ---
    rows_q2 = []
    for label, target in [
        ('2019-02-04_1to4kHz_roar', '2019-02-04'),
        ('2021-03-10_400Hz_spike', '2021-03-10'),
        ('2020-10-02_unverified', '2020-10-02'),
    ]:
        sub = hdf[hdf['date'] == target]
        if '2019' in target:
            peak_row = sub.loc[sub['sound_1600Hz'].idxmax()]
        else:
            peak_row = sub.loc[sub['c400'].idxmax()]
        dol_hrs = int((sub['dolphins'] > 0).sum()) if sub['dolphins'].notna().any() else -1
        cod_hrs = int((sub['atlantic_cod'] > 0).sum()) if sub['atlantic_cod'].notna().any() else -1
        rows_q2.append({
            'event': label,
            'date': target,
            'deployment': peak_row['deployment'],
            'quality_flag': peak_row['quality_flag'],
            'recorder_serial': str(peak_row['recorder_serial']),
            'daily_wspd_mean': float(sub['WSPD'].mean()),
            'daily_ship_min_mean': float(sub['ship_minutes'].mean()),
            'dolphin_pos_hours': dol_hrs,
            'cod_pos_hours': cod_hrs,
            'peak_hour_utc': int(peak_row['hour']),
            'peak_hour_wspd': float(peak_row['WSPD']),
            'peak_hour_ship_min': float(peak_row['ship_minutes']),
            'peak_hour_20hz': float(peak_row['sound_20Hz']),
            'peak_hour_400hz': float(peak_row['sound_400Hz']),
            'peak_hour_c400_db': float(peak_row['c400']),
            'peak_hour_1600hz': float(peak_row['sound_1600Hz']),
            'peak_hour_20khz': float(peak_row['sound_20000Hz']),
        })
    df_q2 = pd.DataFrame(rows_q2)
    df_q2.to_csv(OUT_DIR / 'followup_q2_verified_outliers.csv', index=False)

    # --- Q3: Automated "Sensor vs Nature" Signature Across All 18 Deployments ---
    lf = hdf[['sound_16Hz', 'sound_20Hz', 'sound_25Hz']].mean(axis=1)
    lf_jump = lf.diff().abs()
    calm_noship = (hdf['WSPD'] < 5.0) & (hdf['ship_minutes'] == 0)
    calm_lf_surge = calm_noship & (lf_jump > 10.0) & (lf > 90.0)
    calm_20k = (hdf['WSPD'] < 5.0) & (hdf['sound_20000Hz'] > 95.0)

    dep_rows = []
    for dep, grp in hdf.groupby('deployment', sort=False):
        idx = grp.index
        dep_rows.append({
            'deployment': dep,
            'quality_flag': grp['quality_flag'].iloc[0],
            'recorder_serial': str(grp['recorder_serial'].iloc[0]),
            'hours': len(grp),
            'band_20hz_std': round(float(grp['sound_20Hz'].std()), 2),
            'band_1600hz_mean': round(float(grp['sound_1600Hz'].mean()), 2),
            'calm_noship_lf_surges_gt10db': int(calm_lf_surge.loc[idx].sum()),
            'c400_gt_4db_hours': int((grp['c400'] > 4.0).sum()),
            'c400_gt_5db_hours': int((grp['c400'] > 5.0).sum()),
            'calm_20khz_gt95_hours': int(calm_20k.loc[idx].sum()),
            'calm_20khz_with_ship': int((calm_20k.loc[idx] & (grp['ship_minutes'] > 0)).sum()),
        })
    df_q3 = pd.DataFrame(dep_rows)
    df_q3.to_csv(OUT_DIR / 'followup_q3_sensor_vs_nature.csv', index=False)

    print('=== Q1 CROSS-SITE ===')
    print(pd.DataFrame([q1_summary]).to_string(index=False))
    print('\n=== Q2 VERIFIED OUTLIERS ===')
    print(df_q2.to_string(index=False))
    print('\n=== Q3 SENSOR VS NATURE BY DEPLOYMENT ===')
    print(df_q3.to_string(index=False))


if __name__ == '__main__':
    run()
