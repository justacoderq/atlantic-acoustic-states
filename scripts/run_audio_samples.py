"""Targeted original-audio and quality-record check for selected example days.

What this does, and why:

1. **Records provenance.** For each selected NOAA SanctSound recording it writes
   the source link, access date, deployment, recorder serial, UTC start/end,
   size and checksum to ``data/audio_samples/MANIFEST.csv``, so anyone can
   fetch the exact same file.
2. **Records quality and calibration.** It copies the per-deployment metadata
   (quality flags, gaps, gain setting) and recorder calibration sheets, and
   summarizes quality and recorder serial for all 18 SB01 deployments.
3. **Checks our processed data against the raw audio.** It recomputes hourly
   one-third-octave band levels directly from the audio using the recorder's
   calibration and compares them with ``all.csv``. If they agree, the patterns
   we mine (motifs, unusual days) are present in what the recorder heard and
   are not an artefact of the downloaded product.
4. **Makes short listening clips and spectrograms** for the example days.

Full recordings are about 4 hours and 200-400 MB each, too large for GitHub,
so they are downloaded to ``data/raw/audio/`` (git-ignored) and only short
clips are committed. Run with ``--download`` the first time:

    python -m scripts.run_audio_samples --download
"""
from __future__ import annotations

import argparse
import hashlib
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
from scipy.signal import welch

from src.data_loading import load_acoustic_spectrum

ROOT = Path(__file__).resolve().parents[1]
BUCKET = "noaa-passive-bioacoustic"
PREFIX = "sanctsound/audio/sb01"
PUBLIC_URL = f"https://storage.googleapis.com/{BUCKET}"
LISTING_URL = f"https://storage.googleapis.com/storage/v1/b/{BUCKET}/o"
DATASET_DOI = "https://doi.org/10.25921/saca-sp25"  # SanctSound Raw Passive Acoustic Data
# End-to-end (full-scale) calibration for SoundTrap 300 STD in high gain, from the
# NOAA calibration sheets for recorders 1677758490 and 67678214 (both 171.8 dB re 1 uPa).
# Every selected deployment's metadata says "recorded with High Gain".
FULL_SCALE_DB = {"1677758490": 171.8, "67678214": 171.8}
SECONDS_PER_BLOCK = 60


@dataclass(frozen=True)
class Selection:
    example: str
    date: str
    deployment: str  # e.g. "06"
    file: str
    reason: str
    clips: tuple[tuple[str, str], ...]  # (UTC start "HH:MM:SS", label); "auto-*" picked from the audio


SELECTIONS = [
    Selection(
        "P1-a", "2019-11-29", "06", "SanctSound_SB01_06_1677758490_191129133338.flac",
        "Closest shape-only motif pair (with 2021-11-27); file covers the shared hour-16 UTC dip.",
        (("14:30:00", "before dip"), ("16:30:00", "in dip")),
    ),
    Selection(
        "P1-b", "2021-11-27", "18", "SanctSound_SB01_18_67678214_211127141121.flac",
        "Closest shape-only motif pair (with 2019-11-29); file covers the shared hour-16 UTC dip.",
        (("14:30:00", "before dip"), ("16:30:00", "in dip")),
    ),
    Selection(
        "U1-early", "2020-10-02", "12", "SanctSound_SB01_12_67678214_201002012215.flac",
        "Most isolated day under shape distance; covers low-frequency bursts around hours 1-3 UTC.",
        (("auto-burst", "strongest <40 Hz minute, hours 1-3"), ("auto-quiet", "quietest minute in file")),
    ),
    Selection(
        "U1-late", "2020-10-02", "12", "SanctSound_SB01_12_67678214_201002052215.flac",
        "Most isolated day under shape distance; covers low-frequency bursts around hours 7-8 UTC.",
        (("auto-burst", "strongest <40 Hz minute, hours 7-8"),),
    ),
]
BURST_HOURS = {"U1-early": (1, 3), "U1-late": (7, 8)}
CLIP_SECONDS = 60


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Targeted SanctSound audio and quality-record check.")
    parser.add_argument("--download", action="store_true", help="download missing audio and metadata from NOAA")
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "data" / "raw" / "audio")
    parser.add_argument("--samples-dir", type=Path, default=ROOT / "data" / "audio_samples")
    parser.add_argument("--results-dir", type=Path, default=ROOT / "results" / "audio_samples")
    return parser.parse_args()


# --------------------------------------------------------------------------- download / provenance
def object_info(name: str) -> dict:
    with urllib.request.urlopen(f"{LISTING_URL}/{urllib.parse.quote(name, safe='')}") as response:
        return json.load(response)


def list_objects(prefix: str, max_results: int | None = None) -> list[dict]:
    items, token = [], None
    while True:
        query = {"prefix": prefix}
        if max_results:
            query["maxResults"] = str(max_results)
        if token:
            query["pageToken"] = token
        with urllib.request.urlopen(f"{LISTING_URL}?{urllib.parse.urlencode(query)}") as response:
            page = json.load(response)
        items += page.get("items", [])
        token = page.get("nextPageToken")
        if not token or (max_results and len(items) >= max_results):
            return items


def md5_base64(path: Path) -> str:
    import base64

    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 22), b""):
            digest.update(chunk)
    return base64.b64encode(digest.digest()).decode()


def download(name: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    urllib.request.urlretrieve(f"{PUBLIC_URL}/{name}", partial)
    partial.replace(target)


def file_start(file: str) -> pd.Timestamp:
    stamp = re.search(r"_(\d{12})\.flac$", file).group(1)
    return pd.Timestamp(f"20{stamp[:6]}T{stamp[6:]}", tz="UTC")


def recorder_serial(file: str) -> str:
    return re.match(r"SanctSound_SB01_\d+_(\d+)_", file).group(1)


def fetch_metadata(samples_dir: Path) -> None:
    """Copy metadata for all 18 deployments and calibration sheets for the selected ones."""
    for number in range(1, 19):
        deployment = f"{number:02d}"
        base = f"{PREFIX}/sanctsound_sb01_{deployment}"
        for item in list_objects(f"{base}/metadata/"):
            download(item["name"], samples_dir / "metadata" / Path(item["name"]).name)
        if deployment in {s.deployment for s in SELECTIONS}:
            for item in list_objects(f"{base}/ancillary/"):
                target = samples_dir / "calibration" / f"SB01_{deployment}_{Path(item['name']).name}"
                download(item["name"], target)


def deployment_quality(samples_dir: Path, download_listing: bool) -> pd.DataFrame:
    """One row per SB01 deployment: recorder serial, gain note and NOAA quality flags."""
    cache = samples_dir / "deployment_first_files.json"
    if download_listing:
        first = {}
        for number in range(1, 19):
            items = list_objects(f"{PREFIX}/sanctsound_sb01_{number:02d}/audio/", max_results=1)
            first[f"{number:02d}"] = Path(items[0]["name"]).name
        cache.write_text(json.dumps(first, indent=1))
    first = json.loads(cache.read_text())
    rows = []
    for deployment, first_file in sorted(first.items()):
        meta = json.loads((samples_dir / "metadata" / f"SanctSound_SB01_{deployment}.json").read_text())
        flags = meta.get("QUALITY_DETAILS", {}).get("quality_details") or []
        if flags:
            quality = "; ".join(f["quality"] for f in flags)
            details = "; ".join(f.get("comments", "") for f in flags if f.get("comments"))
        else:
            legacy = meta.get("DATA_QUALITY", {}).values()
            quality = "; ".join(v["Quality"] for v in legacy)
            details = "; ".join(v.get("Details", "") for v in legacy if v.get("Details"))
        rows.append(
            {
                "deployment": f"SB01_{deployment}",
                "recorder_serial": re.match(r"SanctSound_SB01_\d+_(\d+)_", first_file).group(1),
                "quality_flag": quality,
                "quality_details": " ".join(details.split()),
                "data_comment": meta.get("DATA_COMMENT", ""),
                "metadata_file": f"data/audio_samples/metadata/SanctSound_SB01_{deployment}.json",
            }
        )
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- audio analysis
def band_edges(centres: np.ndarray) -> np.ndarray:
    return np.stack([centres * 2 ** (-1 / 6), centres * 2 ** (1 / 6)], axis=1)


def minute_band_levels(path: Path, centres: np.ndarray, full_scale_db: float) -> pd.DataFrame:
    """Calibrated one-third-octave levels (dB re 1 uPa) for each 60 s block of a file."""
    info = sf.info(path)
    rate = info.samplerate
    edges = band_edges(centres)
    start = file_start(path.name)
    rows = []
    for index, block in enumerate(sf.blocks(path, blocksize=rate * SECONDS_PER_BLOCK, dtype="float32")):
        if len(block) < rate * SECONDS_PER_BLOCK // 2:
            continue
        freqs, psd = welch(block, fs=rate, nperseg=rate, noverlap=rate // 2)  # 1 Hz bins, full-scale^2 / Hz
        df = freqs[1] - freqs[0]
        power = np.array([psd[(freqs >= lo) & (freqs < hi)].sum() * df for lo, hi in edges])
        rows.append([start + pd.Timedelta(minutes=index), *(10 * np.log10(power) + full_scale_db)])
    return pd.DataFrame(rows, columns=["minute_start", *[f"{c:g}" for c in centres]])


def hourly_from_minutes(minutes: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Median and energy-average of the one-minute levels in each full UTC hour (>=55 minutes).

    The SanctSound hourly levels in ``all.csv`` match the median (checked empirically, see
    docs/AUDIO_SAMPLES.md). The energy average is louder when an hour contains short loud
    events, so (energy average - median) measures transient sound the median hides.
    """
    bands = list(minutes.columns[1:])
    data = minutes.assign(hour=minutes["minute_start"].dt.floor("h"))
    counts = data.groupby("hour").size()
    keep = counts[counts >= 55].index
    median = data.groupby("hour")[bands].median().loc[keep]
    energy = data.groupby("hour")[bands].agg(lambda x: 10 * np.log10(np.mean(10 ** (x / 10)))).loc[keep]
    return median, energy


def pick_clip_times(selection: Selection, minutes: pd.DataFrame) -> list[tuple[pd.Timestamp, str]]:
    day = pd.Timestamp(selection.date, tz="UTC")
    bands = minutes.columns[1:]
    low = [b for b in bands if float(b) < 40]
    low_level = 10 * np.log10((10 ** (minutes[low] / 10)).sum(axis=1))
    broadband = 10 * np.log10((10 ** (minutes[list(bands)] / 10)).sum(axis=1))
    chosen = []
    for when, label in selection.clips:
        if when == "auto-burst":
            first, last = BURST_HOURS[selection.example]
            hours = minutes["minute_start"].dt.hour
            window = (minutes["minute_start"].dt.floor("D") == day) & hours.between(first, last)
            chosen.append((minutes.loc[low_level[window].idxmax(), "minute_start"], label))
        elif when == "auto-quiet":
            chosen.append((minutes.loc[broadband.idxmin(), "minute_start"], label))
        else:
            chosen.append((pd.Timestamp(f"{selection.date}T{when}", tz="UTC"), label))
    return chosen


def write_clip(path: Path, start: pd.Timestamp, target: Path) -> None:
    rate = sf.info(path).samplerate
    offset = int((start - file_start(path.name)).total_seconds() * rate)
    audio, _ = sf.read(path, start=offset, frames=CLIP_SECONDS * rate, dtype="int16")
    target.parent.mkdir(parents=True, exist_ok=True)
    sf.write(target, audio, rate, subtype="PCM_16", format="FLAC")


# --------------------------------------------------------------------------- figures
def plot_spectrograms(levels: dict[str, pd.DataFrame], clips: pd.DataFrame, output: Path) -> None:
    examples = list(levels)
    vmin = min(np.nanpercentile(levels[e].iloc[:, 1:].to_numpy(), 1) for e in examples)
    vmax = max(np.nanpercentile(levels[e].iloc[:, 1:].to_numpy(), 99) for e in examples)
    fig, axes = plt.subplots(len(examples), 1, figsize=(11, 2.6 * len(examples)), squeeze=False)
    for axis, example in zip(axes[:, 0], examples):
        frame = levels[example]
        centres = np.array([float(c) for c in frame.columns[1:]])
        image = axis.pcolormesh(frame["minute_start"], np.arange(len(centres)), frame.iloc[:, 1:].to_numpy().T,
                                vmin=vmin, vmax=vmax, cmap="viridis", shading="auto")
        ticks = np.arange(0, len(centres), 5)
        axis.set_yticks(ticks, [f"{centres[t]:g}" for t in ticks])
        for _, clip in clips.query("example == @example").iterrows():
            axis.axvline(clip["clip_start_utc"], color="white", lw=1, ls="--")
        selection = next(s for s in SELECTIONS if s.example == example)
        axis.set(ylabel="Band (Hz)", title=f"{example}: SB01_{selection.deployment}, {selection.date} (UTC)")
        fig.colorbar(image, ax=axis, label="dB re 1 µPa", pad=0.01)
    axes[-1, 0].set_xlabel("Time (UTC); dashed lines = committed listening clips")
    fig.tight_layout()
    fig.savefig(output, dpi=160)
    plt.close(fig)


def plot_comparison(comparison: pd.DataFrame, output: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    for example, part in comparison.groupby("example"):
        axes[0].scatter(part["product_db"], part["audio_db"], s=8, alpha=0.6, label=example)
    lims = [comparison[["product_db", "audio_db"]].min().min(), comparison[["product_db", "audio_db"]].max().max()]
    axes[0].plot(lims, lims, "--", color="grey", lw=0.8)
    axes[0].set(xlabel="all.csv level (dB)", ylabel="Raw audio, hourly median of 1-min levels (dB)", title="Every band and full hour")
    axes[0].legend(fontsize=7)
    by_band = comparison.groupby("band_hz")["difference_db"].median()
    axes[1].plot(by_band.index, by_band.values, marker="o")
    axes[1].axhline(0, color="grey", lw=0.8)
    axes[1].set(xscale="log", xlabel="Band centre (Hz)", ylabel="Median audio − all.csv (dB)", title="Offset by band")
    fig.tight_layout()
    fig.savefig(output, dpi=160)
    plt.close(fig)


# --------------------------------------------------------------------------- main
def main() -> None:
    args = parse_args()
    samples, results = args.samples_dir, args.results_dir
    (results / "figures").mkdir(parents=True, exist_ok=True)
    accessed = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if args.download:
        fetch_metadata(samples)

    manifest = []
    for selection in SELECTIONS:
        name = f"{PREFIX}/sanctsound_sb01_{selection.deployment}/audio/{selection.file}"
        local = args.raw_dir / selection.file
        if args.download and not local.exists():
            download(name, local)
        if not local.exists():
            raise FileNotFoundError(f"{local} missing; run with --download")
        remote = object_info(name) if args.download else {}
        checksum = md5_base64(local)
        if remote and remote["md5Hash"] != checksum:
            raise ValueError(f"Checksum mismatch for {selection.file}")
        info = sf.info(local)
        start = file_start(selection.file)
        manifest.append(
            {
                "example": selection.example,
                "example_date": selection.date,
                "deployment": f"SB01_{selection.deployment}",
                "recorder_serial": recorder_serial(selection.file),
                "file": selection.file,
                "recording_start_utc": start,
                "recording_end_utc": start + pd.Timedelta(seconds=info.frames / info.samplerate),
                "sample_rate_hz": info.samplerate,
                "bits": 16,
                "channels": info.channels,
                "size_bytes": local.stat().st_size,
                "md5_base64": checksum,
                "source_url": f"{PUBLIC_URL}/{name}",
                "gsutil_uri": f"gs://{BUCKET}/{name}",
                "dataset_doi": DATASET_DOI,
                "accessed_utc": accessed,
                "reason": selection.reason,
            }
        )
    manifest = pd.DataFrame(manifest)
    previous = samples / "MANIFEST.csv"
    if previous.exists() and not args.download:  # keep the original access date when only re-analysing
        manifest["accessed_utc"] = pd.read_csv(previous)["accessed_utc"].iloc[0]

    quality = deployment_quality(samples, args.download)
    selected_quality = quality.set_index("deployment")
    manifest["deployment_quality_flag"] = manifest["deployment"].map(selected_quality["quality_flag"])
    manifest["deployment_quality_details"] = manifest["deployment"].map(selected_quality["quality_details"])
    manifest["calibration_sheet"] = [
        next((f"data/audio_samples/calibration/{p.name}" for p in sorted((samples / "calibration").glob(f"SB01_{s.deployment}_*{recorder_serial(s.file)}.pdf"))), "")
        for s in SELECTIONS
    ]

    dataset = load_acoustic_spectrum(ROOT / "Data Mining Project" / "all.csv")
    centres = np.array(dataset.frequencies, dtype=float)
    product = dataset.spectrum.set_axis([f"{c:g}" for c in centres], axis=1)
    product.index = pd.to_datetime(dataset.observations["time"], utc=True)

    levels, comparison, clip_rows = {}, [], []
    for selection in SELECTIONS:
        local = args.raw_dir / selection.file
        minutes = minute_band_levels(local, centres, FULL_SCALE_DB[recorder_serial(selection.file)])
        levels[selection.example] = minutes
        median, energy = hourly_from_minutes(minutes)
        for hour, row in median.iterrows():
            if hour not in product.index:
                continue
            for band in median.columns:
                comparison.append({"example": selection.example, "hour_utc": hour, "band_hz": float(band),
                                   "audio_db": row[band], "audio_energy_mean_db": energy.loc[hour, band],
                                   "product_db": product.loc[hour, band]})
        for start, label in pick_clip_times(selection, minutes):
            clip = samples / "clips" / f"{selection.example}_SB01_{selection.deployment}_{start:%Y%m%dT%H%M%S}Z_{CLIP_SECONDS}s.flac"
            write_clip(local, start, clip)
            clip_rows.append({"example": selection.example, "clip": f"data/audio_samples/clips/{clip.name}",
                              "clip_start_utc": start, "seconds": CLIP_SECONDS, "label": label,
                              "source_file": selection.file, "size_bytes": clip.stat().st_size})
    comparison = pd.DataFrame(comparison)
    comparison["difference_db"] = comparison["audio_db"] - comparison["product_db"]
    comparison["energy_mean_minus_product_db"] = comparison["audio_energy_mean_db"] - comparison["product_db"]
    comparison["transient_excess_db"] = comparison["audio_energy_mean_db"] - comparison["audio_db"]
    clips = pd.DataFrame(clip_rows)

    summary = comparison.groupby("example").apply(
        lambda d: pd.Series({
            "hours": d["hour_utc"].nunique(),
            "band_hours": len(d),
            "median_difference_db": d["difference_db"].median(),
            "mean_abs_difference_db": d["difference_db"].abs().mean(),
            "pearson_r_all_cells": np.corrcoef(d["audio_db"], d["product_db"])[0, 1],
            "energy_mean_abs_difference_db": d["energy_mean_minus_product_db"].abs().mean(),
            "max_transient_excess_db": d["transient_excess_db"].max(),
        }), include_groups=False,
    ).reset_index()

    samples.mkdir(parents=True, exist_ok=True)
    manifest.to_csv(samples / "MANIFEST.csv", index=False)
    quality.to_csv(samples / "deployment_quality.csv", index=False)
    clips.to_csv(samples / "clips.csv", index=False)
    pd.concat([m.assign(example=e) for e, m in levels.items()]).to_csv(results / "minute_band_levels.csv", index=False)
    comparison.to_csv(results / "audio_vs_product_hourly.csv", index=False)
    summary.to_csv(results / "audio_vs_product_summary.csv", index=False)
    plot_spectrograms(levels, clips, results / "figures" / "example_spectrograms.png")
    plot_comparison(comparison, results / "figures" / "audio_vs_product.png")

    pd.set_option("display.width", 200)
    print(quality[["deployment", "recorder_serial", "quality_flag", "quality_details"]].to_string(index=False))
    print(summary.to_string(index=False))
    print(clips[["clip", "label", "size_bytes"]].to_string(index=False))


if __name__ == "__main__":
    main()
