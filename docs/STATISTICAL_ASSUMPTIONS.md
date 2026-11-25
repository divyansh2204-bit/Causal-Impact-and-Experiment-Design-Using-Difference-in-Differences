# Statistical Assumptions

Every assumption below is needed for the main estimate to be read as a causal effect of the
1 April 2025 duty withdrawal. For each one, the table says how plausible it is here and what
evidence the project produces about it.

## 1. Estimand

The estimand is the **ATT**: the average, over the 26 post weeks (31 Mar–28 Sep 2025) and over
onion units in the sample, of

`E[ log P_it(withdrawal) − log P_it(no withdrawal) | onion ]`.

The second term is the counterfactual log price onion would have had without the policy. It is
never observed. DiD replaces it with onion's own pre-period level plus the change experienced
by the comparison vegetables in the same markets and weeks.

## 2. Identifying assumptions

| # | Assumption | Formal content | Plausibility here | Evidence produced |
|---|------------|----------------|-------------------|-------------------|
| A1 | **Parallel trends** | Absent the policy, onion's log price would have changed by the same amount as the comparison vegetables' in the same market and week. | **Weak.** Onion has its own supply calendar (late-kharif and rabi arrivals in Feb–May) and its own export-demand shocks. | Event-study pre bins; joint pre-trend test (clustered Wald and RI); in-time placebo dates; placebo year 2026; trend-adjusted estimate (R10). |
| A2 | **No anticipation** beyond the modelled window | Prices do not react before the announcement (22 Mar 2025). | Reasonable before 22 Mar, since the decision was not public. Behaviour may change between announcement and effect (e.g. exporters waiting for the duty to lapse). | A separate anticipation bin [−2, −1]; robustness checks R7a and R7b. |
| A3 | **No concurrent onion-specific shocks** (exclusion) | Nothing else hit onion relative to the vegetables at the same date. | **Violated.** Bangladesh imported no Indian onion from 2 Mar to about 17 Aug 2025. The rabi harvest arrived, and PSF buffer procurement took place in 2025. | Cannot be tested away. Disclosed; the post window is split at the Bangladesh resumption (R2c); Nashik is excluded (R5a). |
| A4 | **SUTVA / no spillovers** | Comparison vegetables' prices are unaffected by onion's treatment. | Plausible to first order: vegetables are weak substitutes for onion. Onion green and garlic are excluded. | Leave-one-commodity-out (R1c); alternative control groups (R1a/b). |
| A5 | **Stable composition** | The units and quality mix observed do not change because of treatment. | Moderate risk. Variety/grade mix and reporting days differ between pre and post (mean days per week 3.9 → 2.9 for onion). | Median-based daily prices; coverage rule; stricter coverage (R5d); daily-frequency estimate (R9). |
| A6 | **Functional form** | Parallel trends hold in logs (proportional changes). | Logs are natural for prices. The level version needs a different parallel-trends assumption. | Level outcome (R4a); min/max prices (R4b). |

**Market×week fixed effects** relax A1. Anything common to all commodities in one market in
one week is removed: weather, holidays, closures, transport, local demand, and reporting
changes such as the FAQ→Local grade relabelling in Jan–Feb 2025. They cannot remove shocks
specific to onion. A1 is therefore the assumption that onion-specific shocks are, on average,
no different from vegetable-specific shocks except for the policy.

## 3. Why not a staggered-adoption estimator

Each candidate policy is national with a single effective date. Every treated unit (onion in
every market) starts treatment in the same week, and comparison units are never treated in
the window. With one adoption date:

- the TWFE coefficient is the 2×2 DiD (Goodman-Bacon 2021, with one timing group and no
  "already-treated" comparisons);
- there are no forbidden comparisons and no negative weights;
- Callaway–Sant'Anna, Sun–Abraham and de Chaisemartin–D'Haultfœuille estimators reduce to the
  same comparison.

Dynamic heterogeneity is handled by the event study, which uses never-treated controls and
a single date, so the Sun–Abraham contamination problem does not arise.

## 4. Inference assumptions

### 4.1 The core problem: one treated cluster

Treatment varies at the **commodity** level, and only one commodity is treated.

- Any shock that hits onion in every market in the same week (a commodity×week shock: export
  demand, national arrivals) is perfectly correlated across all 30 onion units. It is
  indistinguishable from the treatment.
- Cluster-robust variance estimators need many clusters *of the treatment-assignment level*.
  With one treated cluster, the treated cluster's residuals are nearly orthogonalised away,
  and the standard error is far too small (Conley & Taber 2011; MacKinnon & Webb 2017, 2018).
- Clustering by unit or market treats the 30 onion units as independent, so it ignores the
  common onion shocks. Two-way clustering by week helps only partly.

**Monte Carlo evidence** (`results/simulation/`, simulated panels mimicking this design: one
treated commodity, 22 controls, 30 markets, AR(1) commodity×week shocks). True rejection
rates at a nominal 5% under H0 (τ = 0), 200 replications:

| Method | Size at 5% |
|--------|-----------|
| IID SEs | 0.73 |
| Cluster by commodity | 0.64 |
| Cluster by unit | 0.59 |
| Wild cluster restricted bootstrap, by market | 0.57 |
| Cluster by market | 0.56 |
| Two-way cluster (unit, week) | 0.37 |
| **Placebo-commodity RI (coefficient)** | **0.04** |
| Placebo-commodity RI (t) | 0.03 |
| Placebo-commodity RI (volatility-standardised) | 0.03 |
| Wild cluster restricted bootstrap, by commodity | 0.00 (never rejects; power 0 too) |

The RI 95% confidence set covered the true τ in 96% of replications. Every
conventional method over-rejects by a factor of 7–15.

### 4.2 Assumptions behind the primary inference (placebo-commodity RI)

- **Exchangeability / similar shock distributions.** Under H0, onion's DiD estimate is a draw
  from the same distribution as the estimates obtained by pretending each vegetable was
  treated. This fails if onion is intrinsically more volatile. Two variants address that:
  - the **t-statistic** version partly adjusts with each commodity's own unit-clustered SE;
  - the **volatility-standardised** version divides by each commodity's pre-period
    weekly-residual SD.

  In the primary design onion's pre-period volatility (0.066) is lower than most vegetables'
  (median 0.21). Onion is not a more volatile series being compared with calmer ones, and all
  three versions give the same p-value.
- **Granularity.** With J = 22 placebos the smallest attainable two-sided p is
  1/23 ≈ 0.043. The test cannot deliver p < 0.04 however large the effect, so "p = 0.043"
  means "more extreme than every placebo".
- **The test is about the sharp null of no differential change.** A rejection says onion
  moved unusually relative to vegetables. It does **not** say *why*; that is assumption A3.

### 4.3 Placebo dates and placebo year

- *In-time placebos* use pre-period data only. Fake event weeks k ∈ [−20, −10] leave at
  least 8 weeks on either side. They check whether onion-versus-vegetable gaps of this size
  arise in ordinary weeks.
- *Placebo year* (same calendar dates in 2026, when no export duty changed) checks whether
  the April pattern is generic onion seasonality. It is imperfect: 2026 had its own shocks
  (Bangladesh stopped issuing permits around Jan 2026; PSF procurement from 15 May 2026).

### 4.4 Event-study pre-trend tests

The joint Wald test on pre bins uses unit-clustered variances. It inherits the
over-rejection above, so the RI analogue (onion's Wald statistic ranked among the placebo
commodities' Wald statistics) is the pre-registered decision statistic.

### 4.5 Serial correlation

Weekly prices are strongly autocorrelated (Bertrand, Duflo & Mullainathan 2004).

- All clustered variances cluster at least at the unit level, so they allow arbitrary serial
  correlation within a commodity-market series.
- RI is valid under any serial correlation that is common in form across commodities,
  because it re-uses whole commodity histories.

## 5. Differential-exposure (triple-difference) design

It adds commodity×week FE, so national onion shocks such as the Bangladesh pause are
differenced out, and compares Nashik onion with Pune/Kolar onion relative to vegetables. The
extra assumption is that Nashik onion would have tracked Pune/Kolar onion absent the export
change.

Inference: the treatment now varies at the market (district) level, so market clustering
(34 clusters) and a wild bootstrap by market are more defensible. They are still checked
against placebo commodities.

Under market×week FE only the two Nashik markets that also report vegetables (Nasik and
Pimpalgaon Baswant) identify the Nashik contrast. The export-hub yards (Lasalgaon, Lasalgaon
sub-yards, Yeola and others) report only onion and are absorbed. This design is therefore
thin.

## 6. Data-quality assumptions

- **Modal price** reflects the typical transaction price of the reported variety/grade. Taking
  the median across reports and days limits the influence of odd lots.
- **The alias merges are correct.** Each merge is backed by whitespace/affix rules or by
  identical prices on overlapping keys. Uncertain names are not merged.
- **Missingness is unrelated to potential outcomes, conditional on the fixed effects.** It is
  partly checked by the stricter coverage rule (R5d) and by the daily-frequency estimate (R9).
