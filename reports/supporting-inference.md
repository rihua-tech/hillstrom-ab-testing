# Hillstrom supporting inference · Issue #4 Stage B

Population: 64,000 randomized customers. Effects use assigned arms and the two-week outcome window. Each comparison subtracts the no-email Control from the email arm.

Frozen plan `plan-v1.1` at `258866fd23f3b82c07827f55bd0f37467d941295`. Accepted Stage A commit `df37fd645ba8ca7a3221bcfbdc9d1a2abbce23f4`.

Local CSV SHA-256: `0e5893329d8b93cefecc571777672028290ab69865718020c78c7284f291aece`. The Stage B Phase 1.7 rerun, prior-phase acceptance and Stage A authorization are recorded in the [dated analysis log](analysis-log.md). The Stage B CLI verifies the checksum, reconciles ITT denominators and checks accepted primary results.

Holm families at alpha 0.05: two confirmatory conversion tests, four exploratory visit/spend tests, and four moderator interaction tests. Rejection requires unrounded adjusted p < 0.05. Every interval below is an individual 95% interval.

## Secondary outcomes

| Arm | Randomized | Visitors | Non-visitors | Visit rate | Mean USD/customer | Sample SD | Total USD | Zero spenders |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Control | 21,306 | 2,262 | 19,044 | 10.6167% | 0.6528 | 11.5882 | 13,908.33 | 21,184 |
| M | 21,307 | 3,894 | 17,413 | 18.2757% | 1.4226 | 17.7542 | 30,311.69 | 21,040 |
| W | 21,387 | 3,238 | 18,149 | 15.1400% | 1.0772 | 15.1161 | 23,038.11 | 21,198 |

### Visit rate · exploratory score tests

| Contrast | RD (probability) | RD (pp) | Newcombe CI (pp) | Score | Raw p | Holm p | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M − Control | +0.07658956 | +7.6590 | [+6.9953, +8.3227] | +22.48578 | 5.7190611e-112 | 2.2876244e-111 | Positive |
| W − Control | +0.04523311 | +4.5233 | [+3.8894, +5.1574] | +13.94902 | 3.1897005e-44 | 9.5691016e-44 | Positive |

### Revenue per randomized customer · exploratory Welch tests

| Contrast | Difference (USD/customer) | SE | Welch df | t | Welch CI | Percentile bootstrap CI | Raw p | Holm p | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M − Control | +0.7698 | 0.14525 | 36671.16 | +5.30014 | [+0.4851, +1.0545] | [+0.4750, +1.0470] | 1.163815e-07 | 2.3276299e-07 | Positive |
| W − Control | +0.4244 | 0.13033 | 40064.88 | +3.25637 | [+0.1690, +0.6799] | [+0.1710, +0.6877] | 0.0011293971 | 0.0011293971 | Positive |

One PCG64 stream (seed 20261113) draws 2,000 resamples in Control, M, W order, preserving arm sizes and sharing the sampled Control within each replicate. Limits use linear interpolation at the 2.5th and 97.5th percentiles. Welch supplies inference, with the bootstrap as a sensitivity check for zero-heavy, typically right-skewed revenue. Revenue and profit are different quantities.

- Visit rate, M versus Control: evidence of a positive assignment effect after Holm.
- Visit rate, W versus Control: evidence of a positive assignment effect after Holm.
- Revenue per customer, M versus Control: evidence of a positive assignment effect after Holm.
- Revenue per customer, W versus Control: evidence of a positive assignment effect after Holm.

## Lin/HC3 precision comparison

The adjusted model includes M, W, the complete centered covariate set, and both treatment interactions with every feature. The unadjusted model uses M and W on the same observations. Both use OLS, HC3 and a normal reference distribution. Regression p-values are supporting.

Encoded features: `log1p(history)`, `recency`, `newbie`, `mens`, `womens`, `channel=Phone`, `channel=Web`, `zip_code=Surburban`, `zip_code=Urban`.
Reference levels: `channel=Multichannel`, `zip_code=Rural`.
Numeric medians are pooled and on the original scale. Missing indicators are added when present, with log1p applied after history imputation. Missing categories get an explicit level when present. All encoded features are centered using the full randomized sample.
Numeric imputation in this run: none.

| Contrast | Model | RD (pp) | HC3 SE (pp) | HC3 CI (pp) | Raw p | Variance reduction |
| --- | --- | --- | --- | --- | --- | --- |
| M − Control | unadjusted | +0.6805 | 0.0921 | [+0.5000, +0.8610] | 1.4731293e-13 | — |
| M − Control | adjusted | +0.6788 | 0.0919 | [+0.4986, +0.8590] | 1.5451229e-13 | +0.330% |
| W − Control | unadjusted | +0.3111 | 0.0823 | [+0.1499, +0.4724] | 0.0001558624 | — |
| W − Control | adjusted | +0.3130 | 0.0823 | [+0.1517, +0.4744] | 0.00014346711 | -0.145% |

Variance reduction is 1 − (adjusted HC3 SE / unadjusted HC3 SE)². Negative values indicate lower precision after adjustment. The accepted primary conversion decisions come from the Stage A score tests and Holm.

## Prespecified moderator analyses

Newbie compares new (1) to existing (0) customers. Pooled median history is USD 158.11. High history is strictly above the median. Low history includes ties.

Each model fits M, W, the binary moderator and both interactions. An interaction is the email-minus-Control effect for the higher-coded subgroup minus that effect for the lower-coded subgroup.

| Moderator | Contrast | Interaction (pp) | HC3 SE (pp) | HC3 CI (pp) | Raw p | Holm p | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| newbie | M − Control | +0.1189 | 0.1843 | [-0.2423, +0.4801] | 0.51872796 | 1 | Insufficient evidence |
| newbie | W − Control | +0.4340 | 0.1646 | [+0.1114, +0.7567] | 0.0083655981 | 0.027064112 | Positive |
| history | M − Control | +0.4992 | 0.1843 | [+0.1379, +0.8604] | 0.006766028 | 0.027064112 | Positive |
| history | W − Control | +0.0043 | 0.1645 | [-0.3180, +0.3267] | 0.97905931 | 1 | Insufficient evidence |

- M × newbie: insufficient evidence after the four-test interaction adjustment.
- W × newbie: positive after the four-test interaction adjustment.
- M × history: positive after the four-test interaction adjustment.
- W × history: insufficient evidence after the four-test interaction adjustment.

Subgroup intervals describe direct ITT risk differences. Evidence of heterogeneity comes from the interaction tests. Inconclusive interactions leave room for effect differences within the reported uncertainty. Comparing subgroup interval significance cannot establish heterogeneity.

| Subgroup | Arm | Randomized | Purchases | Conversion rate | RD vs Control (pp) | Newcombe CI (pp) |
| --- | --- | --- | --- | --- | --- | --- |
| Existing | Control | 10,611 | 82 | 0.7728% | — | — |
| Existing | M | 10,621 | 148 | 1.3935% | +0.6207 | [+0.3436, +0.9045] |
| Existing | W | 10,624 | 92 | 0.8660% | +0.0932 | [-0.1512, +0.3389] |
| New | Control | 10,695 | 40 | 0.3740% | — | — |
| New | M | 10,686 | 119 | 1.1136% | +0.7396 | [+0.5130, +0.9785] |
| New | W | 10,763 | 97 | 0.9012% | +0.5272 | [+0.3166, +0.7477] |
| Low history | Control | 10,715 | 45 | 0.4200% | — | — |
| Low history | M | 10,689 | 91 | 0.8513% | +0.4314 | [+0.2198, +0.6513] |
| Low history | W | 10,597 | 77 | 0.7266% | +0.3066 | [+0.1042, +0.5160] |
| High history | Control | 10,591 | 77 | 0.7270% | — | — |
| High history | M | 10,618 | 176 | 1.6576% | +0.9305 | [+0.6413, +1.2290] |
| High history | W | 10,790 | 112 | 1.0380% | +0.3110 | [+0.0598, +0.5656] |

## Deviations from pre-specified plan

There were no methodological deviations. After Stage A acceptance, implementation clarifications specified the bootstrap percentile convention and stream order, numeric imputation before log1p, reference coding, and descriptive Newcombe intervals for the locked subgroups. The analysis log preserves the earlier disclosure of an unverified pooled-rate remark.

## Limitations and reproducibility

The source lacks customer IDs, limiting verification of uniqueness. Interpretation depends on random assignment, consistent treatments, reliable measurements and limited interference. The historical population may differ from current customers. HC3 uses asymptotic inference. Subgroup estimates have wider uncertainty, and bootstrap sensitivity reflects sampling uncertainty under the observed revenue distribution. Practical value requires decision context. Profitability and rollout remain pending Issue #5.

Effect figures: [primary](../figures/primary-conversion.svg), [visits](../figures/secondary-visit.svg), [revenue](../figures/secondary-revenue.svg), [Lin precision](../figures/lin-precision.svg), and [subgroups](../figures/subgroup-conversion.svg).

Run the [Phase 1.7 workflow](../data/README.md#phase-17--full-local-phase-1-workflow) first. The following commands regenerate artifacts in the temp directory:

```powershell
$stageB = Join-Path ([IO.Path]::GetTempPath()) ('hillstrom-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m src.analyze_supporting_effects --output-dir $stageB
$results = Join-Path $stageB 'supporting-inference-results.json'
.\.venv\Scripts\python.exe -m src.generate_effect_figures $results --output-dir $stageB
```
