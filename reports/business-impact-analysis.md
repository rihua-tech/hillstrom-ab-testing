# Incremental revenue and business impact

This analysis translates the accepted Issue #4 historical assignment effects into conditional economics. Each email strategy is evaluated separately against no-email Control.

## Provenance

Frozen plan `plan-v1.1` at `258866fd23f3b82c07827f55bd0f37467d941295`.
Accepted Issue #4 merge `9063e1ab30a57069cd4599b3c320b267b150741d` (Stage A `df37fd645ba8ca7a3221bcfbdc9d1a2abbce23f4`, Stage B `b8a28890c28c310a45adeddf8590554fe0281be0`).
The workflow checks the accepted file hashes and exact agreement of the primary results embedded in both artifacts.

| Source artifact | SHA-256 (LF-normalized bytes) |
| --- | --- |
| `reports/primary-inference-results.json` | `cf7543287a88c580cfed22dc4e576f0c9ae9b769dbf4512315925e9459140a08` |
| `reports/supporting-inference-results.json` | `d5dba83947115bbd45f8595eee0c9a66624ec127416b4bcfd8406c20d31e3352` |

## Confirmatory conversion impact

The historical two-week experiment retained 64,000 randomized customers. Scaling the intention-to-treat risk difference and individual Newcombe 95% endpoints by 1,000 gives expected incremental purchases per 1,000 eligible customers in a comparable population.

| Strategy | RD (pp) | Holm p | Accepted decision | Expected incremental conversions / 1,000 | Individual 95% CI |
| --- | --- | --- | --- | --- | --- |
| Mens | +0.6805 | 3.0484317e-13 | Statistically supported positive effect | +6.805 | [+5.014, +8.641] |
| Womens | +0.3111 | 0.00015713306 | Statistically supported positive effect | +3.111 | [+1.502, +4.745] |

## Exploratory revenue impact

Historical totals are observed arm revenue. Means include every randomized customer, including zero spenders.

| Historical arm | Randomized | Zero spenders | Mean USD/customer | Observed total USD |
| --- | --- | --- | --- | --- |
| No-email Control | 21,306 | 21,184 | $0.6528 | $13,908.33 |
| Mens | 21,307 | 21,040 | $1.4226 | $30,311.69 |
| Womens | 21,387 | 21,198 | $1.0772 | $23,038.11 |

| Strategy | Incremental USD/customer | Welch individual 95% CI | Bootstrap individual 95% CI | Raw p | Secondary Holm p | Accepted exploratory decision |
| --- | --- | --- | --- | --- | --- | --- |
| Mens | $0.7698 | [$0.4851, $1.0545] | [$0.4750, $1.0470] | 1.163815e-07 | 2.3276299e-07 | Positive |
| Womens | $0.4244 | [$0.1690, $0.6799] | [$0.1710, $0.6877] | 0.0011293971 | 0.0011293971 | Positive |

| Strategy | Target | Illustrative incremental revenue (USD) | Scaled Welch 95% CI | Scaled bootstrap 95% CI |
| --- | --- | --- | --- | --- |
| Mens | 10,000 | $7,698.27 | [$4,851.40, $10,545.15] | [$4,750.27, $10,469.71] |
| Womens | 10,000 | $4,244.12 | [$1,689.57, $6,798.68] | [$1,710.02, $6,877.06] |

## Illustrative incremental contribution

Each row models an alternative strategy for **10,000 comparable customers**. The contribution margins of 20%, 40%, and 60% and incremental email costs of $0.01, $0.05, and $0.20 per customer are hypothetical. Contribution before email cost is N × margin × incremental revenue/customer. Net contribution subtracts N × cost. Applying the same formula to the two accepted Welch endpoints gives the lower and upper scenarios.

An unrounded lower value above zero is positive throughout. An unrounded upper value below zero is negative throughout. The uncertain category includes a zero endpoint. These descriptive Issue #5 reporting conventions add neither tests nor rollout criteria.

| Strategy | Target | Margin | Cost/customer | Incremental revenue | Before email cost | Total email cost | Net contribution | Welch-bound scenarios (USD) | Point sign | Category |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mens | 10,000 | 20% | $0.01 | $7,698.27 | $1,539.65 | $100.00 | $1,439.65 | [$870.28, $2,009.03] | positive | Positive throughout |
| Mens | 10,000 | 20% | $0.05 | $7,698.27 | $1,539.65 | $500.00 | $1,039.65 | [$470.28, $1,609.03] | positive | Positive throughout |
| Mens | 10,000 | 20% | $0.20 | $7,698.27 | $1,539.65 | $2,000.00 | -$460.35 | [-$1,029.72, $109.03] | negative | Uncertain |
| Mens | 10,000 | 40% | $0.01 | $7,698.27 | $3,079.31 | $100.00 | $2,979.31 | [$1,840.56, $4,118.06] | positive | Positive throughout |
| Mens | 10,000 | 40% | $0.05 | $7,698.27 | $3,079.31 | $500.00 | $2,579.31 | [$1,440.56, $3,718.06] | positive | Positive throughout |
| Mens | 10,000 | 40% | $0.20 | $7,698.27 | $3,079.31 | $2,000.00 | $1,079.31 | [-$59.44, $2,218.06] | positive | Uncertain |
| Mens | 10,000 | 60% | $0.01 | $7,698.27 | $4,618.96 | $100.00 | $4,518.96 | [$2,810.84, $6,227.09] | positive | Positive throughout |
| Mens | 10,000 | 60% | $0.05 | $7,698.27 | $4,618.96 | $500.00 | $4,118.96 | [$2,410.84, $5,827.09] | positive | Positive throughout |
| Mens | 10,000 | 60% | $0.20 | $7,698.27 | $4,618.96 | $2,000.00 | $2,618.96 | [$910.84, $4,327.09] | positive | Positive throughout |
| Womens | 10,000 | 20% | $0.01 | $4,244.12 | $848.82 | $100.00 | $748.82 | [$237.91, $1,259.74] | positive | Positive throughout |
| Womens | 10,000 | 20% | $0.05 | $4,244.12 | $848.82 | $500.00 | $348.82 | [-$162.09, $859.74] | positive | Uncertain |
| Womens | 10,000 | 20% | $0.20 | $4,244.12 | $848.82 | $2,000.00 | -$1,151.18 | [-$1,662.09, -$640.26] | negative | Negative throughout |
| Womens | 10,000 | 40% | $0.01 | $4,244.12 | $1,697.65 | $100.00 | $1,597.65 | [$575.83, $2,619.47] | positive | Positive throughout |
| Womens | 10,000 | 40% | $0.05 | $4,244.12 | $1,697.65 | $500.00 | $1,197.65 | [$175.83, $2,219.47] | positive | Positive throughout |
| Womens | 10,000 | 40% | $0.20 | $4,244.12 | $1,697.65 | $2,000.00 | -$302.35 | [-$1,324.17, $719.47] | negative | Uncertain |
| Womens | 10,000 | 60% | $0.01 | $4,244.12 | $2,546.47 | $100.00 | $2,446.47 | [$913.74, $3,979.21] | positive | Positive throughout |
| Womens | 10,000 | 60% | $0.05 | $4,244.12 | $2,546.47 | $500.00 | $2,046.47 | [$513.74, $3,579.21] | positive | Positive throughout |
| Womens | 10,000 | 60% | $0.20 | $4,244.12 | $2,546.47 | $2,000.00 | $546.47 | [-$986.26, $2,079.21] | positive | Uncertain |

| Strategy | Positive throughout | Uncertain | Negative throughout |
| --- | --- | --- | --- |
| Mens | 7 | 2 | 0 |
| Womens | 5 | 3 | 1 |

## Break-even incremental email cost

The point threshold equals margin × incremental revenue/customer. At that cost modeled contribution is zero before omitted fixed costs. The lower and upper thresholds transform the accepted individual Welch endpoints. Costs below the point threshold imply a positive point estimate only under the stated assumptions.

| Strategy | Margin | Break-even cost (USD/customer) | Welch-bound range (USD/customer) |
| --- | --- | --- | --- |
| Mens | 20% | $0.1540 | [$0.0970, $0.2109] |
| Mens | 40% | $0.3079 | [$0.1941, $0.4218] |
| Mens | 60% | $0.4619 | [$0.2911, $0.6327] |
| Womens | 20% | $0.0849 | [$0.0338, $0.1360] |
| Womens | 40% | $0.1698 | [$0.0676, $0.2719] |
| Womens | 60% | $0.2546 | [$0.1014, $0.4079] |

A negative threshold means no nonnegative email cost yields a positive point-estimate contribution.

## Interpretation and limitations

The conversion results provide confirmatory historical evidence. The revenue results are exploratory. Revenue measures customer spending and modeled incremental contribution is distinct from accounting profit. Actual costs, margins, profitability, and ROI were unobserved. Fixed or setup costs, nonlinear pricing, varying margins, returns, and fulfillment expenses could reverse a modeled gain.

The economics assume constant incremental margin and per-customer cost. The individual intervals describe sampling uncertainty in the accepted effects. They provide neither simultaneous coverage across scenarios nor prediction intervals or guarantees for future campaign outcomes. They exclude uncertainty in economic inputs and transportability.

Historical effects depend on random assignment, reliable measurement, and limited interference. Audience, seasonality, creative, and deliverability can differ today. Each comparison uses a shared Control. There was no direct Mens-versus-Womens hypothesis test or validated individual targeting policy.

## Reproduce from the accepted JSON files

From the repository root, regenerate all five business artifacts to a new temporary directory using the pinned environment. The aggregate workflow requires only the two accepted JSON files. Generated files use LF, so compare against Git blob bytes or normalize checkout line endings.

```powershell
$out = Join-Path ([IO.Path]::GetTempPath()) ('hillstrom-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m src.analyze_business_impact --output-dir $out
$results = Join-Path $out 'business-impact-results.json'
.\.venv\Scripts\python.exe -m src.generate_business_figures $results --output-dir $out
```

[Decision memo](business-decision-memo.md) · [Contribution sensitivity figure](../figures/contribution-sensitivity.svg) · [Break-even figure](../figures/break-even-email-cost.svg)
