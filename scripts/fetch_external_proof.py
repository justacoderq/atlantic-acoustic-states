"""Minimal network fetch script for cross-site (SB02/SB03) ERDDAP tables and
two verified 'Good' raw FLAC files (2019-02-04 on SB01_02 and 2021-03-10 on SB01_14).

Run with network enabled: python -m scripts.fetch_external_proof
"""
from __future__ import annotations

import json
import urllib.request
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results' / 'wow_discoveries' / 'external_proof'

ERDDAP_BASE = 'https://coastwatch.pfeg.noaa.gov/erddap/griddap'
ERDDAP_TABLES = 'https://coastwatch.pfeg.noaa.gov/erddap/tabledap'

# Check SB02 and SB03 deployments overlapping SB01 summer ship shift (dep 10, 12, 16)
# and top 400 Hz spike dates (e.g. dep 05, 06, 12, 14)
TARGETS_GRIDS = [
    'noaaSanctSound_SB02_10_TOL_1h',
    'noaaSanctSound_SB02_14_TOL_1h',
    'noaaSanctSound_SB02_16_TOL_1h',
    'noaaSanctSound_SB03_10_TOL_1h',
    'noaaSanctSound_SB03_12_TOL_1h',
    'noaaSanctSound_SB03_14_TOL_1h',
    'noaaSanctSound_SB03_16_TOL_1h',
]

TARGETS_SHIPS = [
    'noaaSanctSound_SB02_10_ships',
    'noaaSanctSound_SB02_12_ships',
    'noaaSanctSound_SB02_16_ships',
    'noaaSanctSound_SB03_10_ships',
    'noaaSanctSound_SB03_12_ships',
    'noaaSanctSound_SB03_16_ships',
]


def download_file(url: str, dest: Path, timeout: int = 120) -> bool:
    import time
    if dest.exists() and dest.stat().st_size > 0:
        print(f'[skip] {dest.name} already exists ({dest.stat().st_size} bytes)')
        return True
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'atlantic-acoustic-states-research'})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
            dest.write_bytes(data)
            print(f'[ok] {dest.name}: {len(data):,} bytes')
            time.sleep(2.0)
            return True
        except Exception as e:
            if '429' in str(e) and attempt < 2:
                time.sleep(5.0 * (attempt + 1))
                continue
            print(f'[warn] Failed {url}: {e}')
            time.sleep(1.5)
            return False
    return False


def find_and_fetch_gcs_flac(prefix: str, target_ymd_hms: str, out_dir: Path) -> None:
    """List GCS objects under prefix and fetch the single FLAC file covering target_ymd_hms (YYYYMMDDTHHMMSS)."""
    import re
    list_url = (
        'https://storage.googleapis.com/storage/v1/b/noaa-passive-bioacoustic/o'
        f'?prefix={urllib.parse.quote(prefix)}&maxResults=1000'
    )
    try:
        with urllib.request.urlopen(list_url, timeout=30) as resp:
            payload = json.loads(resp.read().decode('utf-8'))
    except Exception as e:
        print(f'[warn] GCS list failed for {prefix}: {e}')
        return
    items = payload.get('items', [])
    flacs = [it for it in items if it['name'].endswith('.flac')]
    print(f'[gcs] {prefix}: {len(flacs)} flac objects found')
    # Extract timestamps (YYYYMMDDTHHMMSS or YYMMDDHHMMSS) and pick latest <= target
    candidates = []
    for it in flacs:
        name = Path(it['name']).name
        m1 = re.search(r'(\d{8}T\d{6})', name)
        m2 = re.search(r'_(\d{12})\.', name)
        if m1:
            ts = m1.group(1)
        elif m2:
            raw = m2.group(1)
            ts = f'20{raw[:6]}T{raw[6:]}'
        else:
            continue
        if ts <= target_ymd_hms:
            candidates.append((ts, it))
    if not candidates:
        print(f'[warn] No FLAC <= {target_ymd_hms} under {prefix}')
        return
    ts_best, best = sorted(candidates, key=lambda x: x[0])[-1]
    name = Path(best['name']).name
    media_url = f"https://storage.googleapis.com/noaa-passive-bioacoustic/{best['name']}"
    print(f'  -> Best match ({ts_best} <= {target_ymd_hms}): {name} ({int(best.get("size", 0))/1e6:.1f} MB)')
    download_file(media_url, out_dir / name, timeout=300)


def discover_audio_prefix(dep: str) -> str | None:
    """Find the GCS path for a SanctSound deployment (e.g. sb01_02) under sanctsound/audio/."""
    for base in ['sanctsound/audio/sb01/', 'sanctsound/sb01/', 'sanctsound/']:
        url = f'https://storage.googleapis.com/storage/v1/b/noaa-passive-bioacoustic/o?prefix={urllib.parse.quote(base)}&delimiter=/&maxResults=100'
        try:
            with urllib.request.urlopen(url, timeout=20) as resp:
                pl = json.loads(resp.read().decode('utf-8'))
            print(f'[gcs prefixes under {base}]:', pl.get('prefixes', [])[:12])
            for p in pl.get('prefixes', []):
                if dep.lower() in p.lower():
                    return p
        except Exception as e:
            print(f'[warn] prefix probe {base}: {e}')
    return None


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for ds in TARGETS_GRIDS:
        url_full = f'{ERDDAP_BASE}/{ds}.csv?sound_pressure_levels'
        download_file(url_full, OUT / f'{ds}.csv', timeout=120)

    for ds in TARGETS_SHIPS:
        url_sh = f'{ERDDAP_TABLES}/{ds}.csv'
        download_file(url_sh, OUT / f'{ds}.csv', timeout=120)

    p02 = discover_audio_prefix('sb01_02') or 'sanctsound/audio/sb01/sb01_02/'
    p14 = discover_audio_prefix('sb01_14') or 'sanctsound/audio/sb01/sb01_14/'
    # Note: NOAA GCS audio objects sometimes sit in a subdir like audio/
    for p, target in [(p02, '20190204T220000'), (p14, '20210310T090000')]:
        find_and_fetch_gcs_flac(p, target, OUT)
        if not any(OUT.glob(f'*{target[:6]}*.flac')):
            find_and_fetch_gcs_flac(p.rstrip('/') + '/audio/', target, OUT)


if __name__ == '__main__':
    main()
