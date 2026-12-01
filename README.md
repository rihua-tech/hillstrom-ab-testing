# Marketing Campaign A/B/n Testing & Causal Impact Analysis

[![CI](https://github.com/rihua-tech/hillstrom-ab-testing/actions/workflows/ci.yml/badge.svg)](https://github.com/rihua-tech/hillstrom-ab-testing/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/rihua-tech/hillstrom-ab-testing)](https://github.com/rihua-tech/hillstrom-ab-testing/releases/latest)

**Stack:** Python · SQL (SQLite) · pandas · NumPy · SciPy · statsmodels · pytest · GitHub Actions

📄 **[Read the one-page Business Decision Brief (PDF)](reports/business-decision-brief.pdf)**

**Do promotional emails actually make more customers buy, and when is sending them worth the cost?**

The [frozen analysis plan](01-experiment-analysis-plan.md#3-estimands-primary-metric-and-hypotheses) defines the effects of email assignment. The historical Hillstrom experiment randomized 64,000 customers across Mens email, Womens email, and no-email Control.

<!-- headlines:start -->
- **Confirmatory conversion, Mens** +6.81 purchases per 1,000 eligible customers (individual 95% Newcombe CI 5.01–8.64).
- **Confirmatory conversion, Womens** +3.11 purchases per 1,000 eligible customers (individual 95% Newcombe CI 1.50–4.75).
- **Exploratory revenue, Mens** +$0.7698 per assigned customer (individual 95% Welch CI $0.4851–$1.0545).
- **Exploratory revenue, Womens** +$0.4244 per assigned customer (individual 95% Welch CI $0.1690–$0.6799).
- **Hypothetical net contribution** At 10,000 customers per strategy, 40% margin, and $0.05 email cost per customer, Mens models $2,579.31 (Welch-bound range $1,440.56–$3,718.06) and Womens $1,197.65 ($175.83–$2,219.47).
<!-- headlines:end -->

Effects are versus no-email Control. Both conversion effects were supported after Holm correction, and revenue includes zero spenders.

![Two-week conversion effects versus no email with individual Newcombe intervals](figures/primary-conversion.svg)

**Recommendation.** Keep both strategies under consideration. Verify current contribution margins and costs, then confirm applicability and economics in a prospective randomized test with a no-email holdout before rollout.

## Workflow

[Frozen plan](https://github.com/rihua-tech/hillstrom-ab-testing/blob/plan-v1.1/01-experiment-analysis-plan.md) →
[Data checks and SRM](reports/data-quality-audit.md) →
[Simulation validation](reports/simulation-validation.md) →
[Primary](reports/primary-inference.md) and [supporting inference](reports/supporting-inference.md) →
[Business sensitivity](reports/business-impact-analysis.md) →
[Decision memo](reports/business-decision-memo.md)

- **Randomization checks** Schema and pooled quality checks, sample-ratio mismatch (SRM), baseline balance, and independent SQLite counts.
- **Inference** Intention-to-treat risk differences, two-proportion score tests, individual Newcombe intervals, and separate Holm families for conversion, secondary outcomes, and moderator interactions.
- **Supporting analyses** Welch intervals with bootstrap sensitivity for revenue, secondary Lin/HC3 precision analysis, and prespecified moderators. Synthetic A/A and known-effect simulations validated the implementation under the frozen designs.

## Deliverables and quick start

[One-page business brief](reports/business-decision-brief.pdf) ·
[Business results JSON](reports/business-impact-results.json) ·
[Contribution heatmap](figures/contribution-sensitivity.svg) ·
[All figures](figures/) ·
[Analysis log](reports/analysis-log.md) ·
[Release notes](reports/release-notes.md)

Use Python 3.12 and install `requirements.txt` and `requirements-release.txt`. Run `python -m pytest` for tests that use synthetic fixtures or committed aggregates. The [reproduction guide](REPRODUCE.md) covers the full local run, raw CSV checksum, and aggregate-only builds.

## Limitations and attribution

This is a prespecified analysis of a historical public experiment. The plan was written after the original trial and records what was known before the freeze. Without unique customer IDs, customer uniqueness cannot be verified independently.

The historical audience and creative may differ from a current campaign. Each email was evaluated separately against Control. Revenue measures customer spending. The contribution grid uses assumed margins and costs and excludes fixed costs. Actual margins, campaign costs, profit, and ROI were not measured.

Dataset: Kevin Hillstrom, [MineThatData E-Mail Analytics and Data Mining Challenge](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html) (2008). See the [data provenance and usage policy](data/README.md). The [MIT license](LICENSE) covers the project code. The dataset remains subject to its documented usage and redistribution status.
