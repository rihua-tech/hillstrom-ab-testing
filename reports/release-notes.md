# v1.0.0 — Hillstrom A/B/n Testing & Causal Impact Analysis

This release analyzes whether promotional email assignments increased
two-week purchasing in Kevin Hillstrom's historical public experiment and
under what assumed costs and margins a campaign could be worth sending.

## Design and findings

The analysis retains all 64,000 randomized customers in their assigned arms.
Each email strategy is compared separately with no-email Control.

- **Confirmatory conversion.** Mens added an estimated 6.81 purchases per
  1,000 eligible customers (individual 95% Newcombe CI 5.01–8.64). Womens added
  3.11 (1.50–4.75). Both effects met the prespecified Holm decision rule.
- **Exploratory revenue.** Mens added an estimated $0.7698 per randomized
  customer (individual 95% Welch CI $0.4851–$1.0545). Womens added $0.4244
  ($0.1690–$0.6799). The estimates include zero spenders.
- **Hypothetical contribution.** At 10,000 comparable customers per strategy,
  a 40% margin, and $0.05 email cost per customer, modeled net contribution is
  $2,579.31 for Mens (Welch-bound range $1,440.56–$3,718.06) and $1,197.65
  for Womens ($175.83–$2,219.47).

Keep both strategies under consideration. Verify current incremental costs
and contribution margins, then confirm the economics and applicability in a
prospective randomized test with a no-email holdout.

## Validation and reproduction

The workflow combines checksum and schema checks, pooled quality review,
sample-ratio and balance diagnostics, SQLite reconciliation, and six
prespecified synthetic scenarios. The
[reproduction guide](../REPRODUCE.md) records the clean-checkout procedure and
environment. CI tests verify the business artifacts, README headline values,
and PDF build from the committed aggregates.

## Limitations and links

The historical audience and campaign may differ from a current rollout.
Individual intervals reflect historical sampling uncertainty. The economic
scenarios use hypothetical inputs, exclude fixed costs, and depend on
transportability. The experiment measured spending and compared each email
separately against Control.

[Frozen plan](https://github.com/rihua-tech/hillstrom-ab-testing/blob/plan-v1.1/01-experiment-analysis-plan.md) ·
[Validation](simulation-validation.md) · [Primary results](primary-inference.md) ·
[Supporting results](supporting-inference.md) · [Business analysis](business-impact-analysis.md) ·
[Decision memo](business-decision-memo.md)

Dataset: Kevin Hillstrom, [MineThatData E-Mail Analytics and Data Mining Challenge](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html)
(2008). See the [usage and attribution policy](../data/README.md).

## Published release and current brief

The [published v1.0.0 release](https://github.com/rihua-tech/hillstrom-ab-testing/releases/tag/v1.0.0)
includes the original [Business Decision Brief PDF](https://github.com/rihua-tech/hillstrom-ab-testing/releases/download/v1.0.0/business-decision-brief.pdf)
as its historical release asset.

[PR #14](https://github.com/rihua-tech/hillstrom-ab-testing/pull/14) later
redesigned the brief on `main`. The current
[canonical PDF](business-decision-brief.pdf) and
[repository-root copy](../business-decision-brief.pdf) are byte-identical.
