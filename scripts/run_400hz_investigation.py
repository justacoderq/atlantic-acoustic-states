"""Investigate the strongest 400 Hz-band contrast hours in the original audio.

Prachi found that the days with the strongest hourly 400 Hz-band contrast
(400 Hz band minus the mean of the 315 and 500 Hz bands, in ``all.csv``) were
all recorded by SoundTrap 67678214 at SB01. This script asks, with the raw
audio, what those hours actually contain:

1. What sound makes the contrast: its exact frequency, whether it is a steady
   tone, and whether it has companion lines (e.g. near 800 Hz)?
2. Was the same sound recorded at the same time by a different recorder at a
   second site, SB02 (about 25 km east)? A sound in the ocean should be heard
   at both sites, with a delay, if it is loud enough. A sound produced only in
   or at one recorder should not.
3. Do the 67678214 events resemble each other, and do they resemble the
   strongest-contrast hours from other recorders?

We do not identify the source of any sound.

    python -m scripts.run_400hz_investigation --download
"""
from __future__ import annotations

import argparse
import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import soundfile as sf
from scipy.ndimage import median_filter
from scipy.signal import spectrogram

from scripts.run_audio_samples import BUCKET, DATASET_DOI, LISTING_URL, PUBLIC_URL, download, list_objects, md5_base64
from src.data_loading import load_acoustic_spectrum

ROOT = Path(__file__).resolve().parents[1]
RATE = 48_000
MAX_HZ = 2_000  # keep 1 Hz bins up to here
CONTRAST_BANDS = {"315": 315.0, "400": 400.0, "500": 500.0}
TONE_DB = 6.0  # a second counts as "tone present" when 400 Hz exceeds its neighbours by this much
SB01_SB02_KM = 25.0


@dataclass(frozen=True)
class Event:
    key: str
    hour_utc: str  # start of the hour
    sb01_deployment: str
    sb02_deployment: str
    group: str  # "67678214" or "other recorder"


EVENTS = [
    Event("E1_2020-10-02", "2020-10-02T21:00", "12", "12", "67678214"),
    Event("E2_2021-03-10", "2021-03-10T09:00", "14", "14", "67678214"),
    Event("E3_2019-09-03", "2019-09-03T02:00", "05", "05", "67678214"),
    Event("E4_2020-03-09", "2020-03-09T13:00", "08", "08", "67678214"),
    Event("C1_2019-10-18", "2019-10-18T08:00", "06", "06", "other recorder"),
    Event("C2_2019-07-18", "2019-07-18T02:00", "04", "04", "other recorder"),
    Event("C3_2020-01-26", "2020-01-26T07:00", "07", "07", "other recorder"),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="400 Hz contrast investigation in the raw audio.")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "data" / "raw" / "audio")
    parser.add_argument("--clips-dir", type=Path, default=ROOT / "data" / "audio_samples" / "clips_400hz")
    parser.add_argument("--results-dir", type=Path, default=ROOT / "results" / "audio_400hz")
    return parser.parse_args()


# --------------------------------------------------------------------------- files
def file_start(name: str) -> pd.Timestamp:
    """Parse both SanctSound filename styles: ..._YYMMDDhhmmss.flac and ..._YYYYMMDDThhmmssZ_*.flac."""
    short = re.search(r"_(\d{12})\.flac$", name)
    if short:
        s = short.group(1)
        return pd.Timestamp(f"20{s[:6]}T{s[6:]}", tz="UTC")
    return pd.Timestamp(re.search(r"_(\d{8}T\d{6})Z", name).group(1), tz="UTC")


def serial(name: str) -> str:
    return re.match(r"SanctSound_SB0\d_\d+_(\d+)_", Path(name).name).group(1)


def deployment_files(site: str, deployment: str, cache: Path) -> pd.DataFrame:
    """All audio files of one deployment with start, (next file's) start as end, size and md5."""
    cache.parent.mkdir(parents=True, exist_ok=True)
    if not cache.exists():
        items = list_objects(f"sanctsound/audio/{site}/sanctsound_{site}_{deployment}/audio/")
        cache.write_text(json.dumps([{k: i[k] for k in ("name", "size", "md5Hash")} for i in items]))
    items = json.loads(cache.read_text())
    frame = pd.DataFrame(items)
    frame["file"] = frame["name"].map(lambda n: Path(n).name)
    frame["start"] = frame["file"].map(file_start)
    frame = frame.sort_values("start").reset_index(drop=True)
    frame["size"] = frame["size"].astype(int)
    return frame


def files_for_hour(files: pd.DataFrame, hour: pd.Timestamp, raw_dir: Path) -> pd.DataFrame:
    """Files overlapping [hour, hour+1h), using each file's true duration from its header."""
    end = hour + pd.Timedelta(hours=1)
    candidates = files[(files["start"] < end) & (files["start"] > hour - pd.Timedelta(hours=6))]
    rows = []
    for _, row in candidates.iterrows():
        local = raw_dir / row["file"]
        if not local.exists():
            continue
        info = sf.info(local)
        file_end = row["start"] + pd.Timedelta(seconds=info.frames / info.samplerate)
        if file_end > hour:
            rows.append({**row.to_dict(), "end": file_end, "local": local})
    return pd.DataFrame(rows)


def fetch_needed(files: pd.DataFrame, hour: pd.Timestamp, raw_dir: Path) -> None:
    """Download the file starting at or before the hour and any file starting inside it."""
    end = hour + pd.Timedelta(hours=1)
    before = files[files["start"] <= hour].tail(1)
    inside = files[(files["start"] > hour) & (files["start"] < end)]
    for _, row in pd.concat([before, inside]).iterrows():
        local = raw_dir / row["file"]
        if not local.exists():
            download(row["name"], local)
        if md5_base64(local) != row["md5Hash"]:
            raise ValueError(f"checksum mismatch: {local}")


def read_hour(parts: pd.DataFrame, hour: pd.Timestamp) -> tuple[np.ndarray, list[dict]]:
    """One hour of samples (float32 full-scale), NaN where no file covers the time."""
    out = np.full(3600 * RATE, np.nan, dtype=np.float32)
    used = []
    for _, part in parts.iterrows():
        start = max(hour, part["start"])
        stop = min(hour + pd.Timedelta(hours=1), part["end"])
        if stop <= start:
            continue
        offset = int(round((start - part["start"]).total_seconds() * RATE))
        frames = int(round((stop - start).total_seconds() * RATE))
        data, rate = sf.read(part["local"], start=offset, frames=frames, dtype="float32")
        assert rate == RATE
        at = int(round((start - hour).total_seconds() * RATE))
        out[at:at + len(data)] = data
        used.append({"file": part["file"], "covers_from": start, "covers_to": stop, "file_start": part["start"],
                     "file_end": part["end"], "serial": serial(part["file"]), "source_url": f"{PUBLIC_URL}/{part['name']}",
                     "size_bytes": part["size"], "md5_base64": part["md5Hash"]})
    return out, used


# --------------------------------------------------------------------------- analysis
def second_spectra(samples: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """1-second, 1 Hz-resolution power spectra (full-scale^2 / Hz) up to MAX_HZ; NaN rows where audio is missing."""
    seconds = len(samples) // RATE
    blocks = samples[: seconds * RATE].reshape(seconds, RATE)
    missing = np.isnan(blocks).any(axis=1)
    freqs, _, sxx = spectrogram(np.nan_to_num(blocks.ravel()), fs=RATE, window="hann", nperseg=RATE, noverlap=0,
                                scaling="density", mode="psd")
    keep = freqs <= MAX_HZ
    psd = sxx[keep].T[:seconds]
    psd[missing] = np.nan
    return freqs[keep], psd


def band_level(freqs: np.ndarray, psd: np.ndarray, centre: float) -> np.ndarray:
    lo, hi = centre * 2 ** (-1 / 6), centre * 2 ** (1 / 6)
    band = (freqs >= lo) & (freqs < hi)
    return 10 * np.log10(psd[:, band].sum(axis=1))


def analyse(freqs: np.ndarray, psd: np.ndarray) -> dict:
    levels = {name: band_level(freqs, psd, centre) for name, centre in CONTRAST_BANDS.items()}
    contrast = levels["400"] - (levels["315"] + levels["500"]) / 2  # per second
    # Hourly value the same way as all.csv: median of one-minute levels per band.
    minute = {n: 10 * np.log10(np.nanmean((10 ** (v / 10)).reshape(60, 60), axis=1)) for n, v in levels.items()}
    hourly = {n: np.nanmedian(v) for n, v in minute.items()}
    hourly_contrast = hourly["400"] - (hourly["315"] + hourly["500"]) / 2
    tone = contrast > TONE_DB  # seconds where the 400 Hz band stands clearly above its neighbours
    result = {
        "hourly_contrast_db": hourly_contrast,
        "median_second_contrast_db": float(np.nanmedian(contrast)),
        "tone_seconds": int(tone.sum()),
        "max_second_contrast_db": float(np.nanmax(contrast)),
        "missing_seconds": int(np.isnan(contrast).sum()),
    }
    # Line spectrum: hour-mean spectrum relative to a 31 Hz running median, so steady tones
    # stand out as peaks whatever the broadband background.
    mean_psd = np.nanmean(psd, axis=0)
    line = 10 * np.log10(mean_psd / median_filter(mean_psd, size=31, mode="nearest"))
    window = (freqs >= 300) & (freqs <= 520)
    peak = float(freqs[window][np.argmax(line[window])])
    result.update({"tone_peak_hz": peak, "tone_peak_prominence_db": float(line[window].max())})
    near = (freqs >= 2 * peak - 3) & (freqs <= 2 * peak + 3)
    result["prominence_at_2x_peak_db"] = float(line[near].max())
    result["_line_spectrum"] = line
    result["_contrast"] = contrast
    result["_tone"] = tone
    return result


def lagged_correlation(a: np.ndarray, b: np.ndarray, max_lag: int = 20) -> tuple[float, int]:
    """Highest Pearson correlation of two per-second series over lags of +/- max_lag seconds (b relative to a)."""
    best, best_lag = -1.0, 0
    for lag in range(-max_lag, max_lag + 1):
        x, y = (a[max(0, -lag): len(a) - max(0, lag)], b[max(0, lag): len(b) - max(0, -lag)])
        ok = ~np.isnan(x) & ~np.isnan(y)
        if ok.sum() > 600:
            r = np.corrcoef(x[ok], y[ok])[0, 1]
            if r > best:
                best, best_lag = r, lag
    return best, best_lag


# --------------------------------------------------------------------------- figures
def plot_event(event: Event, spectra: dict, analyses: dict, output: Path) -> None:
    fig, axes = plt.subplots(3, 1, figsize=(12, 8.5), sharex=True, gridspec_kw={"height_ratios": [3, 3, 2]})
    hour = pd.Timestamp(event.hour_utc, tz="UTC")
    band = None
    for axis, site in zip(axes[:2], ("SB01", "SB02")):
        if site not in spectra:
            axis.set_visible(False)
            continue
        freqs, psd = spectra[site]
        band = (freqs >= 150) & (freqs <= 1200)
        step = 5  # display at 5 s resolution; analysis uses 1 s
        coarse = np.nanmean(psd[: psd.shape[0] // step * step, band].reshape(-1, step, band.sum()), axis=1)
        db = 10 * np.log10(coarse.T)
        lo, hi = np.nanpercentile(db, [2, 99.5])
        image = axis.pcolormesh(np.arange(coarse.shape[0]) * step / 60, freqs[band], db, vmin=lo, vmax=hi, cmap="magma",
                                shading="auto", rasterized=True)
        for centre in (315, 400, 500):
            axis.axhline(centre, color="white", lw=0.4, ls=":")
        a = analyses[site]
        axis.set(ylabel="Hz", title=f"{site} (recorder {a['serial']}): hourly contrast {a['hourly_contrast_db']:.1f} dB, "
                 f"tone peak {a['tone_peak_hz']:.0f} Hz")
        fig.colorbar(image, cax=axis.inset_axes([1.01, 0, 0.012, 1]), label="dB re full scale")
    for site, color in (("SB01", "#d62728"), ("SB02", "#1f77b4")):
        if site in analyses:
            axes[2].plot(np.arange(3600) / 60, analyses[site]["_contrast"], lw=0.5, color=color, label=site)
    axes[2].set(xlabel=f"Minutes after {hour:%Y-%m-%d %H:%M} UTC", ylabel="400 Hz contrast (dB)")
    axes[2].legend(fontsize=8, loc="upper right")
    axes[2].set_xlim(0, 60)
    fig.suptitle(f"{event.key}: same hour at SB01 and SB02 (dotted lines: 315 / 400 / 500 Hz band centres)")
    fig.subplots_adjust(left=0.07, right=0.9, top=0.92, bottom=0.07, hspace=0.3)
    fig.savefig(output, dpi=120)
    plt.close(fig)


def plot_fingerprints(lines: dict, freqs: np.ndarray, summary: pd.DataFrame, output: Path) -> None:
    """Line spectra (tonal prominence) of every event at both sites, offset vertically."""
    keys = list(dict.fromkeys(k for k, _ in lines))
    fig, axes = plt.subplots(1, 2, figsize=(12, 0.9 * len(keys) + 2), sharey=True)
    window = (freqs >= 250) & (freqs <= 1000)
    for axis, site in zip(axes, ("SB01", "SB02")):
        for offset, key in enumerate(keys):
            if (key, site) not in lines:
                continue
            row = summary.query("key == @key and site == @site").iloc[0]
            color = "#d62728" if row["recorder_serial"] == "67678214" else "#555555"
            axis.plot(freqs[window], lines[(key, site)][window] + 12 * offset, color=color, lw=0.7)
            axis.text(1005, 12 * offset, f"{key.split('_')[0]} ({row['recorder_serial']})", fontsize=7, va="bottom")
        for centre in (315, 400, 500, 800):
            axis.axvline(centre, color="#cccccc", lw=0.6, ls=":", zorder=0)
        axis.set(xlabel="Frequency (Hz)", title=f"{site}: tonal lines in the hour (red = recorder 67678214)", xlim=(250, 1090))
    axes[0].set(ylabel="Peak above local background (dB), offset per event", yticks=[])
    fig.tight_layout()
    fig.savefig(output, dpi=150)
    plt.close(fig)


# --------------------------------------------------------------------------- main
def main() -> None:
    args = parse_args()
    out = args.results_dir
    (out / "figures").mkdir(parents=True, exist_ok=True)
    args.clips_dir.mkdir(parents=True, exist_ok=True)
    listing_cache = out / "listings"
    accessed = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    dataset = load_acoustic_spectrum(ROOT / "Data Mining Project" / "all.csv")
    product = dataset.spectrum.set_axis([f"{f:g}" for f in dataset.frequencies], axis=1)
    product.index = pd.to_datetime(dataset.observations["time"], utc=True)
    product_contrast = product["400"] - (product["315"] + product["500"]) / 2

    rows, sources, excess_spectra, clip_rows = [], [], {}, []
    shared_freqs = None
    for event in EVENTS:
        hour = pd.Timestamp(event.hour_utc, tz="UTC")
        spectra, analyses, audio = {}, {}, {}
        for site, deployment in (("SB01", event.sb01_deployment), ("SB02", event.sb02_deployment)):
            files = deployment_files(site.lower(), deployment, listing_cache / f"{site}_{deployment}.json")
            if args.download:
                fetch_needed(files, hour, args.raw_dir)
            parts = files_for_hour(files, hour, args.raw_dir)
            if parts.empty:
                print(f"{event.key} {site}: no local audio; run with --download")
                continue
            samples, used = read_hour(parts, hour)
            audio[site] = samples
            for item in used:
                sources.append({"event": event.key, "site": site, "deployment": f"{site}_{deployment}",
                                "hour_utc": hour, **item, "dataset_doi": DATASET_DOI, "accessed_utc": accessed})
            freqs, psd = second_spectra(samples)
            shared_freqs = freqs
            result = analyse(freqs, psd)
            result["serial"] = used[0]["serial"]
            spectra[site], analyses[site] = (freqs, psd), result
            excess_spectra[(event.key, site)] = result["_line_spectrum"]
            rows.append({
                "key": event.key, "group": event.group, "site": site, "deployment": f"{site}_{deployment}",
                "recorder_serial": result["serial"], "hour_utc": hour, "files_spanned": len(used),
                "all_csv_contrast_db": product_contrast.get(hour, np.nan) if site == "SB01" else np.nan,
                **{k: v for k, v in result.items() if not k.startswith("_") and k != "serial"},
            })
        if {"SB01", "SB02"} <= analyses.keys():
            r, lag = lagged_correlation(analyses["SB01"]["_contrast"], analyses["SB02"]["_contrast"])
            both = analyses["SB01"]["_tone"] & analyses["SB02"]["_tone"]
            for row in rows[-2:]:
                row.update({"sb01_sb02_contrast_corr": r, "best_lag_within_20s": lag,
                            "tone_seconds_at_both_sites": int(both.sum())})
            # 60 s clips at both sites around SB01's strongest contrast second.
            peak_second = int(np.nanargmax(analyses["SB01"]["_contrast"]))
            start_second = int(np.clip(peak_second - 30, 0, 3600 - 60))
            for site in ("SB01", "SB02"):
                clip = audio[site][start_second * RATE:(start_second + 60) * RATE]
                if np.isnan(clip).any():
                    continue
                clip_start = hour + pd.Timedelta(seconds=start_second)
                name = f"{event.key}_{site}_{clip_start:%Y%m%dT%H%M%S}Z_60s.flac"
                sf.write(args.clips_dir / name, clip, RATE, subtype="PCM_16", format="FLAC")
                clip_rows.append({"event": event.key, "site": site, "clip": f"data/audio_samples/clips_400hz/{name}",
                                  "clip_start_utc": clip_start, "seconds": 60,
                                  "note": "centred on SB01's strongest 400 Hz contrast second; SB02 is the same 60 s"})
        plot_event(event, spectra, analyses, out / "figures" / f"{event.key}_SB01_vs_SB02.png")

    summary = pd.DataFrame(rows)
    summary.to_csv(out / "event_summary.csv", index=False)
    pd.DataFrame(sources).to_csv(out / "source_files.csv", index=False)
    pd.DataFrame(clip_rows).to_csv(out / "clips.csv", index=False)
    if excess_spectra:
        pd.DataFrame({f"{k}_{site}": v for (k, site), v in excess_spectra.items()}, index=shared_freqs).rename_axis(
            "frequency_hz").to_csv(out / "line_spectra.csv")
        plot_fingerprints(excess_spectra, shared_freqs, summary, out / "figures" / "line_spectra.png")

    pd.set_option("display.width", 250)
    cols = ["key", "site", "recorder_serial", "files_spanned", "all_csv_contrast_db", "hourly_contrast_db", "tone_seconds",
            "tone_peak_hz", "tone_peak_prominence_db", "prominence_at_2x_peak_db", "sb01_sb02_contrast_corr",
            "tone_seconds_at_both_sites"]
    print(summary[[c for c in cols if c in summary]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
