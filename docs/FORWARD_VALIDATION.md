# Forward-looking validation of unusual days (Jacob Erard)

Reproduce from the repository root (about 6 seconds):

```powershell
python -m scripts.run_forward_validation
```

Outputs are in `results/forward_validation/`. Code: `src/forward_validation.py`;
the only change to shared code is an optional `scaler_fit_mask` argument to
`build_complete_daily_windows` (default behaviour unchanged).

## Why we did this

The distance-first analysis calls a day unusual when its mean distance to its
ten closest eligible days is large. As built, that score uses hindsight in two
ways:

1. **Neighbours from the future.** A day can be matched against days recorded
   after it. A day with no look-alike *yet* can look ordinary because one
   appears later.
2. **Scaling from the future.** Each frequency band is standardized using all
   three years, so later recordings shape how every earlier day is measured.

The working report already concedes that its 2021 context-model test "is not a
leakage-free forecast." This check asks directly: **would we still call these
days unusual using only data recorded before them?** If yes, the unusual-day
results are a property of the days, not of hindsight. If not, we learn which
claims to weaken.

## What we did and why it answers the question

Everything except *what each score may see* is unchanged from the current
analysis: the same 1,101 complete days, shape-only and level-sensitive
representations, RMS Euclidean distance, k = 10, and neighbours at least 14
calendar days apart. So any difference from the current scores is caused only
by removing hindsight.

**Chronological splits.** For each split, scaling and neighbours come only
from days before the cutoff; the next six months are scored. Several splits
guard against one cutoff being a fluke, and the earliest split shows how much
history the method needs.

| Split | Use data before | Test days | Reference days | Test days (n) |
|---|---|---|---|---:|
| S0 | 2019-07-01 | 2019-07-01 to 2019-12-31 | 219 | 181 |
| S1 | 2020-01-01 | 2020-01-01 to 2020-06-30 | 400 | 177 |
| S2 | 2020-07-01 | 2020-07-01 to 2020-12-31 | 577 | 181 |
| S3 | 2021-01-01 | 2021-01-01 to 2021-06-30 | 758 | 178 |
| S4 | 2021-07-01 | 2021-07-01 to 2021-12-15 | 936 | 165 |

**Four scores per test day**, each removing one more piece of hindsight so we
can tell which piece matters:

| Score | Scaling fitted on | Neighbours drawn from |
|---|---|---|
| `current` | all data | all days (the existing result) |
| `past_ref` | all data | days before the cutoff |
| `forward` | data before the cutoff | days before the cutoff |
| `forward_online` (sensitivity) | data before the cutoff | any day ≥14 days before the scored day, including earlier test days |

**Comparing rankings, not raw scores.** Forward scores are naturally a little
higher because there is less history to match against (for example, shape S0
median 0.895 → 1.008). What matters is whether the *same days* rank as most
unusual, so we report Spearman rank correlation and top-10 overlap.

**Sorting unusual days.** Taking the top 5% of each split as "unusual":
*rare* = unusual both ways; *novel* = unusual only forward (first of its
kind, look-alikes came later); *hindsight-only* = unusual only with full
data. Most changes are swaps at the 5% line (rank 9 vs 10), so a change is
counted as a **clear move** only if the day falls outside the top 10% under
the other score.

**Context model without hindsight.** We refit the existing wind / wave height
/ ship-minutes models (training mean, ridge, gradient boosting with the same
settings as `scripts/run_additional_validation.py`; days with ≥20 hours of
each variable). *Hindsight* targets use current scores for training and test
days, which repeats the existing setup at every split. *Forward* targets
score training days within the training period only and test days with
`forward`.

A unit test (`test_forward_scores_ignore_data_after_the_cutoff`) confirms that
large changes to any data after the cutoff leave forward scores unchanged.

## What we found

**1. The unusual-day rankings survive without hindsight.**
Spearman correlation between the current and forward shape-only scores is
0.96–1.00 across all splits; for level-sensitive, 0.89–1.00. The current top
10 shape-only days per split are recovered 7–10 of 10 times.
Figure: `figures/current_vs_forward_scatter.png`.

**2. The days we highlight are rare, not artifacts.** The top shape-only
outlier, 2020-10-02, ranks first in its split both ways. The July 2021 days
(07-09, 07-11, 07-12) rank 1, 3 and 2 both ways. All are *rare* under both
representations (`watched_days.csv`). 2019-02-04 falls before the first test
period and is not tested.

**3. Almost all hindsight comes from future neighbours, not from scaling.**
Removing future scaling alone changes rankings by essentially nothing
(Spearman ≥0.99 everywhere). Removing future neighbours accounts for nearly
all the difference. Figure: `figures/hindsight_sources.png`.

**4. Hindsight matters only when history is short.** All five clear moves
occur in S0, which has just 219 reference days and no summer or early autumn.
For example, level-sensitive 2019-08-15 moves from rank 78 to 9: seven of its
ten current neighbours are later Augusts (2020–2021). Shape-only 2019-12-25
moves from rank 37 to 4, and all ten of its current neighbours come later.
These are *novel* days, first of their kind at that time, not rare ones. From
S1 onward (≥400 reference days, at least one full year) there are no clear
moves. The forward-online variant agrees with the frozen variant
(differences ≤0.013 in Spearman).

**5. The context relationship holds without hindsight.** Ridge test R² with
forward targets is 0.37–0.55 across splits versus 0.38–0.55 with hindsight
targets; rank agreement between prediction and actual is 0.68–0.86 in both.
At the 2021 cutoff (S3) ridge gives R² 0.553 forward versus 0.546 with
hindsight. The existing script reported 0.509 for the same cutoff, but it
tested on all of 2021 (329 days); S3 tests on January–June 2021 (164 days). The standardized ridge coefficient for wind speed is −0.12 to
−0.15 in every split under both targets; wave and ship coefficients stay near
zero (`context_ridge_coefficients.csv`). These are coefficients per standard
deviation of each input on the raw isolation scale, so they are not directly
comparable to the deployment-month-centred joint model in the extended study.

## What this does not show

- **It is not a check of whether the unusual days are real.** It shows the
  unusual-day results are stable when built only from the past, not that the
  unusual days correspond to real ocean events. Audio and recording-quality
  records are needed for that.
- **Correlation, not cause.** The context models are observational; windy days
  having lower isolation does not mean wind causes it.
- **The top-5% categories depend on a threshold.** Use the clear-move flag and
  the rank columns, not the category counts alone.
- **Training and test targets differ slightly in the forward context model.**
  Training days may use neighbours on either side within the training period,
  while test days use only earlier days. This mainly shifts the score level,
  which affects MAE and R² but not the rank agreement.
- **Each split's test period continues the training period.** Deployments,
  seasons and the recorder carry over across cutoffs, so these are not
  independent replications.

## Output files

| File | Contents |
|---|---|
| `splits.csv` | split dates |
| `split_summary.csv` | per split and representation: sample sizes, rank agreements, top-10 and top-5% overlap, category counts, clear moves |
| `forward_scores.csv` | every test day with all four scores, within-split ranks, category, clear-move flag |
| `watched_days.csv` | the days highlighted in the report and in the motif validation |
| `context_model_comparison.csv` | MAE, R², rank agreement for each split, target type and model |
| `context_ridge_coefficients.csv` | standardized ridge coefficients per split |
| `figures/current_vs_forward_scatter.png` | current vs forward score, coloured by category |
| `figures/forward_isolation_timeline.png` | forward and current scores over time with split cutoffs and deployment starts |
| `figures/hindsight_sources.png` | which piece of hindsight changes the rankings |
