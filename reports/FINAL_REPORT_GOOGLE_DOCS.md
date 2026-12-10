# The Secret Rhythm of the Ocean: Finding Recurring Patterns in Atlantic Soundscapes

Prachi Aswani, Jacob Erard, and Parker Suzuki  
CS 6/5140 / DS 4140: Data Mining  
University of Utah, Fall 2026

## Abstract

Underwater soundscapes blend weather, vessel traffic, marine life, and sensor artifacts across frequencies and hours of the day. Using three years of passive acoustic monitoring from Stellwagen Bank National Marine Sanctuary (`SB01`; 26,873 hourly spectra across 33 frequency bands and 18 deployments), we construct 1,101 complete 24 × 33 daily time-frequency matrices. Rather than treating acoustic similarity as fixed, or stopping at the expected finding that wind raises broadband sound, we compare three explicit acoustic-only representations on the same daily objects: Level-sensitive, Shape-only, and Diurnal-Evolution (which subtracts each day's 33-band mean to remove static weather and seasonal baselines). The three representations select the same nearest neighbor for only 10.6% to 23.0% of days, showing how strongly the choice of representation changes which days match. Removing static weather exposes three empirical findings: (1) a 24-hour shift-change pattern, where wind has virtually no daily cycle (0.67 m/s swing) yet summer 200 Hz sound swings 10.2 dB daily (11.3 dB in August), weekend vessel peaks shift 5 hours later (13:00 to 18:00 UTC), and dolphin detections peak at night (04:00 UTC) through both true nocturnal activity and reduced daytime masking; (2) a Spring 2020 shipping-wind tradeoff, where weekend vessel detections dropped 27% compared with 2019 (40% compared with 2021) and 63 Hz sound fell 1.9 dB while windier weather masked the drop in broadband decibels; and (3) four distinct anomaly archetypes, led by October 2, 2020 (`SB01_12`, marked "Unverified" by NOAA). Targeted raw-audio analysis shows that October 2 combines +32 dB ultra-low-frequency (6–16.5 Hz) surges during calm, zero-ship hours with a narrowband 387 Hz burst peaking at 558× the median 50 ms background envelope, while archive-wide scanning finds 22 hours with narrowband 400 Hz spikes (>5 dB, 20 in verified deployments). Past-only chronological validation confirms stable isolation rankings (Spearman 0.96–1.00 for shape; 0.97–1.00 for diurnal evolution).

## 1. Introduction

The Atlantic Ocean is continuously active acoustically, and passive acoustic monitoring can easily confuse the loudest signal with the most informative one. At Stellwagen Bank National Marine Sanctuary (`SB01`), a single hydrophone records storms, commercial and recreational vessels, vocalizing whales, dolphins, and Atlantic cod together [1, 2]. If we simply cluster hourly spectra or compare raw sound levels, wind dominates the variance: windy days appear loud, calm days appear unusual, and biological or human schedules are obscured by weather.

To separate these sources, we first need to decide what constitutes a data object and what a similarity metric is allowed to ignore. We treat each complete UTC day as a 24 × 33 time-frequency matrix and compare three acoustic-only representations on the same 1,101 daily objects: Level-sensitive (retains total loudness and daily evolution), Shape-only (removes hourly broadband offsets to focus on spectral tilt), and Diurnal-Evolution (subtracts each day's 33-band mean to remove static weather and seasonal baselines, isolating when during the 24-hour cycle different bands rise or fall). Vessel, weather, and animal records are held out from distance calculations and joined only afterward for interpretation.

Comparing these three representations turns a basic clustering task into a structured comparison. Level-sensitive similarity tracks storms; Shape-only similarity isolates spectral-tilt matches and quiet-water anomalies; and Diurnal-Evolution brings out calm-day vessel transits and the 24-hour division between daytime vessel traffic and nocturnal marine life. Combined with past-only chronological validation and raw-audio checks on October 2, 2020, this workflow shows how representation, external context, and quality metadata constrain what unsupervised analysis can establish.

## 2. Data and Preparation

The dataset spans November 12, 2018 through December 15, 2021 at NOAA-Navy SanctSound site `SB01`. The acoustic table contains 886,809 long-format rows: 26,873 observed hourly spectra across 18 deployments and 33 one-third-octave bands with nominal center frequencies from 13 to 20,000 Hz, reported in decibels relative to 1 micropascal (dB re 1 µPa) [3]. Our loader validates timestamps, deployments, unique timestamp-frequency keys, and complete 33-band spectra, preserving the 220 missing hours across the 27,093-hour calendar without imputation. We keep a daily object only when all 24 consecutive UTC hours fall on the same date within one deployment, yielding 1,101 complete daily matrices (24 × 33 = 792 entries each).

External context tables are aligned strictly after acoustic discovery. Hourly `ship_minutes` (0–60 min/hr) quantify detected vessel-event duration rather than vessel counts. Weather measurements come from NDBC buoy 44013 (wind, pressure, temperature; air and dew-point sensors failed after July 9, 2021) and buoy 44098 (wave height and periods) [4], with wind direction averaged circularly via sine and cosine components. Animal detection products audited against 105 source NetCDF files are kept at their native resolutions: daily whale detections remain daily (blue whales had 0 detections across 745 covered days and are excluded from association tests), dolphins remain hourly (`_1h`), and Atlantic cod grunt events are binned by the team into hourly presence (`derived_binning`). A nondetection does not establish biological absence.

## 3. Representation and Data-Mining Methods

### 3.1 Three competing daily representations

Let $L_d(h,f)$ be the sound level for UTC hour $h \in \{1,\ldots,24\}$ and frequency band $f \in \{1,\ldots,33\}$ on complete day $d$. We transform each 24 × 33 matrix in three ways, then flatten it in fixed time-frequency order into $u \in \mathbb{R}^{792}$:

1. Level-sensitive: Standardize each band $f$ across all 26,873 observed hours (subtract dataset mean, divide by dataset standard deviation). This preserves both absolute sound pressure and spectral evolution.
2. Shape-only: For each hour, subtract the arithmetic mean across the 33 stored bands, then standardize each residual band across observed hours. This removes uniform additive loudness offsets across bands.
3. Diurnal-Evolution: For each day $d$ and band $f$, subtract that day's 24-hour band mean, $L_d(h,f) - \frac{1}{24}\sum_{t=1}^{24} L_d(t,f)$, then standardize each band's within-day deviation across all observed complete day-hours. This strips static weather and seasonal baselines, isolating intra-day timing.

For any representation, two days $u,v \in \mathbb{R}^{792}$ are compared using root-mean-square Euclidean distance:

d(u, v) = √[(1 / 792) × Σᵢ₌₁⁷⁹² (uᵢ − vᵢ)²].

We also compare Shape-only cosine distance and Shape-only PCA retaining 90% of daily variance (76 components). Ship, weather, animal, calendar, and baseline state labels never enter any acoustic distance.

### 3.2 Motifs, neighborhoods, outliers, and baselines

To avoid matching consecutive days within the same weather system, candidate neighbors must be separated by at least 14 calendar days. Closest eligible pairs are daily motifs; mean distance to the 10 nearest eligible days ranks isolated (unusual) days; and mutual 10-nearest-neighbor edges form a similarity graph. Hourly PCA/K-means and an exploratory 6-component Gaussian mixture model (GMM) serve as baselines, alongside exploratory daily PCA K-means, DBSCAN [5], and a Chronos-Bolt-Tiny [6] broadband test.

## 4. Results: Three Lenses, Hidden Clocks, and Anomaly Forensics

### 4.1 Choice of representation changes which days match (10.6%–23.0% agreement)

Comparing the representations across all 1,101 days shows that which days count as similar depends heavily on the chosen representation (Figure 1). Level-sensitive and Shape-only distances agree on the single nearest neighbor for only 21.3% of days (ranging from 21.1% to 22.5% across 7 to 60 day minimum separations, while 10-nearest-neighbor isolation Spearman correlations stay between 0.845 and 0.852). Adding Diurnal-Evolution widens this contrast: its rank-1 neighbor agrees with Shape-only for only 10.6% of days and with Level-sensitive for 23.0% of days (producing 616 mutual 10-nearest-neighbor components with 562 singletons, versus 363 components and 327 singletons for Shape-only).

**[INSERT FIGURE 1 HERE: Five-way neighbor agreement]**

Figure 1. Rank-1 nearest-neighbor agreement (%) across five daily acoustic comparisons (1,101 complete days, $\ge$14-day separation). Level-sensitive, Shape-only, and Diurnal-Evolution distances largely disagree on individual matches because each removes a different source of variation.

Specific verified pairs illustrate why this disagreement is informative (Figure 2). Two verified `Good` days (`2019-05-11` and `2021-10-30`) have nearly identical broadband levels (83.2 vs. 83.4 dB), yet opposite spectral slopes (-1.18 vs. +4.17; shape distance 2.317). Conversely, `2019-02-26` and `2020-02-08` (one year apart) share nearly identical 24 × 33 relative structure (shape distance 0.416) despite a 3.9 dB loudness difference (92.0 vs. 88.2 dB, over 2.4× acoustic power).

**[INSERT FIGURE 2 HERE: Equal-volume opposites and spectral-shape twins]**

Figure 2. Concrete verified pairs illustrating representation disagreement on a shared dB scale. Top: nearly equal broadband volume (~83.3 dB) with opposite spectral tilt. Bottom: nearly identical spectral shape (distance 0.416) separated by 3.9 dB in loudness.

### 4.2 Daytime vessels versus nocturnal wildlife

Once static weather is removed, the 24 × 33 matrices reveal a clear 24-hour cycle that wind does not explain (Figure 3). Across all hours, wind speed has almost no diurnal swing (0.67 m/s peak to trough). In contrast, 200 Hz ocean sound swings by 5.14 dB daily on average, rising to 10.2 dB across summer (June to August) and 11.27 dB in August alone (more than 13× acoustic power between 15:00 UTC / 11 AM EDT and 04:00 UTC / midnight EDT).

**[INSERT FIGURE 3 HERE: The Ocean's Shift Change]**

Figure 3. The 24-hour Ocean Shift Change. (A) Summer wind has minimal diurnal structure while 200 Hz rises 10.2 dB during daytime EDT. (B) Weekend vessel-detection peaks shift 5 hours later than weekdays (13:00 to 18:00 UTC), while dolphins peak at 04:00 UTC. (C) Stratifying by 4 kHz background noise quartiles shows both higher nocturnal dolphin detections (Q1–Q3) and high-noise masking (Q4).

External records confirm that this cycle separates human activity from biological detections. On weekdays, both `ship_minutes` and 200 Hz sound peak at 13:00–15:00 UTC; on weekends, both shift 3–5 hours later to 18:00 UTC (2 PM EDT), and the daily 200 Hz swing widens from 4.84 to 5.92 dB. Wildlife detections peak during the quieter night and dusk hours: dolphins are detected 1.84× more often at 04:00 UTC (24.8% vs. 13.5% at 17:00 UTC), and Atlantic cod peak 6.01× higher at 22:00 UTC dusk (4.77% vs. 0.79% at 09:00 UTC). Stratifying hours by 4 kHz background-noise quartiles separates nocturnal behavior from acoustic masking (Figure 3C): within quiet Q1 hours, nighttime dolphin detections still exceed daytime (33.7% vs. 19.9%), indicating real nocturnal activity, whereas moving from Q1 to Q4 cuts nighttime detections from 33.7% to 9.1% (a 3.7× masking drop).

### 4.3 The Spring 2020 shipping-wind tradeoff

Comparing March through May across 2019, 2020 (COVID-19 lockdown), and 2021 shows why simple broadband averages miss human behavioral changes (Figure 4). In Spring 2020, `ship_minutes` fell 19% compared with Spring 2019 (22.3 vs. 27.6 min/hr) and 32% compared with Spring 2021 (32.7 min/hr), driven by a 27% drop in weekend vessel activity relative to 2019 (40% relative to 2021). Meanwhile, the 63 Hz shipping band dropped 1.9 dB from 2019 to 2020 (89.8 to 88.0 dB). Overall broadband sound did not decrease in Spring 2020 (84.37 vs. 84.30 dB in 2019), however, because Spring 2020 was windier (6.62 vs. 5.99 m/s), which raised wind-sensitive bands (4,000 Hz increased by +0.75 dB) and masked the drop in vessel noise.

**[INSERT FIGURE 4 HERE: The Pandemic Quiet-Ocean Paradox]**

Figure 4. Spring (March–May) weekday and weekend vessel drop in 2020 compared with 2019 and 2021 (left), alongside 63 Hz shipping-band decline and higher 2020 winds that raised 4 kHz levels (right).

### 4.4 Four anomaly archetypes and October 2 audio forensics

In a deployment-month-centered linear model on 949 days, Shape-only isolation is strongly linked to calm weather (wind -0.717 [-0.828, -0.596], waves +0.118 [-0.029, +0.254], ships -0.109 [-0.197, -0.014]). Comparing top isolated days across Shape-only and Diurnal-Evolution separates calm-day outliers into four distinct phenomena (Figure 5):

1. Unverified Ultra-Low + 387 Hz Burst (`2020-10-02`, `SB01_12`, Unverified; Shape #1, iso 1.543): Intermittent +32 dB surges at 13–25 Hz (up to 100.3 dB at 01:00 UTC vs. 68 dB baseline) during calm winds (2.3–4.4 m/s) and zero-ship hours (00:00 and 07:00 UTC), plus a +9.7 dB `400 Hz` spike at 21:00 UTC.
2. Calm-Wind 1–4 kHz Roar (`2019-02-04`, `SB01_02`, Verified `Good`; Shape #5, iso 1.300): Persistent 100.1 dB daily mean across 250–2,000 Hz (peaking at 109.1 dB at 1,600 Hz, +16 dB above the 3-year site median) despite moderate 4.7 m/s wind; deployment `SB01_02` runs 3–6 dB higher at mid-bands than other winters at matched winds.
3. High-Frequency + Quiet-Night Shift (`2021-07-09`–`12`, `SB01_16`, Verified `Good`; Shape #2–4): A four-day summer cluster combining 20 kHz elevations (up to 88.7 dB) with quiet-night `20 Hz` oscillations (`00:00–04:00 UTC`, `ship_minutes = 0`).
4. +35 dB Calm-Day Vessel Blasts (`2020-04-25/26`, `2021-04-18/19`, Verified `Good`; Top Diurnal-Evolution Outliers): Missed by static shape and level ranks, these calm spring days rise from ~70 dB at night to 104–111 dB across 200 Hz–20 kHz during daytime hours. Across all 26,873 hours, 64 of 64 (100%) calm (<5 m/s) hours exceeding 95 dB at 20 kHz have `ship_minutes > 0` (median 51.3 min/hr).

**[INSERT FIGURE 5 HERE: Four distinct anomaly archetypes]**

Figure 5. Top isolated days across Shape-only and Diurnal-Evolution representations on a common 65–108 dB scale, separating calm-day outliers into four distinct acoustic patterns.

Targeted raw-audio checks on October 2, 2020 clarify the source of that day's ranking. Jacob retrieved four 4-hour raw recordings [2] for the closest Shape motif (`2019-11-29`, `2021-11-27`) and October 2 (`U1-early`, `U1-late`), recomputing 1-minute band levels that matched the hourly product closely (MAD 0.42–0.79 dB, $r = 0.990\text{--}0.998$). Full-spectrum (0–24 kHz) inspection of the three 60-second `.flac` clips shows three details:
* The `01:31:15 UTC` clip is not a narrow 20 Hz whale tone; its PSD peaks at 6.0–16.5 Hz (-70 dB; 10–50 Hz power -59.99 dB), consistent with hydrodynamic flow/mooring strum or electronics on deployment `SB01_12`, which is marked "Unverified" with High Gain and a `0.01315` DC offset in the clips.
* The `08:09:15 UTC` clip contains a 3.85-second burst (56.0–59.85 s) centered at 386–392 Hz (557.7× above the 50 ms median envelope), whereas the `04:07:15 UTC` clip is quiet (60 Hz hum only, 2.3× peak/median).
* Scanning all 26,873 hours identifies 22 hours with a 400 Hz narrowband spike (>5 dB over 315/500 Hz), and 20 of those 22 occur in verified `Good` deployments (led by `2021-03-10 09:00 UTC` on `SB01_14` at +19.0 dB and 107.7 dB), with 88% (37/42 at >4 dB) occurring at night or dawn and 0% cod overlap.
* Cross-site raw-audio audit of `SB01` and `SB02` (25 km east, different recorder serial `1678008346`) confirms these are steady narrowband tones at ~380–440 Hz lasting tens of minutes, rather than isolated pulses or instrument hallucinations. On both `2020-10-02 21:00 UTC` (`SB01` 432 Hz, 9.9 dB vs. `SB02` 431 Hz, 1.7 dB, with matching lines near 345 and 415 Hz) and `2021-03-10 09:00 UTC` (`SB01` 402 Hz, 19.4 dB vs. `SB02` 402 Hz, 6.1 dB, with matching 388 Hz and 800 Hz lines; 1-second contrast correlation `r = 0.41`), both stations recorded the same sound in the water within 1 Hz. Recorder `67678214` (41% of complete days, 13 of top 20 and all top 7 contrasts, yet typical -0.3 to +0.2 dB median contrast) records larger contrasts on rare events for reasons that remain open (source proximity, undocumented 400 Hz sensitivity near its single 2017 250 Hz factory calibration sheet reused across all seven deployments, or chance). AIS vessel logs show ships present in all seven audited event hours (`14–60 min/hr`), as well as ~85% of hours overall, so the source remains unattributed.

### 4.5 Past-only validation against hindsight

To verify that unusual days are not artifacts of future reference data or global scaling, we tested five chronological cutoffs (2019-07-01 through 2021-07-01), fitting scalers and selecting neighbors strictly from earlier dates (Figure 6). Full-data vs. past-only isolation rankings achieve Spearman correlations of 0.96–1.00 (Shape-only), 0.89–1.00 (Level-sensitive), and 0.969–0.998 (Diurnal-Evolution, top-10 overlap 7–10/10). October 2 remains #1 in its split. Only the earliest split (<1 year of history) flags seasonal novelty as rarity.

**[INSERT FIGURE 6 HERE: Past-only versus full-data rankings]**

Figure 6. Spearman correlation between full-data and past-only isolation rankings across five chronological cutoffs. Rankings remain consistent for Shape-only (0.96–1.00), Level-sensitive (0.89–1.00), and Diurnal-Evolution (0.97–1.00; Appendix Section K).

## 5. What Worked, What Did Not, and What We Learned

Explicit matrix representations on complete 24-hour objects separated weather from human and biological cycles, and past-only validation confirmed that isolation rankings were not driven by hindsight leakage.

Several exploratory directions proved less informative and were not kept as main findings:
* Clustering sweeps: Hourly PCA/K-means selected $k=2$ (sampled silhouette 0.358), and an exploratory 6-component GMM captured broad hourly regimes, but neither revealed daily structure. On daily Shape PCA scores, K-means silhouette peaked weakly at $k=2$ (`0.203`) and declined for $k=3\text{--}8$; three DBSCAN sweeps each returned only one non-noise cluster (7%–59% noise).
* Pretrained foundation embedding: Applying Chronos-Bolt-Tiny [6] to each day's 24 hourly mean levels yielded 256-dimensional embeddings whose nearest neighbors agreed with raw broadband Euclidean distance on only 5.2% of days (and 2.5% with full Level distance). Because we lack labeled ground-truth day pairs to evaluate matching quality, we have no basis to prefer this neural embedding over explicit acoustic distances.
* Post-hoc context regression: We also trained ridge regression and HistGradientBoosting to predict 2021 Shape-only isolation scores from weather and vessel features (both reached mean absolute error `0.100`). Because those target isolation scores were already computed over the entire 2018–2021 dataset rather than strictly pre-2021 data, this fit measures how well weather and ships explain existing archive scores rather than forecasting future anomalies before later data exist.

## 6. Limitations and Future Work

Observations come from a single primary hydrophone site (`SB01`, supported by targeted `SB02` and `SB03` comparisons), and requiring 24 contiguous same-deployment hours excludes partial boundary days. Bandwise standardization equalizes frequency influence across low and high pitches, and deployment differences remain entangled with season: pairs from the same deployment are `0.0170` distance units closer on average than season-matched pairs from different deployments (bootstrap 95% CI [-0.0276, -0.0051]). Three deployments (`SB01_11`–`13`) remain marked "Unverified" because NOAA quality review was incomplete, and NOAA's archive provides only factory calibration sheets (no per-deployment calibration, gain-change, or maintenance logs). Future work can scale multi-site comparisons across matched events to separate closer source proximity from frequency-dependent sensitivity differences near 400 Hz on recorder `67678214`, and identify the source of `SB01_02`'s steady 1,678 Hz tone.

## 7. Ethics Evaluation

Passive acoustic monitoring informs ocean conservation, but unsupervised patterns can easily be overinterpreted. An isolated day or a spectral cluster identifies statistical novelty, not a verified whale presence, illegal vessel, or environmental harm. Acting on unverified anomalies, such as `2020-10-02` in unreviewed deployment `SB01_12`, could misallocate sanctuary enforcement or distort ecological assessments.

Animal detection products carry risks of false confidence. Coverage varies sharply across species and deployments (whales stop after `SB01_12` or `SB01_15`; cod is missing six deployments), and our masking analysis shows that detection rates drop 3.7× during loud 4 kHz hours (33.7% down to 9.1%). Treating zero detections as biological absence or expanding daily labels into 24 independent hourly observations would misrepresent evidence. We address this by retaining native resolutions, reporting coverage gaps, and explicitly separating masking from behavior.

Vessel metrics and audio also carry dual-use and privacy considerations. Although `ship_minutes` reflects acoustic event duration rather than vessel identity or AIS tracks, high-resolution audio or linked vessel schedules could reveal commercial fishing grounds, recreational patterns, or sensitive endangered-species habitat (such as North Atlantic right whales). Operational releases should aggregate spatiotemporal detail and consult NOAA sanctuary managers. Finally, reporting uninformative baselines (DBSCAN, Chronos) and unverified deployment flags alongside main findings keeps analytical uncertainty transparent.

## 8. Conclusion

Stellwagen Bank is not simply "loud when windy." Comparing three explicit representations on 1,101 complete 24 × 33 daily matrices shows that similarity is a modeling choice (10.6%–23.0% neighbor agreement) that separates weather storms from a 10.2–11.3 dB summer vessel clock, a weekend shipping shift and nocturnal wildlife window, a wind-masked Spring 2020 shipping drop, and four distinct anomaly archetypes verified with past-only testing and raw-audio checks.

## References

[1] NOAA National Centers for Environmental Information. *Passive Acoustic Data*. https://www.ncei.noaa.gov/products/passive-acoustic-data

[2] NOAA Office of National Marine Sanctuaries and U.S. Navy. *SanctSound Raw Passive Acoustic Data*. NOAA National Centers for Environmental Information. https://doi.org/10.25921/saca-sp25. Audio examples accessed December 3, 2026.

[3] NOAA National Centers for Environmental Information. *One-third Octave Band Sound Pressure Levels at 1 Hertz and 1 Hour Resolution Recorded at SanctSound Site SB01_18*. https://catalog.data.gov/dataset/one-third-octave-band-sound-pressure-levels-at-1-hertz-and-1-hour-resolution-recorded-a-18-b062d

[4] NOAA National Data Buoy Center. Station pages: 44013, https://www.ndbc.noaa.gov/station_page.php?station=44013; and 44098, https://www.ndbc.noaa.gov/station_page.php?station=44098.

[5] Ester, M., Kriegel, H.-P., Sander, J., and Xu, X. "A Density-Based Algorithm for Discovering Clusters in Large Spatial Databases with Noise." *Proceedings of KDD*, 1996, pp. 226–231.

[6] Ansari, A. F., et al. "Chronos: Learning the Language of Time Series." *Transactions on Machine Learning Research*, 2024. https://github.com/amazon-science/chronos-forecasting.

## Appendix A. Team Contributions

Prachi Aswani: Project integration, acoustic loading and validation, feature construction, PCA/K-means baseline, daily-distance comparisons (Level-sensitive, Shape-only, and Diurnal-Evolution), shift-change clock and pandemic-paradox analyses, extended validation checks, and final report and poster integration.

Jacob Erard: Animal-product audit, native-resolution tables, exploratory Gaussian mixture model, forward validation, and targeted original-audio and deployment quality-record investigation.

Parker Suzuki: Vessel and weather audit, wind-direction handling, motif/outlier context, and season/wind comparisons.

All three team members contributed to study design, discussion, interpretation, review, and the final presentation.

## Appendix B. Generative-AI Use

Generative-AI coding and writing assistants (OpenAI Codex, Claude Code, and Gemini Antigravity) were used with instructor approval (Professor Phillips) for Python refactoring, test scaffolding, figure layout, and LaTeX formatting. All primary data loading, distance definitions, statistical checks, original-audio verification, and final text were inspected and verified directly against repository scripts and output CSVs.

Exploratory directions that did not hold up or proved uninformative were kept out of the main claims: DBSCAN clustering collapsed most days into noise or a single component, and zero-shot Chronos-Bolt-Tiny embeddings agreed poorly with standard acoustic baselines (2.5%–5.2%).

Reproducibility scripts: `python -m scripts.run_distance_first_analysis`, `python -m scripts.run_extended_study`, `python -m scripts.run_additional_validation`, `python -m scripts.run_wow_discoveries`, `python -m scripts.run_three_angles`, and `python -m pytest -q tests`.
