# Interview Preparation

Questions an interviewer might ask about this project. Each answer is grounded in what the
project actually did, and numbers refer to files in `results/`.

## A. Difference-in-differences basics

**1. What does the DiD coefficient β3 in `Y = α + β1·T + β2·Post + β3·T×Post + ε` measure?**
The treated group's pre-to-post change minus the comparison group's pre-to-post change. Here
onion fell 0.873 log points and the vegetables 0.012, so β3 = −0.862. It is the ATT only under
parallel trends.

**2. What do β1 and β2 capture?**
- β1 is the permanent pre-period gap between treated and comparison: onion's mean log price
  was 0.27 higher.
- β2 is the comparison group's change over time (−0.012).

Neither is causal. They absorb level differences and common time shocks.

**3. Why use logs?**
Prices differ in level across commodities (Rs 1,000–9,000/quintal). Logs turn effects into
proportional changes, which makes parallel trends more plausible across crops with different
price levels. We report the level version as a robustness check (−1,825 Rs/quintal, RI
p = 0.13). Effects convert as 100·(e^β − 1).

**4. What is the difference between the 2×2 model and TWFE?**
TWFE replaces the treated dummy with unit fixed effects, which removes each commodity-market's
own level, and replaces Post with week fixed effects, which remove every week's common shock.
With a single treatment date and never-treated controls, they estimate the same contrast. Here
the estimates are −0.862 and −0.864.

**5. Why add market×week fixed effects?**
They remove everything common to all commodities in one market in one week: local rain,
holidays, closures, transport costs, and reporting changes such as the FAQ→Local grade
relabelling. Identification then comes only from onion versus vegetables in the same market
and week.

The cost: markets that trade only onion, such as the Lasalgaon yards, drop out. Only 13 of 30
onion units identify β.

## B. Parallel trends and identification

**6. State the parallel-trends assumption for this project.**
Absent the duty withdrawal, onion's log price in each market would have changed by the same
amount as the comparison vegetables' log prices in that market and week.

**7. Can you test parallel trends?**
Not for the post period, because the counterfactual is unobserved. You can probe the pre
period: event-study pre coefficients, joint pre-trend tests and in-time placebos. A pre-trend
test that passes is necessary, not sufficient. It also has low power, so passing it is weak
evidence (Roth 2022).

**8. Your clustered pre-trend Wald test rejected at p = 3×10⁻⁶. Why didn't you conclude that parallel trends fails?**
That test inherits the over-rejection of clustered errors with one treated commodity. In our
Monte Carlo, unit-clustered tests rejected true nulls 59% of the time. The pre-registered test
was the randomisation-inference version: onion's pre-trend statistic ranked among the 22
placebo vegetables gives p = 0.78. Onion's pre-period wobbles are ordinary for vegetables.

**9. What are in-time placebos, and what did they show?**
Pretend the event happened on a fake date inside the pre-period and re-estimate using
pre-period data only. Eleven fake dates gave estimates from −0.02 to −0.18. None was near
−0.85, so a jump of this size does not happen in ordinary weeks.

**10. How did you handle anticipation?**
The duty withdrawal was announced on 22 Mar 2025 and took effect on 1 Apr. The two
announcement weeks are excluded from the main estimate and get their own event-study bin. That
bin is already −0.32. Counting those weeks as post or as pre changes the estimate only to
−0.82 or −0.83.

**11. How did you deal with seasonality?**
- Market×week FE remove local seasonality common to all crops.
- Onion-specific seasonality, the rabi arrivals, is the real threat. We ran a placebo year:
  the same calendar dates in 2026, when the duty did not change. That gives +0.36, so the 2025
  collapse is not generic April seasonality.
- The 2025 − 2026 difference is −1.21 (RI p = 0.048).

**12. Is the treatment staggered? Would you use Callaway–Sant'Anna?**
No. A national policy starts on one date for every treated unit, and the comparison units are
never treated. TWFE has no forbidden comparisons or negative weights in that case, and
Callaway–Sant'Anna or Sun–Abraham would reduce to the same 2×2. With staggered adoption,
for example a state-by-state e-NAM rollout, I would use those estimators.

## C. Confounding

**13. What is the biggest threat to your estimate?**
Concurrent onion-specific shocks:
- Bangladesh imported no Indian onion from 2 Mar to about 17 Aug 2025;
- a large 2025 rabi crop arrived;
- PSF buffer procurement took place.

They hit onion and not the vegetables, at almost the same time as the policy. No fixed effect
can remove them.

**14. Your estimate is −57%, but theory says duty removal should raise prices. How do you interpret that?**
As evidence that the design does not isolate the duty's effect. The differential is real and
statistically unusual, but its sign is the signature of the demand collapse and supply glut,
not of trade liberalisation. I report it as an association with the policy *period* and state
that the duty's own effect is not identified. I do not reinterpret the sign after the fact.

**15. Couldn't the negative sign be a real policy effect, e.g. exporters delaying purchases?**
Delaying purchases until the duty lapsed could explain a dip in the *announcement* weeks
(−0.32). It cannot explain a −0.85 fall persisting for six months after exports became
cheaper. A persistent negative effect of liberalisation would require an implausible
mechanism.

**16. How did you choose the event? How do you know you didn't pick the one that "worked"?**
Eight selection criteria were scored for every candidate, and the design was committed to git
as "Pre-register research design" before any outcome regression. The primary event was chosen
on data coverage, regime purity and confounders. The secondary event is reported in full
even though it fails its pre-trend check.

**17. Why not use the May 2024 ban lift? It's the biggest policy change.**
- Its pre-period is only 17 weeks, and its final weeks fall in the April 2024 reporting gap
  (Nashik at 38% of normal reporting, near zero on several days).
- The regime was already being relaxed through export quotas in March and April 2024.
- The general election was under way.
- The duty and the minimum export price were imposed the same day as the lift.

It scored 6 of 16.

## D. Clustering and inference

**18. Why are clustered standard errors unreliable here?**
Clustered SEs need many independent clusters at the level where treatment varies. Treatment
varies by commodity, and only one commodity is treated. A shock common to onion in every
market looks exactly like the treatment, and clustered SEs treat it as signal. In simulation:

| Method | Size at a nominal 5% |
|---|---|
| Cluster by commodity | 64% |
| Cluster by unit | 59% |
| Two-way cluster (unit, week) | 37% |

**19. What is randomisation inference, and what does it assume?**
Re-assign the "treatment" to each comparison commodity in turn and re-estimate. Under the
sharp null, onion's estimate should look like a typical placebo. The two-sided
p = (1 + #{|β_j| ≥ |β|})/(J + 1). It assumes exchangeability: onion's shocks are drawn like
the vegetables' shocks. It is exact in finite samples but coarse, because the smallest p is
1/(J + 1) = 0.043 here.

**20. How did you get a confidence interval from RI?**
By test inversion. β0 is in the set if shifting onion's outcome by β0 makes it unremarkable
among the placebos. With placebos estimated without onion, this gives β̂ ± the relevant order
statistic of |β_j|: [−1.26, −0.44] for 95%. A test checks this against a brute-force grid
inversion.

**21. Why didn't you use the wild cluster bootstrap as the main method?**
- With one treated cluster, the wild cluster restricted bootstrap clustered by commodity is
  known to fail (MacKinnon & Webb 2017). In our Monte Carlo it never rejected, even with a
  true effect.
- Clustered by market it over-rejects (57%), because it ignores onion-wide shocks.

It is reported, not relied on.

**22. What about serial correlation?**
Weekly prices are highly persistent. Every clustered SE clusters at least by unit, which
allows arbitrary within-series correlation (Bertrand, Duflo & Mullainathan 2004). RI
re-uses whole time series, so it is robust to serial correlation of the same form across
commodities. The simulation includes AR(1) errors and AR(1) commodity shocks.

**23. How many independent pieces of information do you really have?**
On the treatment side, one commodity history. The 30 onion markets share most of their
variation, so the effective sample for the policy contrast is far smaller than 12,190
unit-weeks. That is why the RI confidence set is 36 percentage points wide.

## E. Spillovers and comparison group

**24. Could the policy have affected your comparison vegetables (SUTVA)?**
Only weakly. The vegetables are poor substitutes for onion in consumption, and onion green and
garlic, the closest substitutes, were excluded. If cheaper onion lowered demand for some
vegetables, the comparison group would fall and the estimate would be biased toward zero.
Leave-one-commodity-out estimates range from −0.836 to −0.864, so no single vegetable drives
the result.

**25. Why vegetables and not cereals or pulses?**
Cereals, pulses and oilseeds had their own policy changes: rice export rules and pulse import
duties. They are also traded through different channels. Vegetables share the same mandis,
commission agents and perishability.

**26. How did you test whether the export hub responded differently?**
A triple difference: onion × Nashik × Post, with commodity×week FE that absorb national onion
shocks. θ = −0.23. It is not distinguishable from vegetable placebos (RI p = 0.12) or the
wild bootstrap by market (p = 0.12). Only two Nashik onion markets also report vegetables, so
the contrast is thin.

## F. Robustness and data

**27. Which robustness checks matter most here, and why?**
- The placebo year, for seasonality.
- The pre-period-detrended estimate. It stays large at −0.69, but RI p rises to 0.39, so the
  statistical case depends on not extrapolating pre-trends.
- Splitting the post window at the Bangladesh resumption: −0.87 vs −0.81.
- Excluding Nashik, where procurement and export exposure were concentrated: −0.83.

Cleaning variations (outliers, duplicates, winsorising) moved the estimate by less than 0.02.

**28. How did you handle the market renaming?**
With an explicit alias table of 171 raw names, each tagged by status. Merges are justified by
whitespace or affix rules, or by identical prices on overlapping (commodity, variety, grade,
date) keys. For example, `Pimpalgaon APMC` and `Pimpalgaon Baswant APMC` agreed on 33/33 keys.
Doubtful names, such as the Chandwad committee name at 94% identical, are kept separate. The
code raises an error on any unmapped name.

**29. How do you know the estimator works?**
- It is tested against statsmodels and linearmodels.
- Known effects are recovered in simulation: the mean estimate equals τ for τ ∈ {0, 0.10, −0.15}.
- A planted pre-trend is detected.
- RI size is 4% at a nominal 5%, with 96% CI coverage over 200 replications.

**30. If you had more time or data, what would you do?**
- Add daily **arrival quantities** and export volumes by port, to separate the supply and
  export-demand channels.
- Use more onion-importing-country shocks as instruments.
- Use more years of placebo calendars to build an onion-specific seasonal counterfactual.
- Extend to other states, where export exposure varies more.
- Use a synthetic-control comparison built from vegetables weighted to match onion's
  pre-period path.
