# Confounding and data-quality checks

These are sensitivity analyses of observational associations; they cannot establish that weather, ships, or animals cause acoustic isolation. All quantities refer to the existing shape-distance isolation score, derived from the full observed acoustic dataset. Scripts: `python -m scripts.run_confounder_checks`, `python -m scripts.run_temporal_null`, and `python -m scripts.run_animal_quality_checks`.

## Weather and vessels

The joint analysis uses days with at least 20 hours of each external variable (949 days, 18 deployments, 43 deployment-month groups). It centers outcome and predictors within each deployment-month and jointly fits standardized wind speed, wave height, and ship minutes. This controls additive deployment-month differences and their shared linear associations, but not unmeasured confounders, nonlinear relationships, time-varying calibration, or measurement error. Standardization is global within each analysis sample. The 95% intervals resample the 18 deployments 500 times, keeping within-deployment observations together; with only 18 deployments, their precision is limited.

| Variable | Joint standardized coefficient | Deployment-bootstrap interval |
|---|---:|---:|
| Wind speed | -0.717 | [-0.828, -0.596] |
| Wave height | 0.118 | [-0.029, 0.254] |
| Ship minutes | -0.109 | [-0.197, -0.014] |

Requiring all 24 external hours leaves 784 days: wind -0.718 [-0.827, -0.584], waves 0.129 [-0.038, 0.294], ships -0.106 [-0.206, 0.020]. The ship interval crosses zero under this stricter rule. Leaving out each deployment in turn yields wind coefficients from -0.750 to -0.687 for the 20-hour sample. Coefficients are not causal effects; wave and wind are correlated, so their joint coefficients answer a different question from the earlier one-variable correlations and may be unstable under multicollinearity.

For 931 pairs of consecutive, same-deployment days with at least 20 observed hours for each external variable, Spearman correlations between daily changes in isolation and changes in wind, wave height, and ship minutes are -0.641, -0.455, and -0.181 respectively. These are unadjusted correlations of changes, not joint effects or evidence of causation.

An additional null rotates the isolation series within each contiguous deployment-month segment of at least eight days, breaking the observed temporal alignment while retaining the values and much of their local ordering. For 872 days in 44 segments, 999 shifts give unadjusted two-sided Monte Carlo p-values 0.001 for wind, 0.032 for waves, and 0.003 for ships. This tests the specific circular-shift null, not absence of confounding. Segment boundaries and rotations impose artificial wraparound; selection of longer complete segments changes the sample. With a simple conservative Bonferroni correction for these three exploratory tests, the wave result does not pass 0.05. Do not combine these null-test p-values with bootstrap intervals as if they address the same hypothesis.

## Animal detection and quality

The raw product audit confirms daily/hourly CSV values against 105 NetCDF products. For daily whales, the new comparison requires a complete acoustic day and observed native daily label, centers within deployment-month, and uses only groups with at least five days and both presence values. It additionally removes days overlapping time intervals parsed from product quality comments. One day was removed for fin whales and one for humpbacks in the varying-presence samples; the resulting correlations change only slightly. No gap days were flagged in the other eligible samples. This check only covers explicitly parsed metadata gaps, not all possible sensor or detector problems.

After exclusions, within-group correlations range from -0.104 to 0.049 across five species. These are exploratory, not evidence of absence: some species have few covered deployments or detections, bootstrap intervals are based on few deployment clusters, and multiple comparisons were made. In particular, the unadjusted interval for sei whales should not be interpreted as a confirmed species association. Detection probability, false positives, false negatives, and the effect of acoustic conditions on the detectors are not measured here; nondetection cannot be equated with true absence. Daily products cannot resolve within-day timing. Hourly dolphin and derived cod results remain descriptive and need equivalent detector-quality validation.

## Deployment and acoustic matches

`python -m scripts.run_deployment_neighbors` compares shape-nearest neighbors at least 14 days away within and across deployments. Because cross-deployment candidates are much more numerous, it samples an equal number of cross-deployment candidates per source day 100 times. Averaged over days, the within-deployment nearest distance is 0.899 and the mean candidate-matched cross-deployment nearest distance is 0.946. This difference is descriptive, not evidence of an instrument artifact: same-deployment days are also closer in time and season. A season-matched and calibration-informed analysis is needed to isolate deployment effects.

## What would reduce remaining uncertainty

- Obtain independently reviewed detections or detector sensitivity/false-positive studies, and compare results across detection methods and acoustic conditions.
- Inspect instrument calibration, deployment metadata and representative sound spectra for top outliers and motif pairs. Restrict matches to within or across deployments as separate sensitivity analyses.
- Model wind and wave nonlinearity, missingness and possible interactions using a pre-specified hypothesis and validation period; assess alternative acoustic isolation definitions.
- For causal claims, define a causal question and assumptions, collect relevant covariates or independent interventions, and consult subject-matter experts. The present data and checks do not identify causal effects.
