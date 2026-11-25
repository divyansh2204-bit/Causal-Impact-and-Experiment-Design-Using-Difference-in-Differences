# Project Explanation: causal inference from first principles

## 1. The question, in plain words

In 2024–25 India changed the rules for exporting onions three times:

- **4 May 2024:** the export ban was lifted, with a minimum export price and a 40% duty;
- **13 Sep 2024:** the duty was cut to 20%;
- **1 Apr 2025:** the duty was scrapped.

Did these changes move the wholesale price of onion in Indian markets? This project builds the
data and statistical machinery to answer that from Agmarknet daily mandi prices, and is
honest about how far the answer can go.

## 2. Correlation, prediction and causation

- **Correlation:** onion prices were lower after April 2025 than before. True, but
  uninformative about *why*.
- **Prediction:** a model that forecasts next week's onion price from past prices and
  arrivals. Useful for traders, but a forecast says nothing about what would happen if a
  policy were different.
- **Causation:** what the onion price *would have been* in April–September 2025 **had the
  duty not been withdrawn**, compared with what actually happened. That "would have been" is
  the **counterfactual**.

### Potential outcomes

For each market *i* and week *t* there are two potential prices:

- `Y_it(1)`, with the policy;
- `Y_it(0)`, without it.

The causal effect is `Y_it(1) − Y_it(0)`. We only ever see one of the two. This is the
*fundamental problem of causal inference*. Every causal method is a way of filling in the
missing counterfactual with something observable, under assumptions that must be argued, not
assumed away.

### Why not just compare before and after?

Before-after attributes *everything* that changed to the policy. Onion prices move with the
harvest calendar, rainfall, storage losses, export demand and elections. Between March and May
the rabi crop floods the markets every year. A before-after comparison would credit the
harvest to the policy.

### Why not compare onion with other vegetables at the same time?

Onion and tomato have different price levels and different supply calendars. A level
comparison mixes the policy with permanent differences between crops.

## 3. Difference-in-differences

DiD combines the two comparisons. Take the onion change (post minus pre) and subtract the
comparison change over the same period:

```
DiD = (Onion_post − Onion_pre) − (Vegetables_post − Vegetables_pre)
```

- **Permanent differences** between onion and vegetables cancel within each group's change.
- **Shocks common to both groups**, such as a market strike, a holiday or a fuel-price change,
  cancel between the groups.

What remains is the policy effect *if* onion would otherwise have changed by the same amount
as the vegetables. That is **parallel trends**, the central assumption. It is not testable for
the post period, but it can be probed in the pre period with event studies and placebos.

In regression form:

- `Y = α + β1·Onion + β2·Post + β3·Onion×Post + ε`, where β3 is the DiD;
- `Y = α_i + λ_t + β·Onion×Post + ε`, with unit and week fixed effects;
- `Y = α_i + λ_{market,week} + β·Onion×Post + ε`. This is **our main specification**. It
  compares onion with vegetables *in the same market in the same week*, so local shocks such
  as rain in Pune that week or a closure at Chakan market cancel exactly.

## 4. Why the design looks the way it does

### 4.1 The policies are national: there is no untreated onion market

A textbook DiD compares treated and untreated places. Every onion market in India was subject
to the same export rules on the same day. We therefore compare **onion with other vegetables
traded in the same markets**. The comparison vegetables (22 of them: potato, tomato, cabbage,
brinjal, gourds, chillies and others) had no export-policy change at those dates.

Excluded from the comparison:

- onion green and garlic, which are substitutes and could absorb spillovers;
- grains, pulses and oilseeds, which had their own trade-policy changes;
- leafy greens, which are priced per bundle, not per quintal.

### 4.2 Choosing the event by criteria, not results

Before any regression we scored every candidate on eight criteria (`RESEARCH_DESIGN.md`):

1. documented timing;
2. a clear treatment group;
3. a credible comparison;
4. enough pre-data;
5. enough post-data;
6. consistent data;
7. spillover risk;
8. concurrent shocks.

- The **May 2024** lift fails on data and confounders: the April 2024 reporting gap falls
  exactly in its last pre-weeks, and the general election coincides with it.
- The **Sep 2024** cut has a short clean pre-period and several bundled changes.
- The **Apr 2025** withdrawal scores best. It became the pre-registered primary design, and
  the Sep 2024 cut the secondary.

The design document was committed to git before any estimate existed, so it could not be
tuned to the results.

### 4.3 One treated commodity changes everything about inference

Standard errors assume many independent treated groups. Here there is **one**: onion. Any
week in which something happens to onion everywhere (an export order, a crop-damage rumour)
moves all 30 onion markets together, exactly like a treatment effect. Clustered standard
errors cannot see this.

Our simulation shows they reject a true null 37–73% of the time instead of 5%. So the main
test is **randomisation inference**:

1. Pretend each of the 22 vegetables was the treated crop, and re-estimate.
2. Ask whether onion's estimate is unusual among these 23 numbers.

That test has the right size in simulation (4%). It cannot produce a p-value below 1/23
≈ 0.043.

## 5. The data work

Agmarknet data are messy, and getting them right is half the project:

- **Market renaming** in Nov 2025 and Aug 2026 (`Nasik` → `Nasik APMC` → `APMC Nasik `)
  creates duplicate reports. An explicit alias table maps 171 raw names to 69 markets. Each
  merge is justified by identical prices on overlapping days. Uncertain ones, such as the
  Chandvad/Chandwad committee names, are left unmerged.
- **Commodity spellings:** 172 spellings for 152 codes. We key everything on the code.
- **Units:** there is no unit column. Leafy greens are priced per bundle (median "Rs 5"), and
  livestock per head. These are excluded so units are never mixed.
- **Errors:** one onion quote is Rs 917,588,483/quintal. Rows with zero prices, min > max,
  or a modal price outside the range are flagged and excluded. So are prices more than 5×
  away from the commodity-district-month median.
- **Duplicates:** 4,453 exact duplicates are dropped. 679 conflicting pairs are replaced by
  their median and flagged.
- **Coverage:** April 2024 has 38% of normal reporting in Nashik. Bengaluru's file starts
  only in April 2026. Grade labels switch from "FAQ" to "Local" in early 2025.

Nothing is imputed. The final unit of analysis is commodity × market × week, and the outcome
is the log of the weekly median modal price.

## 6. What we found, in one paragraph

After the duty was scrapped on 1 April 2025, onion wholesale prices fell about **57%
relative to other vegetables in the same markets**. The fall was sharp, began in the
announcement weeks, and was larger than for any placebo vegetable. It did not recur at the same
time in 2026.

But removing an export duty should push domestic prices *up*, not down. At the same time,
Bangladesh, a major buyer, stopped importing Indian onion (2 March to mid-August 2025), and a
large rabi crop arrived. The data clearly show a collapse in onion prices relative to other
vegetables during the policy window. They **cannot** separate the duty's own effect from these
shocks. The honest conclusion is that the duty withdrawal's effect is **not identified**.

The 2024 duty cut shows a positive differential, but onion was already rising before it, so
there is no reliable evidence there either.

## 7. Why this is still a useful project

- It shows the full workflow of a credible policy evaluation:
  1. candidate screening;
  2. pre-registration;
  3. careful data cleaning;
  4. a defensible comparison group;
  5. fixed effects that match the threat model;
  6. inference that matches the assignment mechanism;
  7. event studies, placebos and a placebo year;
  8. a robustness battery.
- It shows, with simulation, *why* conventional clustered errors fail with a single treated
  group, and what to do instead.
- It reports a result that runs against the expected direction and explains why it should not
  be read as a causal effect. It does not search for a specification that "works".
