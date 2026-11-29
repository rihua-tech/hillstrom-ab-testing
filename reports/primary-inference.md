# Stage A primary conversion inference

## Analysis context

This analysis estimates the two pre-specified intention-to-treat effects of assignment in the historical Hillstrom randomized experiment on purchase conversion during the two-week outcome window. Control is `No E-Mail`, M is `Mens E-Mail`, and W is `Womens E-Mail`. All randomized customers are analyzed in their assigned arms.

The statistical authority is `plan-v1.1` at `258866fd23f3b82c07827f55bd0f37467d941295`. The dataset SHA-256 is `0e5893329d8b93cefecc571777672028290ab69865718020c78c7284f291aece`. Issues #2 and #3 were accepted before outcome access; the repeated Phase 1.7 gates passed. The accepted duplicate-profile condition remains a documented `REVIEW`, not a `HOLD`, and no records were removed.

## Arm-level conversion summary

| Arm | Assignment | Randomized | Purchases | Non-purchases | Conversion rate |
| --- | --- | ---: | ---: | ---: | ---: |
| Control | `No E-Mail` | 21,306 | 122 | 21,184 | 0.5726% |
| M | `Mens E-Mail` | 21,307 | 267 | 21,040 | 1.2531% |
| W | `Womens E-Mail` | 21,387 | 189 | 21,198 | 0.8837% |

The three denominators sum to 64,000. Purchase and non-purchase counts reconcile to each arm denominator.

## Confirmatory results

| Contrast | RD (probability) | RD (pp) | Individual 95% Newcombe CI (pp) | Descriptive relative lift | Score statistic | Raw p | Holm-adjusted p | Confirmatory decision |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| M − Control | 0.00680501 | +0.6805 | [+0.5014, +0.8641] | +118.84% | +7.385028 | 1.5242159e-13 | 3.0484317e-13 | Statistically supported positive effect |
| W − Control | 0.00311106 | +0.3111 | [+0.1502, +0.4745] | +54.33% | +3.779517 | 0.00015713306 | 0.00015713306 | Statistically supported positive effect |

Decisions use unrounded Holm-adjusted p-values with the strict rule `adjusted p < 0.05`. The Newcombe intervals are individual 95% intervals, not simultaneous or Holm-adjusted intervals. Relative lift is descriptive and is not the primary effect measure.

## Interpretation

- **M versus Control:** Assignment changed the estimated two-week conversion rate by +0.6805 percentage points (individual 95% interval +0.5014 to +0.8641). The frozen Holm rule supports a positive assignment effect.
- **W versus Control:** Assignment changed the estimated two-week conversion rate by +0.3111 percentage points (individual 95% interval +0.1502 to +0.4745). The frozen Holm rule supports a positive assignment effect.

Statistical support does not by itself establish practical importance or profitability. These are effects of email **assignment**, not of opening or reading an email. The two treatment estimates do not test Mens versus Womens superiority. Results from this historical population do not guarantee performance in a current campaign.

## Numerical reconciliation

The primary CSV aggregation and a second Independent SQLite GROUP BY over projected segment and conversion agreed exactly on all arm denominators and purchase counts. The reconciled total was 64,000. Effect directions, probability/percentage-point units, score-test outputs, individual confidence intervals, the two-test Holm adjustment, and decision labels were checked before publication. This is an internal numerical cross-check, not an independent external review.

## Limitations

The source lacks a customer identifier, so customer uniqueness cannot be independently verified; duplicate-looking pre-treatment profiles were retained. Causal interpretation also assumes the documented random assignment, no material cross-customer interference, reliable measurement, and consistent treatment definitions. The historical population and campaign context may not transport to current customers.

## Deviations from pre-specified plan

No methodological deviations occurred in Stage A. The previously disclosed approximate pooled-rate exposure remains distinct from arm-level outcome exposure and did not alter the frozen methods.

## Reproduction

```powershell
.\.venv\Scripts\python.exe -m src.analyze_primary_effects
.\.venv\Scripts\python.exe -m pytest
```

Stage A is complete. Stage B requires separate approval and was not performed.
