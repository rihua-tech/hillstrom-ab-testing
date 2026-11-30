import copy
import hashlib
import json
from xml.etree import ElementTree

import pytest

from src import analyze_business_impact as business
from src.analyze_business_impact import (
    ASSIGNMENTS,
    COSTS,
    DATASET,
    MARGINS,
    MERGE,
    NEGATIVE,
    PLAN,
    POSITIVE,
    STAGE_A,
    STAGE_B,
    UNCERTAIN,
    accepted_estimates,
    analyze,
    break_even,
    contribution,
)
from src.business_impact_report import render_memo, render_report, usd, usd_range
from src.generate_business_figures import render_break_even, render_sensitivity


@pytest.fixture
def sources():
    meta = {
        "frozen_plan_tag": PLAN["tag"],
        "frozen_plan_commit": PLAN["commit"],
        "dataset_sha256": DATASET,
        "alpha": 0.05,
    }
    counts = {"Control": 100, "M": 120, "W": 101}
    arms = [
        {
            "arm": arm,
            "assignment": label,
            "randomized": 1000,
            "conversions": count,
            "non_conversions": 1000 - count,
            "conversion_rate": count / 1000,
        }
        for (arm, label), count in zip(
            ASSIGNMENTS.items(), counts.values(), strict=True
        )
    ]
    contrasts = []
    for arm, label in zip(("M", "W"), ("H1", "H2"), strict=True):
        rd = counts[arm] / 1000 - counts["Control"] / 1000
        contrasts.append(
            {
                "treatment_arm": arm,
                "treatment_assignment": ASSIGNMENTS[arm],
                "control_arm": "Control",
                "control_assignment": ASSIGNMENTS["Control"],
                "hypothesis": label,
                "treatment_n": 1000,
                "control_n": 1000,
                "risk_difference": rd,
                "risk_difference_percentage_points": 100 * rd,
                "ci_95_individual_low": -0.01234,
                "ci_95_individual_high": 0.037891,
                "raw_p_value": 0.01,
                "holm_adjusted_p_value": 0.02,
                "confirmatory_reject": True,
                "decision": "statistically_supported_positive_effect",
            }
        )
    primary = {
        "analysis": {
            **meta,
            "estimand": "intention-to-treat absolute conversion risk difference",
            "confidence_intervals": "individual 95% Newcombe/Wilson-score intervals",
            "outcome_window": "two weeks",
            "multiplicity": "Holm across exactly H1 and H2",
        },
        "reconciliation": {"total_randomized": 3000},
        "arms": arms,
        "contrasts": contrasts,
    }
    means = {"Control": 1.0, "M": 3.123456789123, "W": 1.1}
    secondary = {
        "arms": {
            arm: {"spend": {"n": 1000, "mean": v, "total": 1000 * v, "zeros": 400}}
            for arm, v in means.items()
        },
        "spend": [
            {
                "arm": arm,
                "estimate": means[arm] - means["Control"],
                "ci": {"low": lo, "high": hi},
                "bootstrap_ci": {"low": lo, "high": hi + 0.1},
                "p_value": 0.003,
                "holm_p": 0.012,
                "reject": True,
            }
            for arm, lo, hi in (("M", 1.0, 3.0), ("W", -0.03, 0.3))
        ],
        "bootstrap": {"replications": 2000, "seed": 20261113},
    }
    supporting = {
        "analysis": {
            **meta,
            "accepted_primary_commit": STAGE_A,
            "holm_families": {
                "secondary": ["M visit", "W visit", "M spend", "W spend"]
            },
        },
        "primary": copy.deepcopy({"arms": arms, "contrasts": contrasts}),
        "total_randomized": 3000,
        "secondary": secondary,
    }
    return primary, supporting


def test_exact_input_values_and_scaled_effects(sources):
    primary, supporting = sources
    result = analyze(*sources)
    assert result["accepted"]["historical_arms"]["Control"]["zero_spenders"] == 400
    assert (
        result["accepted"]["revenue"][0]["incremental_usd_per_customer"]
        == (supporting["secondary"]["spend"][0]["estimate"])
    )
    assert (
        result["accepted"]["conversion"][0]["risk_difference"]
        == (primary["contrasts"][0]["risk_difference"])
    )
    assert result["conversion_impact"][0]["incremental_per_1000"] == pytest.approx(20)
    assert result["conversion_impact"][0]["newcombe_95_ci_per_1000"] == [-12.34, 37.891]
    assert result["revenue_impact"][0]["incremental_usd"] == pytest.approx(
        21234.56789123
    )
    assert result["revenue_impact"][0]["welch_95_ci_usd"] == [10_000, 30_000]
    assert result["revenue_impact"][0]["bootstrap_95_ci_usd"] == [10_000, 31_000]


def test_source_digest_accepts_checkout_line_endings_and_rejects_edits(
    sources, tmp_path, monkeypatch
):
    expected = {}
    for name, source in zip(("primary.json", "supporting.json"), sources, strict=True):
        raw = (json.dumps(source, indent=2) + "\n").encode()
        (tmp_path / name).write_bytes(raw.replace(b"\n", b"\r\n"))
        expected[name] = hashlib.sha256(raw).hexdigest()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(business, "SOURCES", expected)

    documents, provenance = business.load_locked_sources()
    assert tuple(documents) == sources
    assert [row["sha256_lf"] for row in provenance["source_artifacts"]] == list(
        expected.values()
    )
    (tmp_path / "supporting.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="differs from the accepted"):
        business.load_locked_sources()


def test_validation_preserves_negative_revenue_and_allows_asymmetric_intervals(sources):
    _, supporting = sources
    supporting["secondary"]["arms"]["M"]["spend"].update(mean=0.5, total=500)
    supporting["secondary"]["spend"][0].update(
        estimate=-0.5, ci={"low": -0.7, "high": -0.1}
    )
    row = accepted_estimates(*sources)["revenue"][0]
    assert row["decision"] == "negative"
    assert row["welch_95_ci"] == [-0.7, -0.1]


@pytest.mark.parametrize(
    ("field", "value", "error"),
    [
        ("estimate", float("nan"), "Invalid numeric"),
        ("p_value", float("inf"), "Invalid numeric"),
        ("holm_p", 2, "Invalid numeric"),
        ("reject", "true", "Holm decision"),
        ("ci", {"low": 3, "high": 2}, "Reversed Welch"),
        ("ci", {"low": 2}, "Missing or malformed"),
        ("ci", [], "Missing or malformed"),
        ("arm", "Control", "Invalid or duplicate"),
        ("arm", "W", "Invalid or duplicate"),
        ("estimate", -2.1, "minus Control"),
    ],
)
def test_bad_secondary_fields_rejected(sources, field, value, error):
    sources[1]["secondary"]["spend"][0][field] = value
    with pytest.raises(ValueError, match=error):
        accepted_estimates(*sources)


def test_bad_primary_metadata_and_cross_artifact_mismatch(sources):
    primary, supporting = sources
    supporting["primary"]["contrasts"][0]["raw_p_value"] = 0.015
    with pytest.raises(ValueError, match="Embedded primary"):
        accepted_estimates(*sources)
    supporting["primary"]["contrasts"][0]["raw_p_value"] = 0.01
    primary["analysis"]["frozen_plan_tag"] = "other"
    with pytest.raises(ValueError, match="plan"):
        accepted_estimates(*sources)


@pytest.mark.parametrize(
    ("field", "value", "error"),
    [
        ("control_assignment", "Mens E-Mail", "Control reference"),
        ("treatment_arm", "W", "Invalid or duplicate"),
        ("treatment_assignment", "Womens E-Mail", "Control reference"),
        ("ci_95_individual_low", 0.1, "Reversed Newcombe"),
        ("risk_difference_percentage_points", "2.0", "Invalid numeric"),
    ],
)
def test_bad_primary_fields_rejected_even_if_both_files_agree(
    sources, field, value, error
):
    primary, supporting = sources
    primary["contrasts"][0][field] = supporting["primary"]["contrasts"][0][field] = (
        value
    )
    with pytest.raises(ValueError, match=error):
        accepted_estimates(*sources)


def test_hand_calculated_contribution():
    result = contribution(2, [1, 3], 1000, 0.4, 0.1)
    assert result["incremental_revenue_usd"] == 2000
    assert result["before_email_cost_usd"] == 800
    assert result["email_cost_usd"] == 100
    assert result["net_contribution_usd"] == 700
    assert result["contribution_per_customer_usd"] == 0.7
    assert result["welch_bound_scenarios_usd"] == [300, 1100]
    assert result["category"] == POSITIVE
    assert result["point_sign"] == "positive"


@pytest.mark.parametrize(
    ("delta", "limits", "cost", "point", "category"),
    [
        (1, [0.5, 1.5], 0.20, "positive", UNCERTAIN),
        (0.5, [0.1, 0.5], 0.20, "zero", UNCERTAIN),
        (0.3, [0.1, 0.5], 0.20, "negative", UNCERTAIN),
        (0.3, [0.1, 0.49], 0.20, "negative", NEGATIVE),
        (1, [0.50000000001, 1.5], 0.20, "positive", POSITIVE),
        (0.75, [0.7, 0.8], 0.30, "zero", UNCERTAIN),
    ],
)
def test_zero_endpoint_and_point_signs(delta, limits, cost, point, category):
    result = contribution(delta, limits, 10_000, 0.40, cost)
    assert result["category"] == category
    assert result["point_sign"] == point


def test_locked_grid_and_thresholds(sources):
    result = analyze(*sources)
    grid = result["contribution_scenarios"]
    thresholds = result["break_even"]
    assert len(grid) == 18
    assert {(r["arm"], r["margin"], r["cost_per_customer_usd"]) for r in grid} == {
        (arm, margin, cost)
        for arm in ("M", "W")
        for margin in MARGINS
        for cost in COSTS
    }
    assert len(thresholds) == 6
    assert {(r["arm"], r["margin"]) for r in thresholds} == {
        (arm, margin) for arm in ("M", "W") for margin in MARGINS
    }
    accepted = {r["arm"]: r for r in result["accepted"]["revenue"]}
    for r in thresholds:
        arm = accepted[r["arm"]]
        effect, ci = arm["incremental_usd_per_customer"], arm["welch_95_ci"]
        cost = r["cost_per_customer_usd"]
        assert cost == pytest.approx(effect * r["margin"])
        assert r["welch_bound_costs_usd_per_customer"] == pytest.approx(
            [limit * r["margin"] for limit in ci]
        )
        assert contribution(effect, ci, 10_000, r["margin"], cost)[
            "net_contribution_usd"
        ] == pytest.approx(0, abs=1e-10)
    assert break_even(-2, [-3, -1], 0.4)["cost_per_customer_usd"] == -0.8
    assert break_even(-2, [-3, -1], 0.4)["welch_bound_costs_usd_per_customer"] == [
        -1.2,
        -0.4,
    ]


def test_markdown_memo_and_figures_agree_with_json(sources):
    provenance = {
        "frozen_plan": PLAN,
        "issue_4_merge_commit": MERGE,
        "stage_a_commit": STAGE_A,
        "stage_b_commit": STAGE_B,
        "source_artifacts": [{"path": "synthetic.json", "sha256_lf": "synthetic"}],
    }
    result = {"provenance": provenance, **analyze(*sources)}
    encoded = json.dumps(result, allow_nan=False)
    assert encoded == json.dumps({"provenance": provenance, **analyze(*sources)})
    result = json.loads(encoded)
    report, memo = render_report(result), render_memo(result)
    assert "hypothetical" in report.lower() and "hypothetical" in memo.lower()
    assert "USD/customer" in report and "accounting profit" in report
    assert "neither an observed profit or ROI measure" in memo
    assert 400 <= len(memo.split()) <= 600
    svg = ElementTree.fromstring(render_sensitivity(result))
    cells = [node.attrib for node in svg.iter() if "data-contribution" in node.attrib]
    for cell, row in zip(cells, result["contribution_scenarios"], strict=True):
        point = row["net_contribution_usd"]
        assert cell["data-arm"] == row["arm"]
        assert float(cell["data-margin"]) == row["margin"]
        assert float(cell["data-cost"]) == row["cost_per_customer_usd"]
        assert float(cell["data-contribution"]) == point
        assert (
            usd(point) in report
            and usd_range(row["welch_bound_scenarios_usd"]) in report
        )
        if row["margin"] == 0.4 and row["cost_per_customer_usd"] == 0.05:
            assert usd(point) in memo
    svg = ElementTree.fromstring(render_break_even(result))
    nodes = [node.attrib for node in svg.iter() if "data-estimate" in node.attrib]
    for attrs, row in zip(nodes, result["break_even"], strict=True):
        assert float(attrs["data-estimate"]) == row["cost_per_customer_usd"]
        assert [float(attrs["data-low"]), float(attrs["data-high"])] == (
            row["welch_bound_costs_usd_per_customer"]
        )
        assert usd(row["cost_per_customer_usd"], 4) in report


def test_memo_includes_scaled_individual_newcombe_intervals(sources):
    primary, supporting = sources
    for document in (primary, supporting["primary"]):
        document["contrasts"][1]["ci_95_individual_low"] = -0.004321
        document["contrasts"][1]["ci_95_individual_high"] = 0.012345

    result = analyze(*sources)
    memo = render_memo({"provenance": {}, **result})
    mens, womens = result["conversion_impact"]
    source_cis = [
        [
            1000 * contrast["ci_95_individual_low"],
            1000 * contrast["ci_95_individual_high"],
        ]
        for contrast in primary["contrasts"]
    ]
    mens_ci, womens_ci = source_cis

    assert (
        f"{mens['incremental_per_1000']:.2f} purchases for Mens "
        f"(individual 95% Newcombe CI: {mens_ci[0]:.2f}\u2013{mens_ci[1]:.2f})"
        in memo
    )
    assert (
        f"{womens['incremental_per_1000']:.2f} for Womens "
        f"(individual 95% Newcombe CI: {womens_ci[0]:.2f}\u2013{womens_ci[1]:.2f})"
        in memo
    )
