# Research Design (pre-registration)

**Status:** pre-registered on 2026-11-25, before any outcome regression was estimated.
Committed with the message *"Pre-register research design"*. Any later change is recorded
in [§12 Deviations](#12-deviations-from-the-pre-registered-design) with its date and reason.

**What had been done before this document was written** (disclosed so the reader can judge
how much the design could have been shaped by the data):

- Structural profiling of all seven raw files: row counts, date ranges, market names, grade
  labels, commodity spellings, duplicates, price validity flags and the April 2024 coverage gap
  (`results/profiling/`).
- Pooled descriptive price summaries per commodity (medians/min/max), used only to detect unit
  problems and set outlier rules.
- Construction of the event panels and the coverage-based sample rule (data availability only).

**What had *not* been done:** no treated-versus-comparison trend plot, no pre/post comparison
of onion against any comparison commodity, and no DiD, TWFE or event-study regression of any
kind. The choice of intervention below is based on the eight selection criteria, not on results.

---

## 1. Question

Did withdrawing India's 20% onion export duty (effective 1 April 2025) change wholesale onion
prices in APMC markets of Nashik, Pune (Maharashtra) and Kolar (Karnataka), relative to what
they would have been without it?

Economic expectation (stated for interpretation; **the test is two-sided**): an export duty
lowers the price exporters can pay at home. Removing it should raise domestic wholesale onion
prices relative to a no-change counterfactual, all else equal. The government's stated reason
was to ensure "remunerative prices to farmers" as rabi arrivals were pushing mandi prices down
[S6]. Removing it therefore had an expected positive effect on onion prices.

## 2. Candidate interventions and selection criteria

### 2.1 Selection criteria (fixed before scoring)

| # | Criterion | What "satisfied" (2) means here |
|---|-----------|--------------------------------|
| C1 | Documented intervention timing | Official notification with an exact effective date |
| C2 | Identifiable treatment group | The commodity/markets the policy acts on are unambiguous |
| C3 | Credible comparison group | Units plausibly on the same price path absent the policy, and not themselves treated |
| C4 | Sufficient pre-intervention observations | ≥ 20 clean weekly observations under a single stable policy regime |
| C5 | Sufficient post-intervention observations | ≥ 20 weekly observations before the next policy change or data break |
| C6 | Consistent outcome data | No coverage gap, unit change or naming break inside the window |
| C7 | Low spillover risk | Comparison units are not materially affected by the policy |
| C8 | Low risk of concurrent confounding policies/shocks | No other onion-specific shock at or near the date |

Scores: 0 = fails, 1 = partially satisfied / manageable with stated assumptions, 2 = satisfied.

### 2.2 Candidates considered

| Candidate | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | Total /16 |
|-----------|----|----|----|----|----|----|----|----|-----------|
| A. Export ban imposed, 8 Dec 2023 | 2 | 2 | 1 | 0 | 2 | 0 | 1 | 1 | 9 (infeasible: no pre-period) |
| B. Ban lifted, MEP USD 550/t + 40% duty, 4 May 2024 [S1–S3] | 1 | 2 | 1 | 0 | 1 | 0 | 1 | 0 | **6** |
| C. Duty cut 40%→20% and MEP removed, 13 Sep 2024 [S4, S5] | 2 | 2 | 1 | 1 | 1 | 1 | 1 | 0 | **9** |
| D. 20% duty withdrawn, effective 1 Apr 2025 (Notif. 19/2025-Customs, 22 Mar 2025) [S6–S8] | 2 | 2 | 1 | 2 | 2 | 2 | 1 | 0–1 | **12–13** |
| E. Buffer-stock retail sale at Rs 35/kg from 5 Sep 2024 [S9] | 2 | 0 | 0 | 1 | 1 | 1 | 1 | 0 | 6 |
| F. APMC market renaming, Nov 2025 | — | — | — | — | — | — | — | — | not an economic intervention (a reporting change; handled as a data issue) |
| G. Bangladesh stops importing Indian onion, after 2 Mar 2025 [S10] | 0 | 2 | 1 | 2 | 1 | 2 | 1 | 0 | 9 (not an Indian policy; no official date; private importer behaviour) |

**Scoring rationale.**

- **A (Dec 2023 ban):** the raw data start on 1 Jan 2024. There is no pre-period, so it cannot be estimated.
- **B (May 2024 lift):** C1 = 1 because the regime changed gradually before the formal lift. The ban
  was extended indefinitely on 22 Mar 2024, government-to-government export quotas were
  announced in March 2024 (64,400 t to Bangladesh and the UAE) and on 27 Apr 2024 (99,150 t
  to six countries, plus 2,000 t of white onion) [S11]. A 40% duty was imposed on 3–4 May,
  the same day as the lift [S2, S3]. C4 = 0 and C6 = 0 because the pre-period (1 Jan–3 May 2024)
  is only about 17 weeks and ends in the **April 2024 coverage gap**: Nashik reported 38.5% of
  its usual rows (onion 24%), with near-zero reporting on 14, 16–18 and 20–21 Apr 2024
  (`results/profiling/april_2024_gap.csv`). The weeks immediately before the event are
  therefore the worst-measured. C8 = 0: the 2024 general election (model code of conduct
  16 Mar–6 Jun 2024; Nashik polled 20 May) and the rabi harvest peak coincide with the event.
  Election Commission approval was reportedly obtained before the lift [S3].
- **C (Sep 2024 cut):** the pre-regime (40% duty and MEP, 6 May–1 Sep 2024) gives only 17
  clean weeks (C4 = 1). Two changes are bundled (duty cut and MEP removal). The buffer-stock
  retail sale began on 5 Sep 2024, eight days before [S9]. The Maharashtra assembly election
  (model code of conduct from 15 Oct, poll 20 Nov 2024) and kharif arrivals (Oct–Nov) fall in
  the post window (C8 = 0). Grade labels switch from FAQ to Local in Jan–Feb 2025 at the end of
  the post window (C6 = 1).
- **D (Apr 2025 withdrawal):** a single official notification with an exact effective date
  (C1 = 2). Its 10-day announcement lead (22 Mar) is handled as an explicit anticipation window.
  It allows 26 clean pre weeks under one regime (the 20% duty, 16 Sep 2024–16 Mar 2025) and
  26 post weeks (31 Mar–28 Sep 2025) with no further onion export-policy change that we could
  find. The window avoids the April 2024 gap and ends before the Nov 2025 market renaming.
  The FAQ→Local grade relabel (Jan–Feb 2025) lies inside the pre-period. It is a market-wide
  reporting change that the market×week fixed effects absorb, so C6 = 2 with that caveat.
  **C8 is weak:**
  1. the rabi harvest arrives March–May, so onion has its own strong seasonality at exactly
     this date;
  2. Bangladesh, a major destination, imported no Indian onion between 2 Mar and about
     17 Aug 2025 [S10]. That demand shock pushes in the opposite direction to the duty
     withdrawal and cannot be separated from it;
  3. the government's Price Stabilisation Fund bought onion for its buffer in 2025, with a
     target of 0.3 Mt, concentrated in Nashik [S12].
  C8 is scored 0–1 because (1) can be checked with a placebo year, but (2) and (3) cannot be
  separated from the policy.
- **E (buffer retail sale):** operates through retail outlets in consuming cities, not through
  the sampled wholesale markets, and has no market-level treatment variation.
- **C3 and C7 (all onion candidates):** export policies are **national**, so there is no
  untreated onion market. The comparison must be other commodities in the same markets
  (C3 = 1: different crops have different supply seasonality). Spillovers into other
  vegetables through substitution in consumption or shared transport and labour are plausible
  but second-order (C7 = 1). Close substitutes (onion green, garlic) are excluded from the
  comparison pool for this reason.

### 2.3 Decision

- **Primary design: candidate D**, the 1 April 2025 duty withdrawal. It has the highest
  score, and the score does not depend on any result.
- **Secondary design (reported regardless of result): candidate C**, the 13 Sep 2024 cut,
  estimated with the identical pipeline. It is a replication of the method on a second event
  with weaker identification.
- **Rejected: A** (no pre-period) and **B**. B fails on data quality, regime purity and
  confounding: the April 2024 gap falls exactly in its final pre-weeks. B is not estimated as
  a treatment effect, though its coverage is shown descriptively.

**Plain statement of identification strength.** Even for D, identification is *weak to
moderate*. The design can show whether onion prices moved differently from comparison
vegetables in the same markets and weeks after 1 April 2025. It cannot separate the duty
withdrawal from the contemporaneous Bangladesh import pause or the 2025 buffer procurement.
Estimates will be reported as **associations under the stated assumptions**, not as clean
causal effects of the duty withdrawal alone.

## 3. Data, unit of observation, outcome

- **Source:** Agmarknet "Variety-wise Daily Market Prices" (data.gov.in), files in `data/raw/`
  (not redistributed). Districts used: Nashik, Pune, Kolar. **Bengaluru is excluded:** its file
  contains no observations before 2026-04-01, so it has no pre-period for any candidate.
- **Cleaning:** see `docs/ARCHITECTURE.md` and `results/profiling/cleaning_audit.csv`.
  - Markets are mapped through the explicit alias table `configs/market_aliases.csv`;
    uncertain names are kept unmerged.
  - Commodities are keyed by `Commodity_Code`.
  - Only Rs/quintal commodities are used; leafy vegetables and radish (per-bundle or mixed
    units) are excluded, so units are never mixed.
  - Rows are excluded if any price is ≤ 0, min > max, the modal price lies outside
    [min, max], or the modal price is < Rs 100/quintal.
  - Outliers are excluded where |log(modal / commodity-district-month median)| > ln 5.
  - Exact duplicates are dropped. Conflicting duplicates (same market × commodity × variety
    × grade × date) are replaced by their median and flagged.
  - Nothing is imputed.
- **Unit of observation:** commodity × canonical market × week (weeks start Monday). A
  commodity-market pair is a *unit* `i`; market `m(i)`; week `t`.
- **Outcome:** `Y_it = log(P_it)`, where `P_it` is the weekly median of daily modal prices.
  Each daily price is the median modal price across that day's variety/grade reports, in
  Rs/quintal. Effects are reported as log points and as % = 100·(exp(β) − 1).
- **Sample rule (data availability only):** a unit enters if it is observed in ≥ 60% of pre
  weeks **and** ≥ 60% of post weeks. A commodity enters only with ≥ 3 eligible units.
  Unobserved weeks are left missing, so the panel is unbalanced.

## 4. Treatment and comparison groups

- **Treated:** onion (`Commodity_Code` 23), all varieties, in every eligible market.
  `Treatment_i = 1` for onion units.
- **Comparison pool (fixed ex ante):** the eligible commodities are the vegetables with
  `comparison_eligible = True` in `configs/commodities.csv`: all Rs/quintal vegetables except
  onion, onion green and garlic. The realised pool is whatever passes the coverage rule
  (`results/tables/sample_composition_duty_withdrawal_2025.csv`). At registration it is
  22 comparison vegetables with 218 units, against 30 onion units.
- **Excluded from the comparison pool, with reasons:**
  - cereals, pulses, oilseeds and sugar products: separate trade-policy regimes, e.g. rice
    export rules and pulse import duties;
  - fruits and flowers: different markets and units;
  - livestock: priced per head;
  - onion green and garlic: substitutes or the same crop, a spillover risk.

## 5. Event and estimation windows (primary design D)

| Element | Dates (week-start Mondays) | Event time (weeks) |
|---------|---------------------------|--------------------|
| Pre-period | 16 Sep 2024 – 10 Mar 2025 (26 weeks; first full week after the 13 Sep 2024 cut, so one duty regime) | −28 … −3 |
| Announcement / anticipation | weeks of 17 Mar and 24 Mar 2025 (announcement Sat 22 Mar) | −2, −1 |
| Post-period | 31 Mar 2025 – 22 Sep 2025 (26 weeks; ends before the Nov 2025 renaming) | 0 … 25 |

Anticipation weeks are **excluded** from the main 2×2 and TWFE estimates. They are estimated
as their own bin in the event study.

Secondary design C: pre 6 May–26 Aug 2024 (17 weeks), anticipation/transition weeks of 2 and
9 Sep 2024, post 16 Sep 2024–6 Jan 2025 (17 weeks).

Placebo year (seasonality check for D): identical calendar windows shifted 52 weeks (event
week 30 Mar 2026). We found no onion export-duty change at that date. That window has its own
confounders, listed in §9.

## 6. Estimating equations

**(1) Basic 2×2 DiD (pooled OLS):**

`Y_it = α + β1·Treatment_i + β2·Post_t + β3·(Treatment_i × Post_t) + ε_it`

β3 is the difference between the onion pre-to-post change and the comparison pre-to-post
change. Under parallel trends, it equals the average effect on the treated over the post
window.

**(2) TWFE with unit and week fixed effects:**

`Y_it = α_i + λ_t + β·(Treatment_i × Post_t) + ε_it`

**(3) MAIN SPECIFICATION: unit FE plus market × week FE:**

`Y_it = α_i + λ_{m(i),t} + β·(Treatment_i × Post_t) + ε_it`

The market×week effects absorb anything common to all commodities in one market in one week:
local weather, holidays, market closures, strikes, reporting changes such as the FAQ→Local
relabel, and transport costs. β is identified only from within-market, within-week
differences between onion and comparison vegetables.

Treatment timing is **common** (one national date), and the comparison units are never
treated. There is no staggered adoption, so TWFE has no "forbidden comparisons" and no
negative-weighting problem. Staggered-adoption estimators (Callaway–Sant'Anna,
Sun–Abraham, de Chaisemartin–D'Haultfœuille) would reduce to the same 2×2 comparison and are
not needed. This is documented in `docs/STATISTICAL_ASSUMPTIONS.md`.

**(4) Event study (same FE as the main specification):**

`Y_it = α_i + λ_{m(i),t} + Σ_{b ≠ ref} δ_b·(Treatment_i × 1[event_time_t ∈ b]) + ε_it`

- Bins are 4 weeks wide. The reference bin is [−6, −3], the last four weeks wholly before the
  announcement.
- Pre bins: [−28,−23] (the leading stub is merged in), [−22,−19], [−18,−15], [−14,−11], [−10,−7].
- Anticipation bin: [−2,−1].
- Post bins: [0,3], [4,7], [8,11], [12,15], [16,19] and [20,25] (the trailing stub is merged in).
- Weekly (unbinned) coefficients are shown as a supplementary figure.

**Secondary (differential exposure, design D):**

`Y_it = α_i + λ_{m(i),t} + μ_{c(i),t} + θ·(Onion_i × Nashik_m × Post_t) + ε_it`

This adds commodity×week FE and compares onion in Nashik district, the export-oriented hub
that includes Lasalgaon and Pimpalgaon, with onion in Pune and Kolar, net of the same
comparison for the vegetables. θ > 0 would be consistent with export exposure mattering. It
rests on the extra assumption that Nashik onion would otherwise have tracked Pune/Kolar
onion, relative to vegetables.

## 7. Inference

Treatment varies at the commodity level, and there is **exactly one treated commodity**.
Cluster-robust standard errors clustered by commodity are unreliable here: with one treated
cluster they badly over-reject, because the treated cluster's residuals dominate the variance
estimate (Conley & Taber 2011; MacKinnon & Webb 2017, 2018). The **primary inference** is
therefore permutation-based. All of the following are reported:

1. **Primary p-value: placebo-commodity randomisation inference.**
   - Re-estimate the main specification once per comparison commodity `j`, treating `j` as
     "treated" in a sample without onion (J = number of comparison commodities).
   - Two-sided p-value: `p = (1 + #{j : |β_j| ≥ |β_onion|}) / (J + 1)`. With J = 22 the
     smallest attainable p is 1/23 ≈ 0.043.
   - A version based on the t-statistic is also reported (unit-clustered t, which partially
     adjusts for differing volatility across commodities, as in Ferman & Pinto 2019).
   - A 90% and 95% randomisation-inference confidence set is obtained by test inversion:
     shift the onion outcome by `β0` and recompute the rank over a grid of `β0`.
2. **Placebo dates (in-time placebos).** Re-estimate the 2×2/TWFE contrast with fake event
   weeks inside the pre-period, using pre-period data only, with at least 8 weeks either side.
   Report the distribution and where the real estimate falls in it.
3. **Placebo year.** The same specification at the same calendar date in 2026.
4. **Cluster-robust SEs (reported, with caveats).**
   - Clustering by unit (commodity × market): accounts for within-unit serial correlation;
     assumes independence across markets within a commodity.
   - By market: accounts for market-wide shocks.
   - By commodity: G = 23 with one treated, flagged as unreliable.
   - Two-way by unit and week: accounts for common weekly shocks.
   - Conventional IID SEs appear only in the clustering-sensitivity table, labelled "not
     valid, for comparison only".
5. **Wild cluster restricted (WCR) bootstrap.**
   - Clustered by commodity, Webb six-point weights, B = 999. Reported with the warning that
     it is unreliable with one treated cluster (MacKinnon & Webb 2017).
   - Also clustered by market, where both treated and comparison units exist in every cluster.
6. **Pre-trend diagnostics.**
   - Joint Wald test that all pre bins equal 0 (unit-clustered).
   - A randomisation-inference version: rank of onion's pre-trend Wald statistic among the
     placebo commodities.

**Pre-specified interpretation rule.** We describe the estimate as "evidence of a differential
change in onion prices associated with the duty withdrawal" only if all three hold:
(i) the placebo-commodity RI p ≤ 0.10; (ii) the pre-trend RI test does not reject at 0.10;
(iii) the placebo-year estimate is not of similar sign and magnitude, i.e. it is not within
half of the main estimate. Otherwise we report "no reliable evidence". Under any outcome, the
estimate is described as an association that bundles the duty withdrawal with the concurrent
shocks in §9. We do not choose among specifications after seeing results. The main
specification above is the headline number.

## 8. Planned robustness checks

| ID | Check | Why it is meaningful here |
|----|-------|---------------------------|
| R1a | Comparison = potato only | Bulk, storable staple traded by the same commission agents |
| R1b | Comparison = potato + tomato | Onion's usual "TOP" basket partners |
| R1c | Leave-one-commodity-out (22 re-estimates) | No single control drives β |
| R2a | Window ±13 weeks | Less exposure to later shocks (Bangladesh resumes about week 20) |
| R2b | Window ±8 weeks | Short-run response |
| R2c | Post window split: weeks 0–19 vs 20–25 | Bangladesh import pause ends at about week 20 |
| R3a | Placebo dates in the pre-period | Section 7.2 |
| R3b | Placebo year 2026 and the difference "2025 − 2026" (a triple difference) | Separates onion's own rabi seasonality |
| R3c | Placebo commodities | = the primary RI (Section 7.1) |
| R4a | Outcome in levels (Rs/quintal) | Functional form |
| R4b | Log of weekly median *minimum* price and *maximum* price | Price-band sensitivity |
| R4c | Outliers not removed (only impossible values dropped) | Sensitivity to the cleaning rule |
| R4d | Log price winsorised at the 1st/99th percentile within commodity | Tail influence |
| R5a | Exclude Nashik district | Buffer procurement was concentrated there (contamination) |
| R5b | Exclude Kolar (Karnataka) | Different state and season |
| R5c | Exclude private (non-APMC) markets | Different reporting practices |
| R5d | Stricter coverage rule (≥ 80% of weeks) | Composition sensitivity |
| R6 | Clustering sensitivity (Section 7.4–7.5) | Inference robustness |
| R7a | Anticipation weeks counted as post | Timing |
| R7b | Anticipation weeks counted as pre | Timing |
| R8 | Conflicting duplicates dropped rather than median-merged | Cleaning sensitivity |
| R9 | Daily frequency instead of weekly | Aggregation sensitivity |
| R10 | Onion-specific linear pre-trend extrapolated (trend-adjusted DiD) | Robustness to a linear differential trend |
| R11 | Spec (2) unit + week FE and spec (1) pooled 2×2 | Fixed-effect structure |

## 9. Threats to identification and how each is addressed

| Threat | Direction (expected) | Handling |
|--------|---------------------|----------|
| Rabi harvest seasonality (onion arrivals peak Mar–May) | Lowers onion prices after 1 Apr regardless of policy, so the bias is negative | Placebo year 2026 (R3b), event-study dynamics |
| Bangladesh stopped importing Indian onion after 2 Mar 2025, resuming about 17 Aug 2025 [S10] | Lowers export demand, so the bias is negative; cannot be separated from the policy | Disclosed; R2c splits the post window at the resumption |
| PSF buffer procurement 2025 (target 0.3 Mt, much of it in Nashik) [S12] | Raises onion prices, so the bias is positive | R5a (exclude Nashik); disclosed |
| Announcement 22 Mar 2025 (10 days before effect) | Anticipation | Explicit anticipation bin; R7a/b |
| FAQ→Local grade relabelling (Jan–Feb 2025) | Reporting change | Market×week FE; event-study pre bins |
| Substitution / spillovers into comparison vegetables | Small; would bias β towards zero if vegetable demand rose | Close substitutes excluded; R1 alternative controls |
| Placebo year 2026 confounders: Bangladesh halted new permits around Jan 2026; PSF rabi procurement started 15 May 2026 [S12b] | Makes the placebo imperfect | Disclosed; the placebo year is interpreted as a seasonality check, not a clean null |
| Market renaming Nov 2025, duplicates in Aug–Sep 2026 | Data artefact | Outside the primary window; alias table plus de-duplication for 2026 |

## 10. Simulated validation

Before reading real estimates as meaningful, the estimators are checked on simulated panels
with a known treatment effect, the same structure (one treated commodity in about 30 markets,
about 20 control commodities, market×week shocks, AR(1) unit errors), and both τ = 0 and τ ≠ 0
(`tests/`, `data/simulated/`).

## 11. Sources

- [S1] All India Radio, "Centre lifts ban on onion exports", 4 May 2024. https://www.newsonair.gov.in/centre-lifts-ban-on-onion-exports
- [S2] Ministry of Consumer Affairs (PIB) statement summarised in Department of Consumer Affairs note, 7 Aug 2024 (export prohibition lifted from 4 May 2024 with MEP USD 550/t and 40% export duty). https://consumeraffairs.nic.in/sites/default/files/07-Aug-2024.pdf
- [S3] Deccan Herald / PTI, "Govt lifts ban on onion exports, imposes minimum export price of USD 550/tonne", 4 May 2024 (40% duty imposed 3 May; Election Commission nod). https://www.deccanherald.com/business/economy/govt-lifts-ban-on-onion-exports-imposes-minimum-export-price-of-usd-550tonne-3007636
- [S4] DGFT Notification No. 28/2024-25 (MEP on onion removed), Sep 2024. https://apeda.gov.in/apedawebsite/DGFT_notificationfile/Notification_No_28_2024_25.pdf
- [S5] ThePrint / PTI, "Govt slashes export duty on onion to 20 pc", 13 Sep 2024. https://theprint.in/economy/govt-slashes-export-duty-on-onion-to-20-pc/2267147 ; All India Radio, "Govt scraps minimum price threshold for onion exports". https://www.newsonair.gov.in/govt-scraps-minimum-price-threshold-for-onion-exports
- [S6] All India Radio, "Centre withdraws 20% duty on onion exports from April 1", 23 Mar 2025: "this will ensure remunerative prices to farmers while maintaining the affordability of onion to the consumers"; "both mandi and retail prices have softened following the expected arrival of rabi crops". https://www.newsonair.gov.in/centre-withdraws-20-duty-on-onion-exports-from-april-1
- [S7] Ministry of Finance, Notification No. 19/2025-Customs, 22 Mar 2025 (amends 27/2011-Customs; export duty on onion, HS 0703 10, set to nil from 1 Apr 2025). Copy: https://a2ztaxcorp.net/wp-content/uploads/2025/03/Export-duty-on-onion_22.03.2025.pdf ; Global Trade Alert entry: https://globaltradealert.org/intervention/144182-india-export-duty-on-onions-reduced-22-march-2025
- [S8] PIB Delhi press release, Ministry of Consumer Affairs, Food & Public Distribution, 22 Mar 2025 (duty "in place from 13th September, 2024"). Copy: https://legalitysimplified.com/wp-content/uploads/2025/03/PIB2114060.pdf
- [S9] PIB, Ministry of Consumer Affairs, retail sale of buffer onion at Rs 35/kg from 5 Sep 2024 via NCCF/NAFED (buffer 4.7 lakh t). https://pib.gov.in/PressReleasePage.aspx?PRID=2054873
- [S10] All India Radio, "Bangladesh resumes onion imports from India after 5-month gap", 18 Aug 2025: "the last import of Indian onions took place on 2 March". https://www.newsonair.gov.in/bangladesh-resumes-onion-imports-from-india-after-5-month-gap-to-curb-price-hike/ ; Free Press Journal, "Onion prices crash as Bangladesh halts imports from India", 8 Jan 2026. https://www.freepressjournal.in/pune/onion-prices-crash-as-bangladesh-halts-imports-from-india-nashik-farmers-face-175-200-cr-loss
- [S11] The Daily Star, "India to export 99,150 tonnes of onions to Bangladesh, 5 other countries", 27 Apr 2024. https://www.thedailystar.net/business/news/india-export-99150-tonnes-onions-bangladesh-5-other-countries-3596541 ; Free Press Journal, "India eases onion export restrictions to UAE and Bangladesh through NCEL" (64,400 t). https://www.freepressjournal.in/business/india-eases-onion-export-restrictions-to-uae-and-bangladesh-through-ncel
- [S12] FreshPlaza, "India begins onion buffer stock procurement" (2025; target 0.3 Mt via NAFED and NCCF). https://www.freshplaza.com/article/9731526/india-begins-onion-buffer-stock-procurement ; Financial Express, "Govt to procure 0.3 MT of onion for buffer in FY26".
- [S12b] All India Radio, "Centre begins targeted release of onions from buffer stocks", 27 Aug 2026 (2026-27 rabi procurement target 2 lakh t; procurement began 15 May). https://newsonair.gov.in/centre-begins-targeted-release-of-onions-from-buffer-stocks-to-ensure-adequate-availability-check-seasonal-price-rise/
- Election dates: Election Commission of India schedules for the 2024 Lok Sabha election (model code of conduct 16 Mar 2024; Nashik phase 5, 20 May 2024; counting 4 Jun 2024) and the 2024 Maharashtra Assembly election (announced 15 Oct 2024; poll 20 Nov 2024). https://eci.gov.in

Methodological references: Conley & Taber (2011, *REStat*); MacKinnon & Webb (2017, *J. Applied Econometrics*; 2018, *Econometrics Journal*); Ferman & Pinto (2019, *REStat*); Bertrand, Duflo & Mullainathan (2004, *QJE*); Roth, Sant'Anna, Bilinski & Poe (2023, *J. Econometrics*); Rambachan & Roth (2023, *REStud*); Goodman-Bacon (2021, *J. Econometrics*); Callaway & Sant'Anna (2021, *J. Econometrics*).

Some secondary sources are news reports of official statements. Where a primary document was
reachable (the DGFT and customs notifications), it is cited directly. pib.gov.in could not be
fetched for S8, so a third-party copy is cited.

## 12. Deviations from the pre-registered design

*(none at registration; later deviations are appended here with date and reason)*

No change was made to the treatment, comparison pool, windows, outcome, main specification,
primary inference method or interpretation rule. The items below are **additions or
implementation details** recorded after registration. None was chosen after seeing its effect
on the headline estimate.

| Date | Item | Type | Reason |
|------|------|------|--------|
| 2026-11-25 | Added a third RI statistic: the coefficient standardised by each commodity's pre-period weekly-residual SD | Addition (reported alongside, not replacing, the pre-registered coefficient-based RI p) | Addresses the Ferman–Pinto heteroskedasticity concern more directly than the t-version. Implemented before the real-data run. It gives the same p (0.043). |
| 2026-11-25 | Added two-way clustering by market and week to the clustering-sensitivity table | Addition | Completes the menu (market-level shocks plus common weekly shocks). |
| 2026-11-25 | Added an "identifying units" diagnostic (onion units in markets that also report comparison vegetables) | Addition (descriptive) | With market×week FE, onion-only markets are absorbed. Readers need to know that 13 of 30 onion units identify β. |
| 2026-11-25 | Event-study tables also report a per-bin placebo-commodity RI p and a 5th–95th percentile placebo band | Addition | Gives each bin an inference statement that does not rely on clustered SEs. |
| 2026-11-25 | Placebo-date set implemented as fake event weeks k ∈ [−20, −10] (11 dates) | Implementation of §7.2 | This is exactly the set leaving at least 8 pre-period weeks on either side. |
| 2026-11-25 | R1a (potato only) has no RI p; R1b (potato + tomato) has J = 2 (min. p = 0.33); R2c (post-window split) is reported with unit-clustered CIs only | Implementation limits | RI needs at least one placebo commodity; the split has two treatment coefficients. |
| 2026-11-25 | The R3b triple difference (2025 − 2026) uses RI over the 20 comparison commodities present in both years | Implementation | Only commodities eligible in both windows can form a placebo difference. |
| 2026-11-25 | Differential-exposure RI uses the 16 vegetables observed both in Nashik and in another district; its wild bootstrap is clustered by market (34 clusters) | Implementation | A placebo needs both exposed and unexposed units. The number of market clusters was not fixed at registration. |
| 2026-11-25 | Interpretation note: the rule in §7 is met, but the estimate is negative, opposite to the expected sign of duty removal. Results are reported as an association with the policy period that does not identify the duty's own effect | Interpretation (no design change) | Required by §2.3 ("If identification is weak, say so plainly"). See `RESULTS_INTERPRETATION.md` §9. |
