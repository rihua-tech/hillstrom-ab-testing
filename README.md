# Marketing Campaign A/B/n Testing & Causal Impact Analysis

**Dataset:** Hillstrom / MineThatData Email Marketing Experiment (~64,000 randomized customers; three arms)  
**Focus:** Randomized experimentation, statistical inference, causal ITT estimates, and business decision-making  
**Stack (implementation phases):** Python, SQL, pandas, SciPy, statsmodels  
**Project status:** Issue #4 inference is accepted. The Issue #5 business
analysis is implemented and awaits independent business and technical review.

## Business question

**Do promotional emails actually make more customers buy, and when is sending them worth the cost?**

Specifically: compared with no email, how does each promotion (men's and women's) affect two-week purchase conversion, and under what margin and sending-cost assumptions is it worth sending?

Formal estimands: [Analysis Plan §3](01-experiment-analysis-plan.md#3-estimands-primary-metric-and-hypotheses).

## Project at a glance

- **Primary outcome:** Two-week purchase conversion among all randomized customers (ITT).
- **Comparison:** Men's and women's merchandise emails **separately** versus randomized no-email Control (not a confirmatory head-to-head email comparison).
- **Core methods:** Two-proportion score tests, effect sizes, individual 95% confidence intervals, Holm family-wise correction, and regression-adjusted precision analysis.
- **Validation:** SRM / baseline balance, synthetic A/A and known-effect simulations, documented plan changes and limitations.
- **Decision output:** Conditional incremental-contribution scenarios from estimated revenue, **assumed** margins and email costs; no fabricated ROI or observed profit claims.

## Analysis integrity

The original plan was preserved in the [first Git commit](https://github.com/rihua-tech/hillstrom-ab-testing/commit/d6fe8f00970805510cfc0af36483a14e486d09f9) before this project's **treatment-arm outcome analysis**. The v1.1 amendment was then preserved in a [separate commit](https://github.com/rihua-tech/hillstrom-ab-testing/commit/258866fd23f3b82c07827f55bd0f37467d941295) and annotated tag, `plan-v1.1`. This is a **pre-specified analysis plan for a historical public experiment**, **not** an original-trial pre-registration. A prior AI-assistant remark about an **unverified pooled conversion rate (~0.9%)** is explicitly disclosed; the v1.1 methodological supplements were selected after that limited pooled-outcome exposure. Confirmation that no arm-level results were examined before the freezes remains a **user attestation**, not something independently verifiable from code or Git history. This later edit only reconciles outdated documentation status after the `plan-v1.1` tag.

Read **[`01-experiment-analysis-plan.md`](01-experiment-analysis-plan.md)** for the locked estimands, primary tests and Holm rule, supplementary MDE scenarios, regression adjustment, simulation validation, and change log.

## Repository map

| Path | Purpose | Current state |
| --- | --- | --- |
| `01-experiment-analysis-plan.md` | Pre-specified plan + versioned pre-arm-level-outcome amendment | v1.0 and v1.1 committed; v1.1 tagged |
| `data/README.md` | Provenance policy; no dataset included | Present |
| `src/` | Validation, inference, and business analysis | Issue #5 implemented |
| `tests/` | Unit and deterministic simulation tests | Synthetic fixtures only |
| `sql/` | Independent data-quality reconciliation | Phase 1 implemented |
| `reports/` | Audit, inference, and business decision reports | Through Issue #5 |
| `figures/` | Reproducible effect-size and business SVGs | Seven figures |
| `.gitignore`, `.editorconfig` | Minimal project hygiene | Present |

## Phase 2 synthetic validation

The reusable inference code and all six frozen synthetic scenarios are implemented.
See the [simulation validation report](reports/simulation-validation.md) and
[machine-readable results](reports/simulation-results.json). These artifacts contain
synthetic results only and do not expose or calibrate to Hillstrom treatment-arm
outcomes. The implementation was accepted through merged PR #9 and closed Issue
#3 before Issue #4 Stage A outcome access.

Reproduce the full 2,000-replication workflow separately from CI:

```powershell
.\.venv\Scripts\python.exe -m src.simulate_experiments
```

## Phase boundaries

**Phase 0:** Complete. The original baseline and the separately documented **v1.1 methodological supplement** were recorded in Git, with v1.1 tagged `plan-v1.1`. Project records state that no dataset was downloaded or analyzed in Phase 0; confirmation of no prior arm-level outcome inspection remains a user-attestation item. Limited exposure to an unverified pooled-rate remark is disclosed.

**Phases 1–2:** Data validation/SRM and synthetic simulation validation are
complete and accepted.

**Phase 3:** Both inference stages were accepted. PR #10 merged the conversion,
secondary outcome, adjustment, and moderator analyses at `9063e1a`.

**Phase 4:** The Issue #5 decision memo and sensitivity analysis await review.

**Phase 5:** Portfolio release is pending Issue #6.

## Dataset attribution

Original experiment: Kevin Hillstrom, *MineThatData E-Mail Analytics And Data Mining Challenge* (2008): https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html

Data-dictionary reference: https://www.uplift-modeling.com/en/v0.3.1/api/datasets/fetch_hillstrom.html

No raw data were downloaded or analyzed in Phase 0. Phase 1 later documented
the local artifact's source, timestamp, usage-terms status, and SHA-256. Raw data
remain intentionally excluded from the repository.

## Inference results and reproduction

See the [Stage A primary report](reports/primary-inference.md), the
[Stage B supporting report](reports/supporting-inference.md), and the
[analysis log](reports/analysis-log.md). Both reports give regeneration commands.
Run the [Phase 1.7 checks](data/README.md#phase-17--full-local-phase-1-workflow)
first. To verify Stage A with its original date and temporary output paths:

```powershell
$stageA = Join-Path ([IO.Path]::GetTempPath()) ('hillstrom-' + [guid]::NewGuid())
$json = Join-Path $stageA 'primary-inference-results.json'
$report = Join-Path $stageA 'primary-inference.md'
.\.venv\Scripts\python.exe -m src.analyze_primary_effects `
    --analysis-date 2026-11-29 --json-path $json --report-path $report
```

The [Stage A JSON](reports/primary-inference-results.json),
[Stage B JSON](reports/supporting-inference-results.json), and
[effect figures](figures/) accompany the reports.

## Business decision analysis

The aggregate-only Issue #5 workflow uses the accepted Issue #4 JSON artifacts.
The report documents how to reproduce the economic scenarios and figures in a
temporary directory. See the [decision memo](reports/business-decision-memo.md),
[technical report](reports/business-impact-analysis.md),
[results JSON](reports/business-impact-results.json),
[contribution sensitivity chart](figures/contribution-sensitivity.svg), and
[break-even email cost chart](figures/break-even-email-cost.svg).
