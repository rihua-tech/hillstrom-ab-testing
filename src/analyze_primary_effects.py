"""Issue #4 Stage A primary conversion inference.

The historical-data path projects only assignment and the binary primary
outcome. Stage B outcomes and analyses are intentionally absent.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sqlite3
from dataclasses import asdict, dataclass, replace
from datetime import date
from pathlib import Path
from typing import Any

from src.statistical_inference import (
    ALPHA,
    absolute_risk_difference,
    holm_adjust,
    newcombe_risk_difference_interval,
    score_test_risk_difference,
)

EXPECTED_SHA256 = "0e5893329d8b93cefecc571777672028290ab69865718020c78c7284f291aece"
EXPECTED_TOTAL = 64_000
ARM_LABELS = {
    "Control": "No E-Mail",
    "M": "Mens E-Mail",
    "W": "Womens E-Mail",
}
PHASE1_ARM_SIZES = {"Control": 21_306, "M": 21_307, "W": 21_387}
CONTRASTS = (("H1", "M"), ("H2", "W"))


class PrimaryInputError(ValueError):
    """Raised when Stage A input violates the frozen data contract."""


@dataclass(frozen=True)
class ArmSummary:
    arm: str
    assignment: str
    randomized: int
    conversions: int
    non_conversions: int
    conversion_rate: float


@dataclass(frozen=True)
class ContrastResult:
    hypothesis: str
    treatment_arm: str
    treatment_assignment: str
    control_arm: str
    control_assignment: str
    treatment_n: int
    control_n: int
    risk_difference: float
    risk_difference_percentage_points: float
    ci_95_individual_low: float
    ci_95_individual_high: float
    descriptive_relative_lift: float | None
    score_statistic: float
    raw_p_value: float
    holm_adjusted_p_value: float
    confirmatory_reject: bool
    decision: str


@dataclass(frozen=True)
class PrimaryAnalysis:
    arms: tuple[ArmSummary, ...]
    contrasts: tuple[ContrastResult, ...]
    alpha: float
    total_randomized: int
    reconciliation_method: str
    reconciliation_exact: bool


def verify_sha256(path: Path, expected: str = EXPECTED_SHA256) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    actual = digest.hexdigest()
    if actual != expected:
        raise PrimaryInputError(
            f"Dataset checksum mismatch: expected {expected}, got {actual}."
        )
    return actual


def _validate_header(fieldnames: list[str] | None) -> None:
    if fieldnames is None:
        raise PrimaryInputError("CSV header is missing.")
    missing = {"segment", "conversion"} - set(fieldnames)
    if missing:
        raise PrimaryInputError(
            "CSV is missing required Stage A column(s): " + ", ".join(sorted(missing))
        )


def _validate_primary_cell(
    segment: str | None, conversion: str | None, record_number: int
) -> tuple[str, int]:
    if segment is None or not segment.strip():
        raise PrimaryInputError(f"Missing assignment at data record {record_number}.")
    label_to_arm = {label: arm for arm, label in ARM_LABELS.items()}
    if segment not in label_to_arm:
        raise PrimaryInputError(f"Invalid assignment at data record {record_number}.")
    if conversion is None or not conversion.strip():
        raise PrimaryInputError(
            f"Missing primary outcome at data record {record_number}."
        )
    if conversion not in {"0", "1"}:
        raise PrimaryInputError(
            f"Invalid primary outcome at data record {record_number}."
        )
    return label_to_arm[segment], int(conversion)


def _summaries_from_counts(
    counts: dict[str, list[int]],
    *,
    expected_total: int,
    expected_arm_sizes: dict[str, int] | None,
) -> tuple[ArmSummary, ...]:
    summaries = []
    for arm, assignment in ARM_LABELS.items():
        randomized, conversions = counts[arm]
        if expected_arm_sizes is not None and randomized != expected_arm_sizes[arm]:
            raise PrimaryInputError(
                f"{arm} denominator differs from the accepted Phase 1 count."
            )
        summaries.append(
            ArmSummary(
                arm=arm,
                assignment=assignment,
                randomized=randomized,
                conversions=conversions,
                non_conversions=randomized - conversions,
                conversion_rate=conversions / randomized if randomized else math.nan,
            )
        )
    if sum(item.randomized for item in summaries) != expected_total:
        raise PrimaryInputError(
            "Primary denominator reconciliation failed; "
            f"expected {expected_total} records."
        )
    if any(item.randomized <= 0 for item in summaries):
        raise PrimaryInputError(
            "Every randomized arm must contain at least one record."
        )
    return tuple(summaries)


def load_primary_summaries(
    path: Path,
    *,
    expected_total: int = EXPECTED_TOTAL,
    expected_arm_sizes: dict[str, int] | None = PHASE1_ARM_SIZES,
) -> tuple[ArmSummary, ...]:
    """Aggregate only ``segment`` and ``conversion`` with the CSV parser."""
    counts = {arm: [0, 0] for arm in ARM_LABELS}
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        _validate_header(reader.fieldnames)
        for record_number, row in enumerate(reader, start=1):
            arm, conversion = _validate_primary_cell(
                row["segment"], row["conversion"], record_number
            )
            counts[arm][0] += 1
            counts[arm][1] += conversion
    return _summaries_from_counts(
        counts,
        expected_total=expected_total,
        expected_arm_sizes=expected_arm_sizes,
    )


def reconcile_primary_summaries_sqlite(
    path: Path,
    *,
    expected_total: int = EXPECTED_TOTAL,
    expected_arm_sizes: dict[str, int] | None = PHASE1_ARM_SIZES,
) -> tuple[ArmSummary, ...]:
    """Re-aggregate the projected fields in SQLite using shared CSV validation."""
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(
            "CREATE TABLE primary_outcomes "
            "(segment TEXT NOT NULL, conversion INTEGER NOT NULL)"
        )
        with path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            _validate_header(reader.fieldnames)
            projected = []
            for record_number, row in enumerate(reader, start=1):
                arm, conversion = _validate_primary_cell(
                    row["segment"], row["conversion"], record_number
                )
                projected.append((ARM_LABELS[arm], conversion))
        connection.executemany(
            "INSERT INTO primary_outcomes (segment, conversion) VALUES (?, ?)",
            projected,
        )
        rows = connection.execute(
            "SELECT segment, COUNT(*), SUM(conversion) "
            "FROM primary_outcomes GROUP BY segment"
        ).fetchall()
    finally:
        connection.close()

    label_to_arm = {label: arm for arm, label in ARM_LABELS.items()}
    counts = {arm: [0, 0] for arm in ARM_LABELS}
    for label, randomized, conversions in rows:
        counts[label_to_arm[label]] = [int(randomized), int(conversions)]
    return _summaries_from_counts(
        counts,
        expected_total=expected_total,
        expected_arm_sizes=expected_arm_sizes,
    )


def descriptive_relative_lift(
    treatment_rate: float, control_rate: float
) -> float | None:
    if not math.isfinite(treatment_rate) or not math.isfinite(control_rate):
        raise ValueError("conversion rates must be finite")
    if control_rate == 0:
        return None
    return (treatment_rate - control_rate) / control_rate


def confirmatory_decision(
    risk_difference: float, adjusted_p_value: float, *, alpha: float = ALPHA
) -> str:
    if not math.isfinite(risk_difference) or not math.isfinite(adjusted_p_value):
        raise ValueError("effect and adjusted p-value must be finite")
    if not 0 <= adjusted_p_value <= 1 or not 0 < alpha < 1:
        raise ValueError("p-value and alpha are outside their legal ranges")
    if adjusted_p_value >= alpha:
        return "insufficient_evidence"
    if risk_difference > 0:
        return "statistically_supported_positive_effect"
    if risk_difference < 0:
        return "statistically_supported_negative_effect"
    raise ArithmeticError("A significant test cannot have an exactly zero effect.")


def analyze_primary_summaries(
    arms: tuple[ArmSummary, ...], *, alpha: float = ALPHA
) -> tuple[ContrastResult, ...]:
    by_arm = {item.arm: item for item in arms}
    if set(by_arm) != set(ARM_LABELS) or len(arms) != len(ARM_LABELS):
        raise PrimaryInputError("Exactly one summary for each frozen arm is required.")
    control = by_arm["Control"]
    preliminary = []
    for hypothesis, treatment_arm in CONTRASTS:
        treatment = by_arm[treatment_arm]
        risk_difference = absolute_risk_difference(
            treatment.conversions,
            treatment.randomized,
            control.conversions,
            control.randomized,
        )
        test = score_test_risk_difference(
            treatment.conversions,
            treatment.randomized,
            control.conversions,
            control.randomized,
        )
        interval = newcombe_risk_difference_interval(
            treatment.conversions,
            treatment.randomized,
            control.conversions,
            control.randomized,
            alpha=alpha,
        )
        preliminary.append(
            ContrastResult(
                hypothesis=hypothesis,
                treatment_arm=treatment_arm,
                treatment_assignment=treatment.assignment,
                control_arm=control.arm,
                control_assignment=control.assignment,
                treatment_n=treatment.randomized,
                control_n=control.randomized,
                risk_difference=risk_difference,
                risk_difference_percentage_points=100 * risk_difference,
                ci_95_individual_low=interval.low,
                ci_95_individual_high=interval.high,
                descriptive_relative_lift=descriptive_relative_lift(
                    treatment.conversion_rate, control.conversion_rate
                ),
                score_statistic=test.statistic,
                raw_p_value=test.p_value,
                holm_adjusted_p_value=math.nan,
                confirmatory_reject=False,
                decision="pending_holm_adjustment",
            )
        )

    holm = holm_adjust([item.raw_p_value for item in preliminary], alpha=alpha)
    if len(holm.adjusted_p_values) != 2:
        raise AssertionError("The primary Holm family must contain exactly two tests.")
    return tuple(
        replace(
            item,
            holm_adjusted_p_value=adjusted,
            confirmatory_reject=reject,
            decision=confirmatory_decision(
                item.risk_difference, adjusted, alpha=alpha
            ),
        )
        for item, adjusted, reject in zip(
            preliminary,
            holm.adjusted_p_values,
            holm.reject,
            strict=True,
        )
    )


def run_primary_analysis(
    path: Path,
    *,
    expected_total: int = EXPECTED_TOTAL,
    expected_arm_sizes: dict[str, int] | None = PHASE1_ARM_SIZES,
    alpha: float = ALPHA,
) -> PrimaryAnalysis:
    primary = load_primary_summaries(
        path,
        expected_total=expected_total,
        expected_arm_sizes=expected_arm_sizes,
    )
    reconciliation = reconcile_primary_summaries_sqlite(
        path,
        expected_total=expected_total,
        expected_arm_sizes=expected_arm_sizes,
    )
    if primary != reconciliation:
        raise ArithmeticError("Primary and SQLite conversion counts do not reconcile.")
    contrasts = analyze_primary_summaries(primary, alpha=alpha)
    return PrimaryAnalysis(
        arms=primary,
        contrasts=contrasts,
        alpha=alpha,
        total_randomized=sum(item.randomized for item in primary),
        reconciliation_method=(
            "SQLite GROUP BY over projected segment and conversion"
        ),
        reconciliation_exact=True,
    )


def results_document(
    analysis: PrimaryAnalysis, *, analysis_date: str, dataset_sha256: str
) -> dict[str, Any]:
    return {
        "analysis": {
            "stage": "Issue #4 Stage A primary conversion inference",
            "analysis_date": analysis_date,
            "frozen_plan_tag": "plan-v1.1",
            "frozen_plan_commit": (
                "258866fd23f3b82c07827f55bd0f37467d941295"
            ),
            "dataset_sha256": dataset_sha256,
            "estimand": "intention-to-treat absolute conversion risk difference",
            "outcome_window": "two weeks",
            "alpha": analysis.alpha,
            "multiplicity": "Holm across exactly H1 and H2",
            "confidence_intervals": (
                "individual 95% Newcombe/Wilson-score intervals"
            ),
        },
        "arms": [asdict(item) for item in analysis.arms],
        "contrasts": [asdict(item) for item in analysis.contrasts],
        "reconciliation": {
            "total_randomized": analysis.total_randomized,
            "method": analysis.reconciliation_method,
            "exact_match": analysis.reconciliation_exact,
        },
        "scope": {
            "stage_b_performed": False,
            "secondary_outcomes_accessed": False,
            "subgroup_or_adjusted_analysis_performed": False,
        },
    }


def _format_probability(value: float) -> str:
    return f"{value:.8f}"


def _format_p_value(value: float) -> str:
    return f"{value:.8g}"


def _decision_text(decision: str) -> str:
    return {
        "statistically_supported_positive_effect": (
            "Statistically supported positive effect"
        ),
        "statistically_supported_negative_effect": (
            "Statistically supported negative effect / evidence of harm"
        ),
        "insufficient_evidence": "Insufficient evidence",
    }[decision]


def render_markdown(document: dict[str, Any]) -> str:
    arms = document["arms"]
    contrasts = document["contrasts"]
    arm_rows = []
    for arm in arms:
        arm_rows.append(
            f"| {arm['arm']} | `{arm['assignment']}` | "
            f"{arm['randomized']:,} | {arm['conversions']:,} | "
            f"{arm['non_conversions']:,} | {100 * arm['conversion_rate']:.4f}% |"
        )

    contrast_rows = []
    interpretations = []
    for item in contrasts:
        relative = item["descriptive_relative_lift"]
        relative_text = "Undefined" if relative is None else f"{100 * relative:+.2f}%"
        low_pp = 100 * item["ci_95_individual_low"]
        high_pp = 100 * item["ci_95_individual_high"]
        decision_text = _decision_text(item["decision"])
        contrast_rows.append(
            f"| {item['treatment_arm']} − Control | "
            f"{_format_probability(item['risk_difference'])} | "
            f"{item['risk_difference_percentage_points']:+.4f} | "
            f"[{low_pp:+.4f}, {high_pp:+.4f}] | {relative_text} | "
            f"{item['score_statistic']:+.6f} | "
            f"{_format_p_value(item['raw_p_value'])} | "
            f"{_format_p_value(item['holm_adjusted_p_value'])} | "
            f"{decision_text} |"
        )
        if item["decision"] == "statistically_supported_positive_effect":
            evidence = "The frozen Holm rule supports a positive assignment effect."
        elif item["decision"] == "statistically_supported_negative_effect":
            evidence = (
                "The frozen Holm rule supports a negative assignment effect, "
                "which is evidence of harm."
            )
        else:
            evidence = (
                "The frozen Holm rule finds insufficient evidence of an effect; "
                "this is not proof that the effect is zero."
            )
        interpretations.append(
            f"- **{item['treatment_arm']} versus Control:** Assignment changed the "
            f"estimated two-week conversion rate by "
            f"{item['risk_difference_percentage_points']:+.4f} percentage points "
            f"(individual 95% interval {low_pp:+.4f} to {high_pp:+.4f}). "
            f"{evidence}"
        )

    metadata = document["analysis"]
    reconciliation = document["reconciliation"]
    return "\n".join(
        [
            "# Stage A primary conversion inference",
            "",
            "## Analysis context",
            "",
            "This analysis estimates the two pre-specified intention-to-treat "
            "effects of assignment in the historical Hillstrom randomized "
            "experiment on purchase conversion during the two-week outcome "
            "window. Control is `No E-Mail`, M is `Mens E-Mail`, and W is "
            "`Womens E-Mail`. All randomized customers are analyzed in their "
            "assigned arms.",
            "",
            f"The statistical authority is `{metadata['frozen_plan_tag']}` at "
            f"`{metadata['frozen_plan_commit']}`. The dataset SHA-256 is "
            f"`{metadata['dataset_sha256']}`. The primary CLI checks that checksum, "
            "validates assignment and conversion, and reconciles denominators and "
            "purchase counts. The [dated analysis log](analysis-log.md) records "
            "Issues #2 and #3 acceptance, the separate Phase 1.7 rerun, and its "
            "accepted duplicate-profile REVIEW.",
            "",
            "## Arm-level conversion summary",
            "",
            "| Arm | Assignment | Randomized | Purchases | Non-purchases | "
            "Conversion rate |",
            "| --- | --- | ---: | ---: | ---: | ---: |",
            *arm_rows,
            "",
            "The three denominators sum to 64,000. Purchase and non-purchase "
            "counts reconcile to each arm denominator.",
            "",
            "## Confirmatory results",
            "",
            "| Contrast | RD (probability) | RD (pp) | Individual 95% "
            "Newcombe CI (pp) | Descriptive relative lift | Score statistic | "
            "Raw p | Holm-adjusted p | Confirmatory decision |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
            *contrast_rows,
            "",
            "Decisions use unrounded Holm-adjusted p-values with the strict rule "
            "`adjusted p < 0.05`. The Newcombe intervals are individual 95% "
            "intervals, not simultaneous or Holm-adjusted intervals. Relative "
            "lift is descriptive and is not the primary effect measure.",
            "",
            "## Interpretation",
            "",
            *interpretations,
            "",
            "Statistical support does not by itself establish practical importance "
            "or profitability. These are effects of email **assignment**, not of "
            "opening or reading an email. The two treatment estimates do not test "
            "Mens versus Womens superiority. Results from this historical "
            "population do not guarantee performance in a current campaign.",
            "",
            "## Numerical reconciliation",
            "",
            f"The primary Python aggregation and {reconciliation['method']} "
            "agreed exactly on all arm denominators and purchase counts. The "
            f"reconciled total was {reconciliation['total_randomized']:,}. "
            "Both paths share the standard-library CSV parser and input validation. "
            "The [dated analysis log](analysis-log.md) records the separate "
            "pre-publication calculation checks and the independent Stage A review "
            "using pandas' C parser and separate mathematical calculations.",
            "",
            "## Limitations",
            "",
            "The source lacks a customer identifier, so customer uniqueness cannot "
            "be independently verified; duplicate-looking pre-treatment profiles "
            "were retained. Causal interpretation also assumes the documented "
            "random assignment, no material cross-customer interference, reliable "
            "measurement, and consistent treatment definitions. The historical "
            "population and campaign context may not transport to current customers.",
            "",
            "## Deviations from pre-specified plan",
            "",
            "No methodological deviations occurred in Stage A. The previously "
            "disclosed approximate pooled-rate exposure remains distinct from "
            "arm-level outcome exposure and did not alter the frozen methods.",
            "",
            "## Reproduction",
            "",
            "Use the Phase 1.7 recipe separately before inference. For a verification "
            "run, write both outputs to a fresh temporary directory.",
            "",
            "```powershell",
            "$stageA = Join-Path ([IO.Path]::GetTempPath()) "
            "('hillstrom-' + [guid]::NewGuid())",
            "$json = Join-Path $stageA 'primary-inference-results.json'",
            "$report = Join-Path $stageA 'primary-inference.md'",
            ".\\.venv\\Scripts\\python.exe -m src.analyze_primary_effects `",
            "    --analysis-date 2026-11-29 --json-path $json --report-path $report",
            "```",
            "",
            "Stage A is complete. Stage B requires separate approval and was not "
            "performed in the Stage A workflow. The later approval and supporting "
            "analyses are documented in the [Stage B report](supporting-inference.md).",
            "",
        ]
    )


def write_outputs(
    document: dict[str, Any], *, json_path: Path, report_path: Path
) -> None:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    report_path.write_text(render_markdown(document), encoding="utf-8")


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "csv_path",
        nargs="?",
        type=Path,
        default=Path(
            "data/raw/"
            "Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_"
            "2008.03.20.csv"
        ),
    )
    parser.add_argument(
        "--json-path",
        type=Path,
        default=Path("reports/primary-inference-results.json"),
    )
    parser.add_argument(
        "--report-path",
        type=Path,
        default=Path("reports/primary-inference.md"),
    )
    parser.add_argument("--analysis-date", default=date.today().isoformat())
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    checksum = verify_sha256(args.csv_path)
    analysis = run_primary_analysis(args.csv_path)
    document = results_document(
        analysis,
        analysis_date=args.analysis_date,
        dataset_sha256=checksum,
    )
    write_outputs(document, json_path=args.json_path, report_path=args.report_path)
    print(f"Primary results JSON: {args.json_path}")
    print(f"Primary report: {args.report_path}")
    print("Stage A status: COMPLETE; Stage B not performed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
