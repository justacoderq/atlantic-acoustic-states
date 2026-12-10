# Investigating the October 2 acoustic anomaly

This is an exploratory follow-up, not a confirmed identification of a sound source or an instrument fault. The 400 Hz analysis was chosen after looking at this unusual day; its ranks are descriptive, not a pre-registered significance test.

## What was measured

For each hour, we calculated a local spectral contrast: the one-third-octave sound level centered at 400 Hz minus the average of the levels centered at 315 and 500 Hz. This measures how much that band stands out from its neighbors. It does not establish that the sound was a single 400 Hz tone. We took the maximum contrast in each of the 1,101 complete days at SB01.

On October 2, 2020, the largest hourly contrast was 9.70 dB, occurring in the 21:00 UTC hour. It ranked sixth highest out of 1,101 days. Its daily median was only 0.23 dB, indicating that the extreme was not present all day. Separately, the previously obtained U1-late audio window shows elevated 400 Hz-band levels during portions of 05:28–09:21 UTC; 67 of its 240 minutes were at least 10 dB above that window's median. That comparison is relative to the selected window, not to the full archive.

The 60-second audio excerpts examined here do not cover the 21:00 UTC hourly maximum. The sharp burst visible near the end of the 08:09:15 clip therefore cannot be identified with the 21:00 event. A simple peak detector also produced similar pulse spacings in quieter control clips, so we do not claim a verified regular pulse pattern.

## Recorder association

All seven highest daily contrasts occurred during deployments using recorder serial 67678214. This recorder was used on 447 of the 1,101 complete days. Five days on that recorder exceeded October 2's maximum; none of the 654 days on other recorders did. Those seven days spanned several deployments, including deployments with NOAA quality flag Good. October 2's deployment, SB01_12, is Unverified and its metadata notes a high gain setting. Unverified means quality review was incomplete, not that the recording has been demonstrated invalid.

This is a hypothesis-generating association. Recorders were not randomly assigned across days: season, conditions, deployment, gain and other factors could differ. It does not prove the recorder created the signal, or that all seven days share one cause. The recorder and contrast were examined after an unusual example was selected, so a formal significance claim would require independent confirmation.

For a rough contextual comparison, among 58 complete SB01 days with mean daily wind within 1 m/s of October 2 and calendar day within 30 days, three had a higher contrast. This is a small, post-hoc descriptive subset, not a causal adjustment.

## Second-site comparison

NOAA's independent SB02_12 hourly product covers the same date. At 21:00 UTC, SB02's contrast was 1.55 dB, versus 9.70 dB at SB01. The 21:00 hour was also SB02's largest contrast that day; its daily maximum ranked around the 82nd percentile among 65 complete days in that SB02 deployment. These are different sites, so unequal signal levels can result from source location, sound propagation, and local conditions as well as instrumentation. A smaller coincident signal does not establish a common source, and absence of a large signal does not prove an artifact. The SB02 product's metadata says quality data were recorded for its deployment.

Source: [NOAA SB02_12 hourly one-third-octave product](https://coastwatch.pfeg.noaa.gov/erddap/griddap/noaaSanctSound_SB02_12_TOL_1h.html), downloaded December 8, 2026. [NOAA SB01_12 metadata](https://data.noaa.gov/metaview/page?header=none&view=getDataView&xml=NOAA%2Fnmfs%2Fswfsc%2Ferd%2Ferddap%2F%2Fiso%2Fxml%2FnoaaSanctSound_SB01_12_TOL_1h_iso19115.xml). The original audio excerpts and instrument metadata came from the team's audio validation work.

## Strong next checks

1. Obtain and inspect the actual SB01 recording around 21:00 UTC, plus the corresponding SB02 audio. Inspect the other six extreme days and predefine a blinded comparison set from other recorders and matched seasons. Compare waveforms, spectra, and timing with the same procedure.
2. Obtain recorder and hydrophone calibration, gain, maintenance and deployment records. Ask the data producers whether a recurring device-specific signature is plausible.
3. Check simultaneous nearby stations, sound propagation and independent vessel tracks where available. A similar signal elsewhere can support an environmental explanation, but cannot by itself identify the source.
4. Replicate the recorder-association test on a held-out period or separate site with the same and different recorders. Explicitly adjust or match for season, environmental conditions and deployment. Do not treat this exploratory association as a confirmed equipment effect.

## Reproducibility

Run `python -m scripts.investigate_october_event` with `soundfile` installed, then `python -m scripts.october_cross_site` with `xarray` and its NetCDF backend installed. The first script requires the original 60-second audio excerpts, teammate minute-level summaries, and extracted quality metadata in the paths used by the script. The second uses the downloaded NOAA NetCDF file in this directory. Outputs include the full daily contrasts, hourly cross-site table, and `cross_site_october2.png`.
