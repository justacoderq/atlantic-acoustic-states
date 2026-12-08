# Original audio and quality records for selected examples (Jacob Erard)

## Why

Everything in the project is built from NOAA's processed hourly sound levels
(`all.csv`). Before we describe a motif or an unusual day, we want to know:

1. **Where the original recordings are**, so the examples can be traced back to
   the source and listened to.
2. **Whether NOAA flagged any quality or calibration problems** for the days we
   highlight.
3. **Whether our processed data actually reflects the recordings.** If hourly
   levels recomputed from the raw audio match `all.csv`, the patterns we mine
   are present in what the recorder heard.

The download was kept targeted: four 4-hour files (1.2 GB) covering the hours
of interest on three days, not whole deployments (120–155 GB each).

## What was selected

| Example | Day (UTC) | Deployment | Why | Hours downloaded |
|---|---|---|---|---|
| P1-a | 2019-11-29 | SB01_06 | Closest shape-only motif pair (with P1-b) | 13:33–17:33, covering the shared hour-16 dip |
| P1-b | 2021-11-27 | SB01_18 | Closest shape-only motif pair (with P1-a) | 14:11–18:11 |
| U1-early | 2020-10-02 | SB01_12 | Most isolated day, shape-only distance | 01:22–05:22, covering low-frequency bursts at hours 1–3 |
| U1-late | 2020-10-02 | SB01_12 | Most isolated day, shape-only distance | 05:22–09:22, covering hours 7–8 |

Source link, access date, recorder, exact start/end, size and MD5 checksum for
every file are in `data/audio_samples/MANIFEST.csv`.

## Where the data comes from

- **Archive:** NOAA NCEI passive acoustic archive, public Google Cloud bucket
  `gs://noaa-passive-bioacoustic/sanctsound/audio/sb01/`, also reachable over
  HTTPS at `https://storage.googleapis.com/noaa-passive-bioacoustic/...`.
- **Dataset:** NOAA Office of National Marine Sanctuaries and U.S. Navy (2021).
  *SanctSound Raw Passive Acoustic Data.* NOAA NCEI.
  https://doi.org/10.25921/saca-sp25. Accessed 2026-12-03.
- **Format:** FLAC, 48 kHz, 16-bit, mono, continuous recording in 4-hour files.
  Filenames are `SanctSound_SB01_<deployment>_<recorder serial>_<YYMMDDhhmmss UTC>.flac`;
  the timestamps match the metadata's UTC audio start times.
- **Per deployment:** a metadata JSON (and XML for SB01_11 onward) with quality
  flags, gaps and gain setting, plus the recorder's calibration sheet (PDF).

## Quality and calibration records

**Quality flags.** `data/audio_samples/deployment_quality.csv` lists all 18 SB01
deployments, from NOAA's metadata:

- **SB01_11, SB01_12 and SB01_13 (2020-08-14 to 2021-01-26) are flagged
  "Unverified"**: NOAA's analyst did not complete quality review. All other
  deployments are "Good". This does not mean the data are bad, only that they
  weren't checked.
- That window contains **2020-10-02** (SB01_12) and several of the closest
  motif days in the motif validation (2020-11-24, 2020-12-18, 2021-01-04,
  2021-01-05; SB01_13).
- Recorded gaps: SB01_01 has two short gaps on 2019-01-27/28; SB01_06 has a
  2-minute gap on 2019-10-30. Neither affects our selected days.
- All deployments with a gain note were recorded on the "High Gain" setting.

**Recorders.** Each deployment's recorder serial comes from its audio filenames.
Five different SoundTrap 300 units were used in SB01_01–06 (67678214 first appears in SB01_05). From SB01_07 on,
two units alternate: 67403784 for odd deployments and 67678214 for even ones.
The two days of motif pair P1 were recorded on **different units** (1677758490
and 67678214), so their match isn't a single-instrument artefact.

**Calibration.** Each recorder has one manufacturer calibration sheet
(`data/audio_samples/calibration/`). These are factory tests from 2016
(1677758490) and 2017 (67678214), not per-deployment checks. Both give an
end-to-end high-gain sensitivity of **171.8 dB re 1 µPa** at full scale. We
found no per-deployment calibration records in the archive.

## Do the recordings match our data?

For each file we computed calibrated one-third-octave levels for every minute,
using the same 33 band centres as `all.csv`:

- 1-second Welch spectra averaged within each minute
- summed into bands (edges at centre × 2^±1/6)
- converted with level = 10·log10(power) + 171.8 dB

We then compared hourly values with `all.csv`, using full UTC hours only
(3 per file, 99 band-hours per file).

| Example | Typical difference (median) | Mean absolute difference | Correlation |
|---|---:|---:|---:|
| P1-a (2019-11-29) | +0.07 dB | 0.42 dB | 0.998 |
| P1-b (2021-11-27) | +0.13 dB | 0.44 dB | 0.998 |
| U1-early (2020-10-02) | +0.20 dB | 0.64 dB | 0.990 |
| U1-late (2020-10-02) | +0.39 dB | 0.79 dB | 0.995 |

Figure: `results/audio_samples/figures/audio_vs_product.png`.

**What this means:**

1. **Our processed data reflects the recordings, including on 2020-10-02.**
   The motif and unusual days are present in the audio, not created by the
   downloaded product.
2. **Each `all.csv` value behaves like the median minute of the hour.** We
   didn't find NOAA's exact method documented, but the median of one-minute
   levels matches within about 0.5 dB, while an energy average does not. On
   2020-10-02 the energy average is up to **21 dB** higher than the median in
   some bands and hours. On the motif-pair days it is at most 1.8 dB higher.
   *Consequence for the project: our data describes each hour's typical
   background sound. Short loud events (seconds to a few minutes) are largely
   invisible in it.* Columns `transient_excess_db` and
   `energy_mean_minus_product_db` in `results/audio_samples/audio_vs_product_hourly.csv`
   show this per band and hour.
3. **Low bands read slightly high.** Below about 60 Hz our recomputed levels
   are 0.5–2.5 dB above `all.csv`; above 80 Hz they agree within about 0.2 dB.
   The likely causes are our simple 1 Hz-bin band summation and a flat
   calibration value, but we haven't confirmed this. It doesn't change the
   comparisons above.

## What the recordings show

Figure: `results/audio_samples/figures/example_spectrograms.png` (minute ×
band, one shared colour scale).

- **Motif pair P1 (2019-11-29 and 2021-11-27):** the two spectrograms look
  very similar: steady broadband sound strongest at roughly 0.4–4 kHz, with no
  distinct events in the downloaded hours. This is consistent with the motif
  validation's reading that these are similar windy-day soundscapes.
- **2020-10-02, 01:30–03:00 UTC:** strong low-frequency sound (13–40 Hz,
  up to 106 dB re 1 µPa at 20 Hz in a single minute) that stops abruptly
  around 03:00. This matches the low-frequency bursts in the motif validation report.
- **2020-10-02, 05:28–09:21 UTC:** intermittent strong energy in the 400 Hz
  band, recurring for hours (minute resolution; at 1-second resolution the
  400 Hz events we examined later are steady narrowband tones, see
  [AUDIO_400HZ.md](AUDIO_400HZ.md)). 67 of 240 minutes have 400 Hz levels at least
  10 dB above that band's median for the file, peaking at 110 dB re 1 µPa,
  the loudest minute in any of the four files. There is also a broadband
  event around 09:00.

We do not attribute these sounds to a source. The day is in a
quality-"Unverified" deployment, and nothing independent identifies the
source. Follow-up on the 400 Hz events, including a second site, is in
[AUDIO_400HZ.md](AUDIO_400HZ.md).

## Listening clips

Seven 60-second clips (FLAC, 48 kHz, 9.7 MB in total) are in
`data/audio_samples/clips/`, listed in `data/audio_samples/clips.csv`:

| Clip | What it is |
|---|---|
| `P1-a_..._20191129T143000Z` / `T163000Z` | Motif day 2019-11-29: before and during the hour-16 dip |
| `P1-b_..._20211127T143000Z` / `T163000Z` | Motif day 2021-11-27: same times |
| `U1-early_..._20201002T013115Z` | 2020-10-02: strongest low-frequency (<40 Hz) minute, hours 1–3 |
| `U1-early_..._20201002T040715Z` | 2020-10-02: quietest minute in that file, for contrast |
| `U1-late_..._20201002T080915Z` | 2020-10-02: strongest <40 Hz minute in hours 7–8; also contains a strong 400 Hz minute (21 dB above that band's median) |

Use headphones. Much of the low-frequency energy is near or below the limit of
human hearing, so laptop speakers will miss it.

## Inconclusive or not done

- **Why `all.csv` matches the median.** It fits empirically, but we didn't
  find NOAA's processing description to confirm the method.
- **The source of the 2020-10-02 sounds.** Not identified; see above.
- **Whether recorder identity contributes to deployment differences.** The
  alternating recorders from SB01_07 on make this testable: compare odd and
  even deployments in the same season. Not done here.
- **Other example days.** Only P1 and 2020-10-02 were downloaded. The July
  2021 unusual days (SB01_16) and the other motif pairs can be added to
  `SELECTIONS` in the script.

## Reproduce

```powershell
python -m pip install -r requirements.txt      # adds soundfile for FLAC reading
python -m scripts.run_audio_samples --download # ~1.2 GB into data/raw/audio/ (git-ignored)
```

Without `--download`, the script reuses the local files and the committed
metadata. `data/raw/audio/` is ignored by git because the full recordings are
200–400 MB each (GitHub's per-file limit is 100 MB). Only the clips, metadata,
calibration sheets and derived tables are committed.
