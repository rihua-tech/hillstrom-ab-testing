# Reproduce the Hillstrom analysis

Use the accepted baseline `95d7a9f` for the Issue #6 verification, or a clean
checkout containing the same accepted analysis artifacts. The run below was
performed from a separate local clone of that baseline with a fresh
`requirements.txt` environment.

- Python 3.12.10, NumPy 2.3.5, pandas 2.3.3, SciPy 1.16.3, statsmodels 0.14.6.
- Windows 11 x64, build 26300. The main run used one OpenBLAS thread.
  An additional Stage B comparison used default threading on the same host.
- Frozen plan `plan-v1.1` at `258866fd23f3b82c07827f55bd0f37467d941295`.
  Accepted Issue #4 merge `9063e1a`, Stage A `df37fd6`, Stage B `b8a2889`.
- Simulation master seed `20261113`, 2,000 replications in each of six
  scenarios (A1, A2, A3, B, C, D). Stage B's revenue bootstrap uses its own
  PCG64 stream with seed `20261113` and 2,000 resamples.

## Local run order

1. Clone the repository outside your working tree and check out the accepted
   baseline. Create a fresh Python 3.12 venv and install `requirements.txt`.
   Verify the clone is clean. Copy an already acquired local CSV only after
   its SHA-256 matches `0e5893329d8b93cefecc571777672028290ab69865718020c78c7284f291aece`.
   Use the Git-ignored path and filename in the [data policy](data/README.md).
2. From the clone root, run the
   [Phase 1.7 workflow](data/README.md#phase-17--full-local-phase-1-workflow)
   in order. Capture CLI output outside the checkout. The checksum, schema,
   pooled audit, SRM, baseline balance, and independent SQLite reconciliation
   precede inference. Stop if a command exits nonzero.
3. Run the full Phase 2 simulation, Stage A, Stage B, the five inference
   figures, and then the five business deliverables to a fresh temp directory.
   Stage B checks its recalculated primary results against the accepted Stage A
   JSON in the checkout. The business workflow reads the committed Issue #4
   JSONs.

```powershell
$python = (Resolve-Path '.venv/Scripts/python.exe').Path
$out = Join-Path ([IO.Path]::GetTempPath()) ('hillstrom-' + [guid]::NewGuid())
$env:OPENBLAS_NUM_THREADS = '1'
& $python -m src.simulate_experiments --seed 20261113 --replications 2000 `
    --json-output (Join-Path $out 'simulation-results.json') `
    --report-output (Join-Path $out 'simulation-validation.md')
if ($LASTEXITCODE) { throw 'Simulation failed' }
& $python -m src.analyze_primary_effects --analysis-date 2026-11-29 `
    --json-path (Join-Path $out 'primary-inference-results.json') `
    --report-path (Join-Path $out 'primary-inference.md')
if ($LASTEXITCODE) { throw 'Stage A failed' }
& $python -m src.analyze_supporting_effects --output-dir $out
if ($LASTEXITCODE) { throw 'Stage B failed' }
& $python -m src.generate_effect_figures `
    (Join-Path $out 'supporting-inference-results.json') --output-dir $out
if ($LASTEXITCODE) { throw 'Inference figures failed' }
& $python -m src.analyze_business_impact --output-dir $out
if ($LASTEXITCODE) { throw 'Business reports failed' }
& $python -m src.generate_business_figures `
    (Join-Path $out 'business-impact-results.json') --output-dir $out
if ($LASTEXITCODE) { throw 'Business figures failed' }
```

4. Repeat the business commands from a separate empty directory with a
   `reports/` folder containing only the two committed Issue #4 JSONs.
   Set `PYTHONPATH` to the checkout root for the two invocations, or copy
   `src/` there. Use the fresh venv's absolute Python executable and a new
   output directory. Verify this directory has no `data/` folder.
5. For each generated Markdown, JSON, and SVG, compare bytes with its
   same-named file under `reports/` or `figures/`, replacing CRLF with LF on
   both sides. Compare Phase 1 CLI evidence with the committed
   [consolidated audit](reports/data-quality-audit.md). For a formatting or
   platform difference, inspect the differing fields, rendered values and
   decisions. If any material discrepancy appears, stop and report it.
   Preserve the accepted artifacts.

## Issue #6 reproduction evidence

| Phase | Comparison against the accepted baseline |
| --- | --- |
| Phase 1.7 | CLI evidence matched the audit: schema, zero missing or invalid fields, four zero-count pooled consistency checks, accepted duplicate-profile REVIEW, SRM `p = 0.9036929575604196`, all 42 balance differences at reported precision, and exact SQLite reconciliation. |
| Phase 2 | Both canonical files matched after LF normalization. All six scenarios ran at 2,000 replications per scenario and passed their recorded diagnostics. |
| Issue #4 Stage A | Both files matched after LF normalization using analysis date `2026-11-29`. |
| Issue #4 Stage B and figures | With one OpenBLAS thread, Stage B Markdown and four figures matched exactly after LF normalization. The Stage B JSON and Lin precision SVG matched to floating-point roundoff. With the thread override removed, both Stage B files and all five figures matched after LF normalization. |
| Issue #5 | All five deliverables matched after LF normalization in both the regular isolated checkout and the aggregate-only directory with no `data/`. |

The single-thread Stage B comparison found differences only in the following
fields. Each maximum is across both arms.

| Artifact and field | Maximum absolute difference |
| --- | ---: |
| JSON Lin adjusted estimate | 9.54 × 10⁻¹⁸ |
| JSON Lin adjusted CI lower endpoint | 8.67 × 10⁻¹⁸ |
| JSON Lin adjusted CI upper endpoint | 1.04 × 10⁻¹⁷ |
| JSON Lin adjusted standard error | 5.42 × 10⁻¹⁹ |
| JSON Lin adjusted p-value | 5.42 × 10⁻¹⁸ |
| JSON Lin variance reduction | 1.33 × 10⁻¹⁵ |
| SVG adjusted `data-estimate` (percentage points) | 9.99 × 10⁻¹⁶ |
| SVG adjusted `data-low` (percentage points) | 8.60 × 10⁻¹⁶ |
| SVG adjusted `data-high` (percentage points) | 9.99 × 10⁻¹⁶ |

The SVG labels and plotted coordinates were identical. Every reported value
and decision matched. All 64,000 randomized records were retained under ITT:
21,306 Control, 21,307 Mens, and 21,387 Womens. The three Holm families were
conversion (two tests), visit and spend (four), and moderators (four).
Intervals are individual. Revenue includes zero spenders. Lin/HC3 is a
supporting precision analysis. Each primary effect compares its assigned
email arm with the shared Control.

## Aggregate-only release checks

On the portfolio branch, install the separate PDF build requirements and
run the same quality checks as CI. The PDF command below writes to a temp
path for verification.

```powershell
$python = (Resolve-Path '.venv/Scripts/python.exe').Path
$out = Join-Path ([IO.Path]::GetTempPath()) ('hillstrom-brief-' + [guid]::NewGuid())
& $python -m pip install -r requirements-release.txt
& $python -m pip check
& $python -m ruff check .
& $python -m pytest
git diff --check
& $python -m src.generate_business_brief --output (Join-Path $out 'brief.pdf')
```

To regenerate the briefs, run `python -m src.generate_business_brief` from
the repository root with Python 3.12.10 and ReportLab 4.4.10. The build reads
only the accepted business and primary-inference JSON files. It writes the
canonical PDF under `reports/` and an identical copy at the repository root.
Passing `--output` writes a single PDF to the specified path. Validate byte
equality, the one-page US Letter layout, and selectable numbers with the PDF
test, then render a PNG with `pypdfium2` for a visual pass:

```powershell
$env:HILLSTROM_BRIEF_QA = $out
@'
import os
from pathlib import Path

import pypdfium2 as pdf

out = Path(os.environ["HILLSTROM_BRIEF_QA"])
with pdf.PdfDocument(out / "brief.pdf") as document:
    assert len(document) == 1
    document[0].render(scale=2).to_pil().save(out / "brief.png")
'@ | & $python -
```

See the [development setup](DEVELOPMENT.md) for environment commands.
CI runs Ruff and pytest on Ubuntu with Python 3.12 and both requirement
files. The tests use synthetic fixtures and committed aggregates, including
the five-file business regression, README headline check, and PDF build.
Raw-data inference and the full simulation belong to the local run above.
