# Analysis log

## 2026-11-29 — Issue #4 Stage A pre-outcome gate

This entry was created before calculating or inspecting any treatment-arm-level
conversion result for Stage A.

### Frozen authority and repository state

- Repository: `rihua-tech/hillstrom-ab-testing`.
- Frozen analysis plan: annotated tag `plan-v1.1`, resolving to commit
  `258866fd23f3b82c07827f55bd0f37467d941295`.
- Stage A base: synchronized `origin/main` at Phase 2 merge commit
  `72f321b4c9f6fd4bc1198593b12b49cabc5d8c31`.
- Development branch: `phase3/treatment-effect-inference`.
- The preflight working tree was clean and local `main` was neither ahead of
  nor behind `origin/main`.

### Accepted prerequisite gates

- Issue #2 was closed on 2026-11-27 New York time. PR #8 was merged as
  `4b4ae7bedd40a38e75259c848a93f4e48bbc69e4`; its reviewed CI run
  [46101423558](https://github.com/rihua-tech/hillstrom-ab-testing/actions/runs/46101423558)
  passed. Subsequent final-head and post-merge CI are recorded below.
- The Phase 1.7 acceptance evidence records 64,000 retained records; zero
  missing or invalid `segment` and `conversion` values; SRM PASS; all frozen
  pre-treatment balance diagnostics below the review threshold; and exact
  Python/SQLite assignment-count reconciliation.
- Phase 1 assignment counts were Control 21,306, M 21,307, and W 21,387.
- The 420 duplicate-looking pre-treatment profile groups remain an accepted
  `REVIEW`, not a `HOLD`. Because the source has no customer identifier, the
  records cannot be established as duplicate customers. All records will be
  retained without deduplication.
- Issue #3 was closed on 2026-11-28 New York time. PR #9 was merged as
  `72f321b4c9f6fd4bc1198593b12b49cabc5d8c31` after the six frozen synthetic
  scenarios passed their specified diagnostics. The validation used seed
  `20261113`, 2,000 replications per scenario, a shared Control, the explicit
  score-test correction, individual Newcombe intervals, and the two-test Holm
  family.

### Stage A authorization and stop conditions

The repository owner explicitly authorized only the two primary conversion
contrasts: Mens E-Mail versus No E-Mail and Womens E-Mail versus No E-Mail.
Stage B outcomes and analyses remain prohibited. Before outcome inference, the
local CSV must match the recorded SHA-256 and the Phase 1.7 workflow must pass
again with exactly 64,000 records and the accepted assignment counts. Any
checksum mismatch, unresolved `HOLD`, invalid assignment or primary outcome,
failed reconciliation, or new material concern stops Stage A before arm-level
conversion results are generated.

### Phase 1.7 gate rerun

The documented Phase 1.7 workflow was rerun on 2026-11-29 before Stage A
outcome access. The local CSV matched SHA-256
`0e5893329d8b93cefecc571777672028290ab69865718020c78c7284f291aece`.
Schema validation passed with 12 expected fields and 64,000 records. The pooled
quality audit again found zero missing or invalid values in every field and
zero records for each pooled consistency rule. It retained the accepted
duplicate-profile `REVIEW` and returned no confirmatory-inference hold.

SRM passed with chi-square `0.20253125000000002`, 2 degrees of freedom, and
p-value `0.9036929575604196`. Pre-treatment balance passed with no unrounded
absolute SMD above `0.10`. The Python/SQLite assignment reconciliation passed
with zero differences, zero missing assignments, and zero illegal assignments.
The rerun reproduced Control 21,306, M 21,307, W 21,387, totaling 64,000.

All Stage A data and prerequisite acceptance gates therefore passed. Primary
conversion inference may proceed under the limited authorization above.

## 2026-11-29 — Issue #4 Stage A execution

The Stage A workflow projected only `segment` and `conversion`. It retained all
64,000 randomized records and produced the following reconciled arm summaries:

| Arm | Randomized | Conversions | Non-conversions | Conversion rate |
| --- | ---: | ---: | ---: | ---: |
| Control | 21,306 | 122 | 21,184 | 0.5726% |
| M | 21,307 | 267 | 21,040 | 1.2531% |
| W | 21,387 | 189 | 21,198 | 0.8837% |

M minus Control was `0.006805006519615695` (+0.6805006519615695
percentage points), with individual 95% Newcombe interval
`[0.005014344671481532, 0.008640723396917826]`, score statistic
`7.3850277571142815`, raw p-value `1.5242158729730503e-13`, and
Holm-adjusted p-value `3.0484317459461007e-13`. The frozen rule classifies it
as a statistically supported positive effect. Descriptive relative lift was
`1.188421876286328` (+118.84%).

W minus Control was `0.003111057511085258` (+0.3111057511085258
percentage points), with individual 95% Newcombe interval
`[0.001501657131877008, 0.004745471313672931]`, score statistic
`3.779516693688105`, raw and Holm-adjusted p-value
`0.00015713305889762766`. The frozen rule classifies it as a statistically
supported positive effect. Descriptive relative lift was
`0.5433130436982172` (+54.33%).

The primary CSV aggregation and a second SQLite `GROUP BY` over only
`segment` and `conversion` agreed exactly. A separate direct invocation of the
pinned statsmodels APIs reproduced both risk differences, score statistics,
p-values, confidence intervals, and Holm-adjusted p-values exactly. This was
an internal numerical self-check, not an independent external review.

No visit, spend, regression-adjusted, subgroup, interaction, head-to-head, or
profitability analysis was performed. Stage A is complete; Stage B remains
pending separate approval.

### Local validation and reproducibility

- `pip check`: passed with no broken requirements.
- `ruff check .`: passed.
- `pytest`: 116 tests passed; historical-data access is not required by tests.
- `git diff --check`: passed.
- A fresh Stage A run with analysis date `2026-11-29` reproduced the committed
  JSON and Markdown byte-for-byte. Their SHA-256 values were respectively
  `02c5200bd681069d9332bb6bd3607ab636e1b78726208fac849e28e37b9bd379`
  and `fe5682baee7229026d71281faf941de36cc007afb223ce0c3304c400467946c9`.
- The frozen plan and tag identity were unchanged. The canonical Phase 2
  simulation report and JSON had no diff. The raw CSV remained ignored and no
  path under `data/raw/` was tracked.

## 2026-11-29 — Stage B authorization before supporting outcome access

The owner accepted Stage A at `df37fd645ba8ca7a3221bcfbdc9d1a2abbce23f4`
after GPT statistical and technical review, Claude Code reproduction using
pandas' C parser and separate mathematical calculations, and the owner's
Level 1–3 understanding assessment. Local HEAD and Draft PR #10 matched that
commit. Issues #2 and #3 were closed. Phase 1 final-head and merge CI were
verified, and Phase 2 acceptance remains at merged PR #9.

The owner authorized the two secondary outcomes, the frozen Lin/HC3 precision
analysis, and the two frozen moderator analyses in Issue #4. The authority
remains the annotated `plan-v1.1` tag at
`258866fd23f3b82c07827f55bd0f37467d941295`. Issue #5 remains pending.

Pre-fit implementation clarifications: median-impute numeric features on
their original scale before applying log1p to history. Center after encoding
using pooled rows. Use the alphabetically first observed nonmissing level as
the reference, encoding Missing separately when observed. Use a single
PCG64 stream, draw in Control/M/W order within each bootstrap replicate,
and take linear percentiles. Descriptive subgroup intervals use Newcombe.

### Stage B Phase 1.7 gate rerun

The local CSV matched the recorded SHA-256 before the documented Phase 1.7
workflow ran. Schema passed at 64,000 records. The pooled audit found zero
missing or invalid values and zero pooled consistency flags. Its 420
duplicate-looking pre-treatment profiles remained an accepted REVIEW.
SRM passed (chi-square 0.20253125, p = 0.9036929575604196), baseline balance
passed, and SQL reconciled Control 21,306, M 21,307, and W 21,387 exactly.
The run retained every record and found no HOLD.

### Phase 1 CI evidence verified during Stage B

PR #8's final head was `ea3234e9ca349dac302dc2fb0952f28128a41af7`. The
[push run](https://github.com/rihua-tech/hillstrom-ab-testing/actions/runs/46103845786)
and [PR run](https://github.com/rihua-tech/hillstrom-ab-testing/actions/runs/46103848913)
both passed on that head. The
[post-merge run](https://github.com/rihua-tech/hillstrom-ab-testing/actions/runs/46106179978)
passed on `4b4ae7bedd40a38e75259c848a93f4e48bbc69e4`. Earlier CI
references document the reviewed baseline and precede those runs.

### Stage B execution and internal verification

The supporting workflow retained all 64,000 records. It ran the separate
four-test visit/revenue Holm family, the fully interacted Lin/HC3 model with
nine pooled-centered features and a comparable unadjusted model, and the
separate four-test moderator Holm family. Both bootstrap intervals used the
same Control draw within each of 2,000 replicates (seed `20261113`). The
pooled history median was USD 158.11, with ties assigned to low history.

An internal reviewer-path calculation used pandas' C parser with numeric
columns, direct pinned SciPy Welch and statsmodels score/Newcombe calls,
separate Holm arithmetic, and independent arm-block HC3 formulas. Counts,
estimates, intervals and decisions reconciled within floating-point roundoff.
Subgroup counts reconciled on both moderator splits. SVG values matched JSON,
and the Markdown was rendered from the JSON. A fresh run to temporary paths
reproduced both current Stage A artifacts, both Stage B artifacts, and all
five figures byte-for-byte on the pinned local environment.

Every unrounded primary arm and contrast field matched the original JSON in
`df37fd645ba8ca7a3221bcfbdc9d1a2abbce23f4` exactly. The reconciliation method
label and report prose were edited for F1–F3. The earlier file hashes above
refer to the original Stage A artifacts, while the reproducibility check
here compares the corrected artifacts. The Python and SQLite paths use the
same parser and validation with separate aggregation. Claude Code's Stage A
reproduction was independent. The Stage B checks here are internal.

F4 was verified against the final PR #8 and merge CI above. F5 is covered
by a real all-zero synthetic primary dataset that triggers the existing
undefined-score-test failure. The pooled-centering follow-up uses unequal
arm means and a heterogeneous synthetic effect with a known pooled target.
Explicit Control-only and within-arm alternatives both miss that target.
Dependency checks, Ruff, and all 126 tests passed locally. Tests use
synthetic data. The frozen plan, tag and canonical Phase 2 results were
preserved. No new methodological deviation was recorded.

### Issue #4 acceptance assessment

| Issue item | Assessment | Evidence |
| --- | --- | --- |
| A1: Prerequisite gates, tag and ITT population | Met | Dated Stage A/Stage B entries and reconciled 64,000 records |
| A2: Both primary conversion RDs | Met | Accepted Stage A report and exact numerical preservation |
| A3: Primary score tests, two-test Holm, arm counts and intervals | Met | Accepted Stage A JSON and report |
| A4: Tested Stage A checkpoint precedes supporting outcome access | Met | Accepted commit `df37fd6` and Stage B authorization entry |
| B1: Visit and spend ITT, four-test Holm and bootstrap | Met | Supporting report and JSON |
| B2: Lin/HC3 and both moderators with four-test interaction Holm | Met | Supporting report and JSON |
| B3: Synthetic tests, figures, limitations, deviations and separate delivery | Met | Stage B implementation, test suite and five SVGs |
| Done: Frozen estimands, denominators, methods, families and passing tests | Met | Internal numerical verification above |
| Done: Individual intervals and valid between-arm interpretation | Met | Both reports and figure labels |
| Done: Scope boundary, uncertainty and transparency | Met | Reports, implementation clarifications and this log |
| Consolidated independent review and owner acceptance | Pending | Draft PR #10 |

## 2026-11-29 — Issue #5 business decision analysis

The owner accepted both Issue #4 stages and authorized Issue #5. Issue #4 was
closed, PR #10 merged at `9063e1ab30a57069cd4599b3c320b267b150741d`, and
[post-merge CI](https://github.com/rihua-tech/hillstrom-ab-testing/actions/runs/46322030937)
passed on that commit. The branch `phase4/business-decision-analysis` was
created from clean, synchronized main at the merge. The accepted Stage A
and Stage B checkpoints were `df37fd645ba8ca7a3221bcfbdc9d1a2abbce23f4` and
`b8a28890c28c310a45adeddf8590554fe0281be0`. The annotated `plan-v1.1` tag
resolves to `258866fd23f3b82c07827f55bd0f37467d941295`.

### Accepted aggregate inputs and calculation conventions

| Artifact | SHA-256 of LF-normalized bytes |
| --- | --- |
| `reports/primary-inference-results.json` | `cf7543287a88c580cfed22dc4e576f0c9ae9b769dbf4512315925e9459140a08` |
| `reports/supporting-inference-results.json` | `d5dba83947115bbd45f8595eee0c9a66624ec127416b4bcfd8406c20d31e3352` |

The normalized bytes matched the accepted merge blobs exactly. Embedded
primary arms and contrasts matched the standalone source at full precision.
The business workflow used the two JSON files. It performed no new inference,
accessed no raw CSV, and preserved the Issue #4 inference code and artifacts,
frozen plan and tag, and canonical Phase 2 outputs.

Issue #5 conventions classify unrounded Welch-bound scenarios as positive
throughout if the lower value exceeds zero, negative throughout if the upper
value is below zero, and uncertain otherwise. Point signs are recorded
separately. Decimal arithmetic preserves exact zero boundaries. These are
descriptive reporting conventions for assumed economics. No frozen method
or decision rule was changed.

### Execution and internal verification

Two conversion impacts, two scaled revenue impacts, 18 contribution scenarios,
and six break-even rows were generated. A separate rational-arithmetic check
from the source JSON verified point estimates, scaled intervals, costs, signs,
categories and zero contribution at each break-even cost. Markdown and the
memo agreed with the JSON. Both SVGs embedded the matching plotted values.
All five artifacts regenerated byte-for-byte in a temporary output directory
and in a separate working directory containing only the two aggregate inputs.
Dependency checks, Ruff, Git whitespace checks and 154 tests passed, including
all 126 prior tests. These checks are internal. Independent review and owner
acceptance of Issue #5 are pending.

### Issue #5 acceptance assessment

| Issue #5 criterion | Assessment | Evidence |
| --- | --- | --- |
| Task 1: Incremental conversions per 1,000 | Met | Both confirmed ITT effects and Newcombe endpoints scaled by 1,000 |
| Task 2: Incremental revenue per randomized customer | Met | Includes zero spenders, with Welch and bootstrap intervals |
| Task 3: Locked sensitivity grid and Welch-bound scenarios | Met | Nine per strategy, 18 in total, including every unfavorable case |
| Task 4: Break-even cost and uncertainty | Met | Six threshold rows and zero-contribution reconciliation |
| Task 5: Executive memo and conditional recommendation | Met | One-page memo to Marketing and Finance |
| Task 6: Fixed costs, historical limitations and conditional interpretation | Met | Memo and technical report document the assumptions and interpretation |
| Done when: Calculations and locked grid reproducible | Met | Byte-identical regeneration and independent arithmetic check |
| Done when: CI ranges correctly qualified | Met | Individual Welch-based, fixed-assumption scenarios throughout |
| Done when: Revenue kept distinct from profit, uncertainty reflected | Met | Hypothetical assumptions and conditional prospective-test recommendation |
| Independent business and technical review and owner acceptance | Pending | Issue #5 final acceptance gate |

## Issue #6 final QA and portfolio release preparation

Preflight confirmed Issue #5 merged at `95d7a9f`, green main CI, closed
Issues #1–#5, and the annotated `plan-v1.1` target. The portfolio branch was
created from the accepted main baseline.

- **Reproduce.** A fresh pinned environment in an isolated checkout ran the
  checksum-verified Phase 1.7 gates, the six-scenario full simulation, both
  inference stages and figures, and the business workflow with and without
  `data/`. The [reproduction evidence](../REPRODUCE.md#issue-6-reproduction-evidence)
  records exact matches and the single-thread Lin/HC3 roundoff. Default
  threading reproduced the affected Stage B JSON and SVG exactly.
- **Regression.** P3-2 regenerates all five Issue #5 artifacts from the two
  committed inference JSONs and compares LF-normalized bytes. The
  release suite has 158 tests, including the 155 accepted baseline tests.
- **README and PDF.** Headline values are checked against the accepted JSONs.
  The brief uses native ReportLab text and heatmap cells. PDFium confirmed
  one US Letter page and selectable values. The rendered page was visually
  checked for clipping and overlap.
- **Hygiene.** Checked links, tracked files, and ignore rules. The owner
  authorized the MIT code license. The dataset usage and redistribution
  status is recorded in the [data policy](../data/README.md).
- **Release.** The [draft release notes](release-notes.md) identify the PDF
  as the planned asset. Independent review, owner acceptance, merge, and
  green main CI are prerequisites to tagging and publication.
