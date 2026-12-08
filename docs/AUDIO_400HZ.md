# The 400 Hz events and recorder 67678214 (Jacob Erard)

## Question

Prachi found that 2020-10-02 had a strong **400 Hz-band contrast** at 21:00–22:00
UTC, and that the seven days with the strongest contrast all came from the same
recorder, SoundTrap serial 67678214. A second site, SB02, showed a smaller
contrast in that hour.

Contrast = 400 Hz band − mean(315 Hz, 500 Hz bands), from `all.csv`. A day's
value is its strongest hour, over complete days only. This definition
reproduces her numbers exactly: Oct 2 ranks 6th of 1,101, its peak hour is
21:00, and the top 7 are all 67678214. The top-7 pattern also holds with other
neighbour definitions.

We asked three questions:
1. Is it a sound in the water or something produced by that recorder?
2. Do the events on 67678214 resemble each other, and resemble strong-contrast
   hours from other recorders?
3. Are there records (calibration, gain, maintenance) that explain it?

We do not identify the source of any sound.

## The recorder pattern in the processed data

- Recorder 67678214 made 447 of the 1,101 complete days (41%), but has 13 of
  the top 20 and 29 of the top 50 contrast days.
- Its **typical** hours are not unusual. Its median hourly contrast in each
  deployment is −0.3 to +0.2 dB, the same range as every other recorder.
- So the pattern is in **rare, large events** (up to 19 dB), not in a constant
  offset from that instrument.

## Method

Seven event hours, each analysed at SB01 and at SB02 at the same time:

| Event | Hour (UTC) | SB01 deployment / recorder | SB02 deployment / recorder | Why |
|---|---|---|---|---|
| E1 | 2020-10-02 21:00 | SB01_12 / 67678214 | SB02_12 / 1678008346 | Prachi's event |
| E2 | 2021-03-10 09:00 | SB01_14 / 67678214 | SB02_14 / 1678008346 | Strongest contrast overall |
| E3 | 2019-09-03 02:00 | SB01_05 / 67678214 | SB02_05 / 67403784 | 2nd strongest |
| E4 | 2020-03-09 13:00 | SB01_08 / 67678214 | SB02_08 / 1678008346 | 7th strongest |
| C1 | 2019-10-18 08:00 | SB01_06 / 1677758490 | SB02_06 / 1678032935 | Strongest day on another recorder |
| C2 | 2019-07-18 02:00 | SB01_04 / 1678032935 | SB02_04 / 1677758490 | Strongest on another recorder |
| C3 | 2020-01-26 07:00 | SB01_07 / 67403784 | SB02_07 / 805867544 | Strongest on 67678214's alternating partner |

- **Sites:** SB02 is at 42.471 N, 70.242 W, about 25 km east of SB01. Recorder
  67678214 was never deployed at SB02.
- **Files:** for each hour we downloaded only the 4-hour files covering it.
  That's 24 files; their source links, UTC file start/end, coverage, sizes and
  checksums are in `results/audio_400hz/source_files.csv`.
  - **The Oct 2 21:00–22:00 hour at SB01 spans two files:**
    `SanctSound_SB01_12_67678214_201002172215.flac` (17:22:15–21:22:15.8) and
    `SanctSound_SB01_12_67678214_201002212215.flac` (from 21:22:15). They join
    with no gap.
  - At SB02 the hour is inside one file, `SanctSound_SB02_12_1678008346_201002195023.flac`
    (19:50:23–23:50:23 UTC).
- **Analysis:** 1-second spectra at 1 Hz resolution. We measured contrast per
  second, and the hourly contrast the same way as `all.csv` (median of
  one-minute levels). The audio-derived hourly contrast at SB01 matches
  `all.csv` for every event (for example 9.95 vs 9.70 dB and 19.4 vs 19.0 dB).
- **Tone frequency:** each hour's mean spectrum, compared with a 31 Hz running
  median. The strongest peak between 300 and 520 Hz is the "tone".

## Results

`results/audio_400hz/event_summary.csv`; figures in `results/audio_400hz/figures/`.

| Event | SB01 hourly contrast | SB01 tone | SB02 hourly contrast | SB02 tone | Same sound at SB02? |
|---|---:|---:|---:|---:|---|
| E1 Oct 2 2020 | 9.9 dB | 432 Hz | 1.7 dB | **431 Hz** | **Yes.** Also matching lines near 345 and 415 Hz. At SB02 it grows from about minute 45. |
| E2 Mar 10 2021 | 19.4 dB | 402 Hz | 6.1 dB | **402 Hz** | **Yes.** The same double line (about 388 and 402 Hz) all hour, plus a matching line near 800 Hz. Contrast series correlate (r = 0.41). |
| E3 Sep 3 2019 | 13.1 dB | 395 Hz | 0.1 dB | 330 Hz | Inconclusive: SB02 has only a faint line near 430 Hz late in the hour. |
| E4 Mar 9 2020 | 10.3 dB | 398 Hz | −0.5 dB | (none) | Not detected at SB02. |
| C1 Oct 18 2019 | 7.0 dB | 436 Hz | 0.3 dB | (none) | Not detected. |
| C2 Jul 18 2019 | 6.3 dB | 381 Hz | 2.1 dB | 366 Hz | Different lines. |
| C3 Jan 26 2020 | 6.8 dB | 387 Hz | 0.5 dB | 386 Hz (faint) | Possibly the same, weak. |

### What the sound is

- **Steady narrowband tones**, not pulses or broadband noise. Every event hour,
  on every recorder, contains one or more tones between about 380 and 440 Hz
  lasting tens of minutes, often with additional lines (for example near
  800 Hz).
- **Arc-shaped interference fringes** appear in several hours (E3, E4, C1 at
  SB01). Patterns like this commonly appear when a sound source moves past
  close to a hydrophone.
- **NOAA's independent vessel-detection product** (`ship_minutes`) records
  vessel activity in all seven hours (14–60 minutes each). Vessels are detected
  in about 85% of all hours, though, so this is consistent with a vessel source
  but does not establish it. **We do not identify the source.**

### Answer to the questions

1. **In at least two cases the sound was in the water.**
   - In E1 (Prachi's Oct 2 event) and E2, a different recorder 25 km away
     recorded a tone at the same frequency, within 1 Hz, in the same hour, with
     matching secondary lines.
   - So in those events, 67678214 did not create the sound. It recorded a sound
     that existed in the water.
   - E3 is inconclusive. E4 was not detected at SB02, which could mean a nearby
     or quieter source as easily as a recorder effect.
2. **The events resemble each other, and they resemble other recorders' events.**
   The strongest-contrast hours on other recorders (C1 at 436 Hz and C3 at
   387 Hz) contain the same kind of steady 380–440 Hz tone. The type of sound
   is not unique to 67678214. On 67678214 it just tends to produce larger
   contrasts.
3. **Records do not explain it** (next section).

### Still unexplained: why the biggest contrasts come from 67678214

What we can say:
- The sounds were in the water, at least in E1 and E2.
- They are the same type as on other recorders.

What we cannot yet separate:

- **Proximity:** sources may have passed closer to SB01 during 67678214's
  deployments.
- **Instrument response:** the unit may be more sensitive near 400 Hz. Its
  factory calibration is a single test at 250 Hz, so its response at 400 Hz is
  not documented.
- **Chance:** 7 of 18 deployments, with events clustered in a few
  deployments (the top 5 days come from just two deployments: three from SB01_05 and two from SB01_14).

A practical next test would be to find hours where the *same* tone is recorded
at both sites, then compare how much SB01 exceeds SB02 for 67678214 vs other SB01
recorders. That would need many more event hours than this targeted download.

## Deployment-specific calibration, gain and maintenance records

We checked every place NOAA's archive offers. **No deployment-specific
calibration, gain-change or maintenance records exist there.**

- **Ancillary folders** for all 18 SB01 deployments and SB02_12 each contain
  only one PDF: the recorder's factory calibration sheet. For 67678214 the
  *identical* file (same checksum, test dated 24 Jan 2017, 250 Hz source,
  full-scale 171.8 dB re 1 µPa at high gain) is attached to all seven of its
  deployments (SB01_05, 08, 10, 12, 14, 16, 18). There is no recalibration
  between deployments.
- **Other recorders:** 1678032935 is 171.4 dB and 1677778970 is 171.8 dB
  (both 2016). 671404073 is 176.5 dB (2018). SB02_12's 1678008346 is 176.4 dB
  (2018). 67403784's sheet gives only a calibration-tone level (135.7 dB re 1 V)
  and no full-scale value.
- **Deployment metadata** (JSON/XML) gives sample rate, duty cycle (continuous),
  quality flag and "Data recorded with High Gain setting". There are no gain
  changes, sensor-health or maintenance fields.
- **The FLAC files** carry only the standard WAV header chunks (RIFF, fmt,
  data), so no device logs are embedded.
- **NOAA's SanctSound README** describes only the audio, metadata and
  ancillary folders.

Since the contrast is a difference between neighbouring bands, a single
full-scale calibration value cancels out. Only a frequency-dependent response
difference between recorders could affect it, and none is documented.

## Listening clips

`data/audio_samples/clips_400hz/` (14 FLAC files, 60 s each, 17 MB), listed in
`results/audio_400hz/clips.csv`. For each event there is one clip from each
site covering the same 60 seconds, centred on SB01's strongest-contrast second
(for example E1: 21:38:23–21:39:23 UTC). Around 400 Hz is well within human
hearing, so the tones should be audible on headphones.

## Inconclusive

- **Arrival delay between sites.** The contrast series correlate best with
  SB02 about 17 s earlier in E2, which is about the sound travel time across
  25 km. But the tone flickers with a period of several seconds, so the delay
  is ambiguous and we do not report it.
- **E3 and E4,** as above.
- **The cause of the larger contrasts on 67678214,** as above.

## Possible poster story

> "Recorder glitch or ocean sound? The days with the strongest 400 Hz tones all
> came from one recorder. A second recorder 25 km away heard the same 402 Hz
> tone at the same time, so the sound was really in the water. Why that one
> recorder hears it most strongly is still open."

Figures to use: `E2_2021-03-10_SB01_vs_SB02.png` (clearest) or
`E1_2020-10-02_SB01_vs_SB02.png` (Prachi's event), and `line_spectra.png`.

## Reproduce

```powershell
python -m scripts.run_400hz_investigation --download   # ~5.3 GB into data/raw/audio/ (git-ignored)
```
