# Poster Outline & Visual Layout: The Secret Rhythm of the Ocean

**Title (must match Final Report):**  
*The Secret Rhythm of the Ocean: Finding Recurring Patterns in Atlantic Soundscapes*  
**Authors:** Prachi Aswani, Jacob Erard, and Parker Suzuki — CS 6/5140 / DS 4140: Data Mining (Fall 2026)  
**Deliverable:** Type B visual discussion guide for **3 × 2 ft (`36 × 24 in`) landscape poster** (`reports/poster_draft_3x2ft.pdf`), following our Poster Outline due **Thursday, Dec 10, 2026 at 11:59 PM**.

---

## Poster Structure (3-Column Landscape Visual Flow)

### Column 1 (Left) — 1. The Problem & Data (Why "Wind Makes Sound" Isn't Enough)
* **Visual Pipeline Diagram:** `886,809 hourly rows (SB01, 2018–2021)` → `1,101 complete 24 × 33 UTC matrices` → `3 Competing Acoustic Lenses (Level, Shape, Diurnal-Evolution)` → `Hidden Ocean Clocks, Lockdown Paradox & Forensics` (Context held out from all distances).
* **Core Question:** If simple clustering only finds wind storms, what happens when we engineer daily similarity representations that strip loudness and static weather?
* **Dataset Scale & Hygiene:** NOAA–Navy SanctSound `SB01` (Stellwagen Bank), 26,873 observed hours across 33 frequency bands (13 Hz–20 kHz) and 18 deployments; 220 gap hours preserved without imputation; `SB01_11`–`13` flagged **Unverified**.

### Column 2 (Center) — 2. Key Ideas & Class Techniques (Representation as a Lens)
* **Class & Extended Techniques:** 792-dimensional matrix representations (Raw Level, Daily-Shape, Diurnal-Evolution), RMS Euclidean distance with >=14-day temporal exclusion, 10-NN isolation & mutual-NN graphs, PCA/K-means/GMM/DBSCAN/Chronos baselines (reporting negative results honestly), and chronological past-only forward validation (`rho = 0.96–1.00`).
* **Primary Visual — Figure: Equal-Volume Opposites & Spectral-Shape Twins (`equal_volume_opposites_and_twins.png`):** Shows two verified days at identical loudness (83.2 vs. 83.4 dB) with inverted spectra (`-1.18` vs. `+4.17`), and two days a year apart with identical spectral shape (`0.416`) at a 3.9 dB loudness gap.
* **Key Quantitative Hook — Figure: Five-Way Neighbor Agreement (`five_way_neighbor_agreement.png`):** Nearest-neighbor agreement drops to **10.6%–23.0%** across Level, Shape, and Diurnal-Evolution, proving similarity is a modeling choice.

### Column 3 (Right) — 3. What We Learned (3 Non-Trivial Discoveries + Forensics)
* **Discovery 1 — The Ocean's Shift-Change Clock (`ocean_shift_change_clock.png`):** Summer wind barely changes across 24 hours (`0.67 m/s` swing), yet `200 Hz` swells **10.2 dB** during daytime (`11.3 dB` in August). Weekend vessel peaks shift **5 hours later** (`13:00 -> 18:00 UTC`), while dolphins dominate night (`04:00 UTC`, `33.7%` vs. `19.9%` in quiet Q1, collapsing `3.7×` in loud Q4).
* **Discovery 2 — Pandemic Quiet-Ocean Paradox (`covid_spring_paradox.png`):** Spring 2020 lockdown cut weekend shipping **27%** vs. 2019 (**40%** vs. 2021) and dropped `63 Hz` by **1.9 dB**, yet broadband decibels stayed flat (`84.37` vs. `84.30 dB`) because stronger winds (`6.62` vs. `5.99 m/s`) masked the vessel quietening in `4 kHz`.
* **Discovery 3 — Four Anomaly Archetypes & Oct 2 Forensics (`four_anomaly_archetypes.png`):** Separates (1) Oct 2 `SB01_12` Unverified `+32 dB` `6–16.5 Hz` surges + `387 Hz` `558×` burst, (2) `2019-02-04` Good `1–4 kHz` roar (`109.1 dB`), (3) `2021-07` `20 kHz` + quiet-night shift, and (4) `2020-04` `+35 dB` calm-day vessel blasts (**64/64** calm `>95 dB` `20 kHz` hours match AIS ships). Archive scan finds **22 hours** with `>5 dB` `400 Hz` spikes (20/22 verified `Good`; 88% nocturnal).

### Footer — Ethics, Validation, Credits & QR Discussion Prompts
* **Ethics & Skepticism:** Unverified metadata (`SB01_12`) blocks causal attribution on Oct 2; `3.7×` nocturnal masking means zero detections != absence; negative baseline results (`DBSCAN`, `Chronos`) kept visible.
* **3-Minute Presentation Walkthrough:** Object (24×33) -> Why 3 Lenses disagree (10.6%–23.0%) -> Shift-Change Clock & Masking -> Lockdown Wind Mask -> 4 Archetypes + Oct 2 Forensics.
