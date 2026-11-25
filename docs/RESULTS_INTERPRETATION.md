# Results and Interpretation

All numbers are copied from files in `results/`, mainly `results/summary.json`,
`results/tables/*.csv` and `results/simulation/*.csv`. They are produced by
`scripts/run_analysis.py`, which is deterministic (seed 20250401 for the analysis bootstrap).
The design was pre-registered in `docs/RESEARCH_DESIGN.md` before any of these regressions
were run.

## Bottom line

Onion wholesale prices in the sampled APMCs fell **about 57% relative to 22 comparison
vegetables in the same markets and weeks** over the 26 weeks after the 20% onion export duty
was withdrawn (1 April 2025).

- The differential is more extreme than every placebo commodity (randomisation-inference
  p = 0.043, the smallest attainable with 22 placebos).
- It survives every cleaning, sample and window variation we pre-registered.
- It was not repeated at the same calendar dates in 2026.

**This is not an estimate of the effect of removing the export duty.** Removing an export
duty should, if anything, *raise* domestic onion prices. The observed differential has the
opposite sign. It begins in the announcement weeks, before the duty actually lapsed. It
coincides with the collapse in Bangladeshi demand for Indian onion (no imports from 2 March to
about 17 August 2025) and with large rabi arrivals.

The data show that onion prices collapsed relative to other vegetables during the period in
which the duty was removed. They cannot separate the duty's own effect from the concurrent
shocks. The most defensible statement is:

> The duty withdrawal did not prevent, and is not detectably associated with any offset to,
> a large relative fall in onion wholesale prices. Any positive effect of the withdrawal is
> not identified separately from the concurrent negative demand and supply shocks.

## 1. Sample

| | Onion (treated) | Comparison vegetables |
|---|---|---|
| Units (commodity × market) | 30 | 218 (22 commodities) |
| Markets | 30 | 17 |
| Unit-weeks, pre / post | 731 / 729 | 5,390 / 5,340 |
| Median weekly price, pre → post (Rs/quintal) | 3,100 → 1,230 | 2,500 → 2,250 |

Source: `results/tables/descriptive_groups_duty_withdrawal_2025.csv`.

- Window: 26 pre weeks (16 Sep 2024–16 Mar 2025) and 26 post weeks (31 Mar–28 Sep 2025).
  The two announcement weeks are excluded from the main estimate.
- Under the main specification (market×week FE), only **13 onion units** identify β: those
  in markets that also report vegetables (9 in Pune, 2 in Nashik — Nasik and Pimpalgaon
  Baswant — and 2 in Kolar).
- The 17 onion-only yards, including Lasalgaon and its sub-yards, are absorbed by their
  market×week effects. The specification that uses all 30 onion units (TWFE with unit and week
  FE) gives almost the same estimate.

## 2. Baseline estimates (`results/tables/primary_regressions.csv`)

| Specification | β (log points) | % effect | SE (unit-clustered) |
|---|---|---|---|
| (1) Pooled 2×2 OLS | −0.862 | −57.8% | 0.023 |
| (2) TWFE: unit + week FE | −0.864 | −57.9% | 0.024 |
| **(3) MAIN: unit + market×week FE** | **−0.852** | **−57.3%** | 0.046 |

**How to read β3 in the 2×2 model.** From the four cell means
(`primary_did_means.csv`):

- onion's mean log price fell by 0.873 from pre to post;
- the vegetables' mean log price fell by 0.012;
- the difference of these changes, −0.862, is β3.

β3 measures how much more onion fell than the comparison group. Read as a causal effect, it
would be the policy-induced change *only if* onion would otherwise have moved like the
vegetables. Section 5 explains why that is doubtful.

A log-point coefficient β corresponds to a percentage effect of 100·(e^β − 1). For example,
−0.852 corresponds to −57.3%.

## 3. Inference (`results/tables/primary_inference_comparison.csv`)

| Method | p-value | Notes |
|---|---|---|
| **Placebo-commodity RI, coefficient (primary)** | **0.043** | Onion is more extreme than all 22 placebos; 95% RI set [−1.264, −0.439] log points = [−71.8%, −35.6%]; 90% set [−1.238, −0.466] |
| Placebo-commodity RI, t-statistic | 0.043 | |
| Placebo-commodity RI, volatility-standardised | 0.043 | Onion's pre-period weekly volatility (0.066) is lower than most vegetables' (median 0.21), so standardising makes onion more extreme, not less |
| Cluster by unit / market / commodity / two-way | < 0.001 | Over-reject 7–15× in the Monte Carlo; shown for transparency |
| Wild cluster restricted bootstrap by market (Webb, B = 999) | < 0.001 | 0 of 999 draws; also over-rejects in the Monte Carlo |
| Wild cluster restricted bootstrap by commodity (Webb) | 0.187 | Unreliable with one treated cluster: never rejected in the Monte Carlo, even under τ = 0.10 |

The randomisation-inference set is wide, from about −36% to −72%. With 22 placebos and
volatile vegetable prices, even a 57% relative fall is only just at the edge of the placebo
distribution (`res_01_placebo_commodities_primary.png`). The largest placebo was drumstick at
−0.41; the onion estimate is about twice that.

## 4. Event study and pre-trends (`primary_event_study.csv`, `res_03_event_study_primary.png`)

| Bin (weeks vs 31 Mar 2025) | Estimate | RI p for the bin |
|---|---|---|
| [−28, −23] | +0.068 | 0.87 |
| [−22, −19] | +0.154 | 0.87 |
| [−18, −15] | +0.168 | 0.61 |
| [−14, −11] | −0.086 | 0.57 |
| [−10, −7] | +0.039 | 0.83 |
| [−6, −3] | 0 (reference) | — |
| **Announcement / anticipation [−2, −1]** | **−0.324** | 0.087 |
| [0, 3] | −0.586 | 0.087 |
| [4, 7] | −0.877 | 0.043 |
| [8, 11] | −0.849 | 0.087 |
| [12, 15] | −0.928 | 0.043 |
| [16, 19] | −0.784 | 0.087 |
| [20, 25] | −0.748 | 0.043 |

**Pre-trends.** All pre bins lie inside the placebo-commodity range. The RI pre-trend test
does not reject (p = 0.78). The unit-clustered Wald test does reject (p = 3×10⁻⁶), but the
Monte Carlo shows that this test over-rejects heavily in this design. Onion's
pre-period wobbles (a relative rise in Nov–Dec 2024 and a fall in Dec–Jan) are of ordinary
vegetable size.

**In-time placebos.** All 11 fake event dates in the pre-period give negative estimates
(−0.023 to −0.178), with a mean absolute value of 0.099. None comes close to −0.852
(`primary_placebo_dates.csv`).

The relative fall is therefore sharp and concentrated at the event date, not a continuation
of a smooth pre-trend. But it **starts in the announcement weeks (−0.32)**, before the duty
lapsed. EDA figure `eda_05_treated_vs_control_primary.png` shows onion breaking away from the
vegetables in the first half of March 2025, around the time Bangladesh's imports stopped
(2 March). Part of that early-March break falls inside the reference bin, which, if anything,
makes the post coefficients *understate* the full relative fall.

## 5. Is it seasonality? Placebo year 2026 (`res_05_event_study_2025_vs_placebo_2026.png`)

| | Estimate | RI p |
|---|---|---|
| 2025 (policy year) | −0.852 | 0.043 |
| 2026 (same calendar dates, no duty change) | **+0.358** (+43%) | 0.29 |
| 2025 − 2026 (seasonality-differenced) | −1.210 | 0.048 (J = 20); RI 95% set [−2.08, −0.34] |

In 2026 onion did **not** fall relative to the vegetables after April. It rose, especially
from July. A generic "onion always collapses relative to vegetables after the rabi harvest"
story does not fit. The 2025 collapse was specific to 2025.

That is consistent with the 2025-specific shocks: the Bangladesh import stop, a large 2025
rabi crop, and the price drop that had already begun. It is also consistent with a 2025
policy effect, but only a *negative* one, which economic theory does not predict for duty
removal.

## 6. Robustness (`robustness_summary.csv`, `res_07_robustness_forest_primary.png`)

| Check | β | RI p |
|---|---|---|
| Main | −0.852 | 0.043 |
| R1a potato only | −0.606 | n/a (no placebos) |
| R1b potato + tomato | −0.708 | 0.33 (min. attainable 0.33) |
| R1c leave-one-commodity-out (22 fits) | −0.836 to −0.864 | — |
| R2a ±13 weeks | −0.743 | 0.087 |
| R2b ±8 weeks | −0.748 | 0.087 |
| R2c post weeks 0–19 / 20–25 | −0.866 / −0.806 | — |
| R4a level (Rs/quintal) | −1,825 | 0.13 |
| R4b log min / log max price | −0.916 / −0.823 | 0.043 / 0.043 |
| R4c outliers kept | −0.839 | 0.043 |
| R4d winsorised | −0.849 | 0.043 |
| R5a exclude Nashik | −0.825 | 0.043 |
| R5b exclude Kolar | −0.867 | 0.048 |
| R5c exclude private markets | −0.852 | 0.043 |
| R5d coverage ≥ 80% | −0.871 | 0.045 |
| R7a/b anticipation as post / pre | −0.820 / −0.826 | 0.043 / 0.043 |
| R8 conflicting duplicates dropped | −0.851 | 0.043 |
| R9 daily frequency | −0.858 | 0.043 |
| **R10 commodity-specific linear pre-trends removed** | **−0.693** | **0.39** |
| R11 TWFE / pooled | −0.864 / −0.862 | 0.043 / — |

**Read-across.** The size of the relative fall is very stable across data choices:

- cleaning: outliers, duplicates, winsorising;
- samples: excluding Nashik, Kolar or private markets, stricter coverage;
- frequency: daily instead of weekly;
- fixed-effect structure.

Three checks weaken the *statistical* case:

- **R10 (linear pre-trends removed):** detrending every commodity on its pre-period
  enlarges the placebo spread, and onion is no longer unusual (p = 0.39). The real
  estimate stays large, at −0.69.
- **R2a/b (short windows):** RI p = 0.087.
- **R4a (levels):** RI p = 0.13. High-priced vegetables have large rupee swings.

The R2c split shows that the differential barely changes after the Bangladesh imports
resumed (−0.81 in weeks 20–25 vs −0.87 before). The Bangladesh pause therefore cannot be the
whole story. Lower-frequency forces matter too, such as the size of the 2025 rabi crop.

## 7. Differential exposure: Nashik (triple difference)

Onion × Nashik × Post, with unit, market×week and commodity×week FE
(`summary.json → differential_exposure`):

- θ = −0.228 (−20%). Unit-clustered p = 0.006 and market-clustered p = 0.010.
- Wild bootstrap by market (34 clusters): p = 0.12. RI over 16 vegetables observed in both
  Nashik and other districts: p = 0.12.

Nashik onion fell somewhat more than Pune/Kolar onion relative to vegetables. That is the
direction expected if the export-hub district was hit harder by the export-demand collapse.
It is **not distinguishable from vegetable placebos**, and it rests on only two identifying
Nashik onion markets.

## 8. Secondary design: 13 Sep 2024 duty cut (40% → 20%, MEP removed)

- Main specification: +0.429 (+53.6%), unit-clustered p < 0.001.
- **RI p = 0.12** (J = 24); the RI 95% set [−0.09, +0.95] includes 0. The t-based RI gives
  p = 0.04.
- **RI pre-trend test p = 0.08**, which fails the pre-registered 0.10 threshold.
  The clustered Wald test strongly rejects (p ≈ 10⁻³²).

Onion was already rising relative to vegetables through the pre-period (May–Aug 2024, as
kharif-lean-season prices climbed), so parallel trends is not credible. **No reliable evidence**
(`res_06_event_study_secondary.png`).

## 9. Applying the pre-registered interpretation rule

| Condition | Result |
|---|---|
| (i) Placebo-commodity RI p ≤ 0.10 | Yes (0.043) |
| (ii) RI pre-trend test not rejected at 0.10 | Yes (p = 0.78) |
| (iii) Placebo-year estimate not of similar sign and at least half the magnitude | Yes (+0.36 vs −0.85) |

All three hold, so under the rule we report **evidence of a differential change in onion
prices associated with the duty-withdrawal period**. Consistent with the rule's own caveat,
this is an association that bundles the duty withdrawal with the concurrent shocks listed
in the design (§9 of `RESEARCH_DESIGN.md`).

We add one interpretive point, which is not a change to the design. The rule was written
expecting a positive effect from duty removal. The sign we found is negative. A negative
differential of this size is not a plausible effect of removing an export duty. It is the
signature of the confounders: lost export demand and abundant rabi supply. The duty's own
effect is not identified.

## 10. Effect size in context

- A 57% relative fall corresponds to the onion median moving from about Rs 3,100 to about
  Rs 1,230/quintal, while the vegetables were roughly flat (2,500 → 2,250).
- At that magnitude, a modest positive effect of the duty withdrawal, such as a few percent
  from regained export competitiveness, would be impossible to see. The 95% RI set is
  36 percentage points wide.
- The design has power only against very large effects. The Monte Carlo shows 71% power
  against τ = 0.10 in a stylised panel whose commodity×week shocks (stationary SD 0.056) are
  much smaller than the real vegetables' (median pre-period SD 0.21). Real-data power
  against a 10% effect is therefore far lower.

## 11. Limitations

1. **One treated commodity.** Inference rests on exchangeability with 22 vegetables. The
   p-value cannot go below 0.043.
2. **Confounded timing.** The Bangladesh import stop, rabi arrivals and buffer procurement
   overlap the event, and the market×week FE cannot remove onion-specific shocks.
3. **Comparison group.** Vegetables have different supply calendars. Parallel trends
   cannot be tested for the post period, and the 2026 placebo shows onion-versus-vegetable
   gaps of ±0.4 or more arise without any policy.
4. **Thin identification within markets.** Only 13 onion units are in markets that also
   report vegetables. The export-hub yards drop out of the main specification, although the
   TWFE specification with all 30 units agrees.
5. **Coverage.** Reporting days per week fell between pre and post for both groups. The
   FAQ→Local grade relabelling happened inside the pre-period. The April 2024 gap rules out
   the May 2024 event. Bengaluru has no pre-period.
6. **Units of measure** are inferred, since Agmarknet has no unit column. Commodities with
   mixed or per-bundle units are excluded.
7. **External validity.** Three districts of Maharashtra and Karnataka, wholesale APMC prices
   only. The results say nothing about retail prices, farm-gate prices outside APMCs, or
   export volumes.
