# Marketing Campaign A/B/n Testing & Causal Impact Analysis

[![CI](https://github.com/rihua-tech/hillstrom-ab-testing/actions/workflows/ci.yml/badge.svg)](https://github.com/rihua-tech/hillstrom-ab-testing/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/rihua-tech/hillstrom-ab-testing)](https://github.com/rihua-tech/hillstrom-ab-testing/releases/latest)

Both promotional email assignments increased purchases in a historical
randomized experiment with 64,000 customers, three experimental arms, and a
two-week outcome window. Whether sending is worth the cost depends on how much
incremental revenue the emails generate, how much of it the business keeps, and
what the campaign costs. This project estimates the purchase lift and models
those economics.

**[Download the one-page Business Decision Brief (PDF)](business-decision-brief.pdf)**

## Business Questions & Answers

<!-- headlines:start -->

### Q1. Do promotional emails increase purchase conversion?

**Yes. Both email assignments increased two-week purchase conversion
compared with no email.** Each comparison met the prespecified confirmatory
rule after Holm correction.

| Email strategy | Conversion rate | Additional buyers per 1,000 | Individual 95% CI |
|---|---:|---:|---:|
| No-email control | 0.57% | — | — |
| Men's email | 1.25% | +6.81 | 5.01–8.64 |
| Women's email | 0.88% | +3.11 | 1.50–4.75 |

The estimates use **intention-to-treat**: all customers are analyzed as assigned.
The table gives individual Newcombe intervals for additional buyers per 1,000
assigned customers. The chart expresses the same gains in percentage points.
Dots show the estimated gains, and bars show the uncertainty around each estimate.
Zero denotes no difference versus the no-email group. Both intervals lie above
zero. Each strategy was tested against the shared control.

![Estimated two-week purchase conversion gains versus no email, with individual Newcombe intervals](figures/primary-conversion.svg)

### Q2. When is sending a promotional email worth the cost?

**Both strategies have positive modeled net contribution in the illustrative
scenario.** Assume 10,000 comparable customers per strategy, a 40% contribution
margin, and a $0.05 email cost per customer. The model excludes fixed costs.

| Strategy | Incremental revenue/customer | Modeled net contribution | Break-even cost/customer |
|---|---:|---:|---:|
| Men's email | +$0.77 | $2,579 | $0.31 |
| Women's email | +$0.42 | $1,198 | $0.17 |

The exploratory revenue estimates compare average spending per assigned
customer with no email and include zero spenders. The individual 95% Welch
revenue intervals are $0.49–$1.05 for men's email and $0.17–$0.68 for women's email.

Applying the assumed margin and cost to the Welch endpoints gives modeled
contribution ranges of $1,441–$3,718 for men's email and $176–$2,219 for women's email.
The break-even figures are point estimates of the email cost per customer at
which modeled contribution reaches zero under the assumed margin.

<!-- headlines:end -->

## Business Insights & Recommendations

**Keep both campaigns under consideration.** Higher per-customer costs or
lower margins can erase the modeled gains.

The heatmap shows how modeled net contribution changes with assumed margins and
email costs. Colors represent the magnitude and direction of point estimates,
using a shared scale centered at zero. See the
[business impact analysis](reports/business-impact-analysis.md) for Welch-bound
uncertainty scenarios.

![Modeled net contribution by assumed margin and email cost for each strategy](figures/contribution-sensitivity.svg)

**Validate current campaign economics before rollout.** Ask Finance to verify
incremental delivery costs, margins after returns and fulfillment, and fixed
costs. Then test the campaigns with a current audience and a randomized
no-email holdout. The historical study measured spending. Profit and ROI were
unobserved, and the modeled ranking does not establish that one email is
statistically superior.

## Data & Experimental Design

The 2008 Hillstrom experiment randomized 64,000 customers across three arms:
an email featuring men's merchandise, an email featuring women's merchandise,
and no email. Outcomes were tracked for two weeks after the campaign.
Purchase conversion was the primary outcome. Website visits and revenue per
assigned customer were secondary.

The [frozen analysis plan](https://github.com/rihua-tech/hillstrom-ab-testing/blob/plan-v1.1/01-experiment-analysis-plan.md)
defines the comparisons and decision rules. The [analysis log](reports/analysis-log.md)
records the freeze, approvals, and reproducibility checks.

## Statistical Methods & Validation

| Stage | What was done |
|---|---|
| [Data and randomization checks](reports/data-quality-audit.md) | Verified the dataset checksum, schema, and pooled data quality. Checked sample-ratio mismatch (SRM) and pre-treatment balance, and reconciled counts independently in SQLite. |
| [Confirmatory conversion](reports/primary-inference.md) | Estimated absolute intention-to-treat risk differences. Used two-proportion score tests, Holm correction across the two comparisons, and individual Newcombe intervals. |
| [Supporting inference](reports/supporting-inference.md) | Used Welch intervals and bootstrap sensitivity checks for revenue. Evaluated covariate adjustment with Lin regression and HC3 robust standard errors, plus prespecified moderators. Applied separate Holm corrections for secondary outcomes and moderator interactions. |
| [Simulation validation](reports/simulation-validation.md) | Used synthetic A/A and known-effect scenarios to check false-positive rates, family-wise error, bias, and interval coverage. |

## Technical Skills

- **Python and SQL:** Data validation and analysis with pandas, NumPy, SciPy,
  and statsmodels, plus independent reconciliation in SQLite.
- **Experimental design and statistical inference:** Multi-arm experiments,
  intention-to-treat estimation, multiple-testing control, and simulation.
- **Business analytics:** Translate treatment effects into incremental buyers,
  scenario-based contribution, and break-even costs.
- **Reproducibility and software quality:** Pinned dependencies, documented
  data fingerprints, pytest regression checks, Ruff, and GitHub Actions.

## Key Limitations

- **Historical applicability.** The 2008 audience, creative, seasonality, and
  deliverability may differ from a current campaign. The intervals reflect
  sampling uncertainty for historical effects.
- **Research provenance.** The plan was written after the original experiment.
  It records prior exposure to an unverified approximate pooled conversion
  rate before the v1.1 simulation supplements were chosen. See the
  [freeze and disclosure](01-experiment-analysis-plan.md).
- **Customer identity and guardrails.** The dataset lacks unique customer IDs,
  so customer uniqueness could not be independently verified. Unsubscribes
  and other campaign guardrail metrics were unavailable.
- **Comparison scope.** No direct confirmatory comparison between the two email
  strategies was conducted. Revenue effects are exploratory.
- **Economics.** The model assumes margins and email costs, excludes fixed
  costs, and omits uncertainty about those inputs. Actual margins, costs,
  profit, and ROI were not measured.

## Reports & Deliverables

| Deliverable | Where to find it |
|---|---|
| Business decision | [Canonical one-page brief (PDF)](reports/business-decision-brief.pdf) · [Decision memo](reports/business-decision-memo.md) |
| Scenario economics | [Business impact analysis](reports/business-impact-analysis.md) · [Accepted results JSON](reports/business-impact-results.json) · [Break-even figure](figures/break-even-email-cost.svg) |
| Technical evidence | [Primary inference](reports/primary-inference.md) · [Supporting inference](reports/supporting-inference.md) · [All figures](figures/) |
| Portfolio release | [Release notes](reports/release-notes.md) · [Published v1.0.0 release](https://github.com/rihua-tech/hillstrom-ab-testing/releases/tag/v1.0.0) |

## Reproducibility & Project Structure

With Python 3.12.10 and an active virtual environment, run the portfolio
checks from the repository root. These tests use synthetic fixtures and committed
aggregates, so the raw dataset is unnecessary for this step.

```sh
python -m pip install -r requirements.txt -r requirements-release.txt
python -m pytest
```

The [reproduction guide](REPRODUCE.md) covers the full local workflow, CSV
checksum, and aggregate-only PDF build. See the [development setup](DEVELOPMENT.md)
for environment and lint commands.

| Path | Contents |
|---|---|
| [`src/`](src/) and [`sql/`](sql/) | Analysis and report generation in Python, with independent SQLite reconciliation |
| [`tests/`](tests/) | Statistical, data quality, and portfolio regression checks |
| [`reports/`](reports/) and [`figures/`](figures/) | Official reports, accepted aggregate results, and figures |
| [`data/`](data/) | Source provenance and usage policy. The raw CSV stays local and Git-ignored. |

## Data Attribution & License

Data come from Kevin Hillstrom's 2008
[MineThatData E-Mail Analytics and Data Mining Challenge](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html).
The [MIT license](LICENSE) covers the project code. Dataset redistribution
permission has not been verified. See the [data provenance and usage policy](data/README.md).
