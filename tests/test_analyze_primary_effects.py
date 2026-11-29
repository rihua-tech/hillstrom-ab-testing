import csv
import json
import math
from dataclasses import replace

import pytest

from src import analyze_primary_effects as primary
from src.analyze_primary_effects import (
    ARM_LABELS,
    ArmSummary,
    PrimaryInputError,
    analyze_primary_summaries,
    confirmatory_decision,
    descriptive_relative_lift,
    load_primary_summaries,
    reconcile_primary_summaries_sqlite,
    render_markdown,
    results_document,
    run_primary_analysis,
)
from src.statistical_inference import HolmResult, Interval
from src.statistical_inference import TestResult as ScoreTestResult


def _write_primary_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.writer(target)
        writer.writerow(["visit", "conversion", "segment", "spend"])
        for segment, conversion in rows:
            writer.writerow(["OPAQUE_VISIT", conversion, segment, "OPAQUE_SPEND"])


def _summaries(control=(100, 10), mens=(100, 14), womens=(100, 8)):
    values = {"Control": control, "M": mens, "W": womens}
    return tuple(
        ArmSummary(
            arm=arm,
            assignment=ARM_LABELS[arm],
            randomized=values[arm][0],
            conversions=values[arm][1],
            non_conversions=values[arm][0] - values[arm][1],
            conversion_rate=values[arm][1] / values[arm][0],
        )
        for arm in ARM_LABELS
    )


def test_assignment_mapping_itt_denominators_and_shared_control(tmp_path):
    path = tmp_path / "synthetic.csv"
    rows = (
        [("No E-Mail", "1")] * 2
        + [("No E-Mail", "0")] * 3
        + [("Mens E-Mail", "1")] * 3
        + [("Mens E-Mail", "0")] * 3
        + [("Womens E-Mail", "1")]
        + [("Womens E-Mail", "0")] * 6
    )
    _write_primary_csv(path, rows)

    analysis = run_primary_analysis(
        path,
        expected_total=18,
        expected_arm_sizes={"Control": 5, "M": 6, "W": 7},
    )

    assert [arm.arm for arm in analysis.arms] == ["Control", "M", "W"]
    assert [arm.randomized for arm in analysis.arms] == [5, 6, 7]
    assert [arm.conversions for arm in analysis.arms] == [2, 3, 1]
    assert [item.control_n for item in analysis.contrasts] == [5, 5]
    assert analysis.total_randomized == 18
    assert analysis.reconciliation_exact


def test_risk_difference_sign_percentage_points_and_relative_lift():
    results = analyze_primary_summaries(_summaries())

    assert results[0].risk_difference == pytest.approx(0.04)
    assert results[0].risk_difference_percentage_points == pytest.approx(4.0)
    assert results[0].descriptive_relative_lift == pytest.approx(0.4)
    assert results[1].risk_difference == pytest.approx(-0.02)
    assert results[1].risk_difference_percentage_points == pytest.approx(-2.0)
    assert results[1].descriptive_relative_lift == pytest.approx(-0.2)


def test_relative_lift_is_undefined_for_zero_control_rate():
    assert descriptive_relative_lift(0.02, 0.0) is None


def test_exactly_two_raw_p_values_form_the_holm_family(monkeypatch):
    seen = []

    def fake_holm(values, *, alpha):
        seen.extend(values)
        assert alpha == 0.05
        return HolmResult(reject=(True, False), adjusted_p_values=(0.02, 0.2))

    monkeypatch.setattr(primary, "holm_adjust", fake_holm)
    results = analyze_primary_summaries(_summaries())

    assert len(seen) == 2
    assert [item.hypothesis for item in results] == ["H1", "H2"]
    assert [item.holm_adjusted_p_value for item in results] == [0.02, 0.2]


@pytest.mark.parametrize(
    ("effect", "adjusted_p", "expected"),
    [
        (0.01, 0.049, "statistically_supported_positive_effect"),
        (-0.01, 0.049, "statistically_supported_negative_effect"),
        (0.01, 0.5, "insufficient_evidence"),
        (-0.01, 0.5, "insufficient_evidence"),
    ],
)
def test_confirmatory_decisions(effect, adjusted_p, expected):
    assert confirmatory_decision(effect, adjusted_p) == expected


def test_alpha_boundary_is_strict():
    assert confirmatory_decision(0.01, math.nextafter(0.05, 0)) == (
        "statistically_supported_positive_effect"
    )
    assert confirmatory_decision(0.01, 0.05) == "insufficient_evidence"
    assert confirmatory_decision(0.01, math.nextafter(0.05, 1)) == (
        "insufficient_evidence"
    )


@pytest.mark.parametrize(
    ("segment", "conversion", "message"),
    [
        ("", "0", "Missing assignment"),
        ("PRIVATE_ARM", "0", "Invalid assignment"),
        ("No E-Mail", "", "Missing primary outcome"),
        ("No E-Mail", "2", "Invalid primary outcome"),
    ],
)
def test_invalid_or_missing_primary_fields_stop_without_echoing_values(
    tmp_path, segment, conversion, message
):
    path = tmp_path / "invalid.csv"
    _write_primary_csv(path, [(segment, conversion)])

    with pytest.raises(PrimaryInputError, match=message) as error:
        load_primary_summaries(path, expected_total=1, expected_arm_sizes=None)

    assert "PRIVATE_ARM" not in str(error.value)


def test_missing_required_column_is_rejected(tmp_path):
    path = tmp_path / "missing.csv"
    path.write_text("segment\nNo E-Mail\n", encoding="utf-8")

    with pytest.raises(PrimaryInputError, match="conversion"):
        load_primary_summaries(path, expected_total=1, expected_arm_sizes=None)


def test_undefined_score_test_stops_analysis(monkeypatch):
    def undefined(*args, **kwargs):
        raise ArithmeticError("score test returned a non-finite result")

    monkeypatch.setattr(primary, "score_test_risk_difference", undefined)

    with pytest.raises(ArithmeticError, match="non-finite"):
        analyze_primary_summaries(_summaries())


def test_denominator_reconciliation_detects_total_and_arm_mismatch(tmp_path):
    path = tmp_path / "counts.csv"
    _write_primary_csv(
        path,
        [("No E-Mail", "0"), ("Mens E-Mail", "0"), ("Womens E-Mail", "0")],
    )

    with pytest.raises(PrimaryInputError, match="expected 4"):
        load_primary_summaries(path, expected_total=4, expected_arm_sizes=None)
    with pytest.raises(PrimaryInputError, match="M denominator"):
        load_primary_summaries(
            path,
            expected_total=3,
            expected_arm_sizes={"Control": 1, "M": 2, "W": 0},
        )


def test_sqlite_reconciliation_is_a_second_matching_aggregation(tmp_path):
    path = tmp_path / "reconcile.csv"
    rows = [
        ("No E-Mail", "1"),
        ("No E-Mail", "0"),
        ("Mens E-Mail", "1"),
        ("Womens E-Mail", "0"),
    ]
    _write_primary_csv(path, rows)

    csv_result = load_primary_summaries(
        path, expected_total=4, expected_arm_sizes=None
    )
    sql_result = reconcile_primary_summaries_sqlite(
        path, expected_total=4, expected_arm_sizes=None
    )

    assert sql_result == csv_result


def test_dynamic_report_and_json_share_calculations(monkeypatch):
    raw_p_values = iter((0.01, 0.4))
    statistics = iter((2.5, -0.8))
    intervals = iter((Interval(0.01, 0.07), Interval(-0.05, 0.01)))

    monkeypatch.setattr(
        primary,
        "score_test_risk_difference",
        lambda *args, **kwargs: ScoreTestResult(
            next(statistics), next(raw_p_values)
        ),
    )
    monkeypatch.setattr(
        primary,
        "newcombe_risk_difference_interval",
        lambda *args, **kwargs: next(intervals),
    )
    monkeypatch.setattr(
        primary,
        "holm_adjust",
        lambda values, *, alpha: HolmResult(
            reject=(True, False), adjusted_p_values=(0.02, 0.4)
        ),
    )
    arms = _summaries()
    analysis = primary.PrimaryAnalysis(
        arms=arms,
        contrasts=analyze_primary_summaries(arms),
        alpha=0.05,
        total_randomized=300,
        reconciliation_method="synthetic SQLite check",
        reconciliation_exact=True,
    )
    document = results_document(
        analysis, analysis_date="2026-11-29", dataset_sha256="synthetic"
    )
    report = render_markdown(document)
    serialized = json.loads(json.dumps(document))

    assert serialized["contrasts"][0]["risk_difference"] == pytest.approx(0.04)
    assert "+4.0000" in report
    assert "Statistically supported positive effect" in report
    assert "Insufficient evidence" in report
    assert "Stage B requires separate approval and was not performed" in report
    assert "Mens versus Womens superiority" in report


def test_reconciliation_mismatch_stops_before_analysis(tmp_path, monkeypatch):
    path = tmp_path / "mismatch.csv"
    rows = [
        ("No E-Mail", "1"),
        ("Mens E-Mail", "0"),
        ("Womens E-Mail", "0"),
    ]
    _write_primary_csv(path, rows)
    original = load_primary_summaries(
        path, expected_total=3, expected_arm_sizes=None
    )
    changed = (replace(original[0], conversions=0, conversion_rate=0), *original[1:])
    monkeypatch.setattr(
        primary, "reconcile_primary_summaries_sqlite", lambda *a, **k: changed
    )

    with pytest.raises(ArithmeticError, match="do not reconcile"):
        run_primary_analysis(path, expected_total=3, expected_arm_sizes=None)
