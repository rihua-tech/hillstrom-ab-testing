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
  passed.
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
