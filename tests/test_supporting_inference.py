import copy
import json
import warnings
from dataclasses import asdict
from xml.etree import ElementTree

import numpy as np
import pandas as pd
import pytest
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import confint_proportions_2indep

from src.analyze_primary_effects import ARM_LABELS, run_primary_analysis
from src.analyze_secondary_effects import (
    BOOTSTRAP_REPLICATIONS,
    BOOTSTRAP_SEED,
    adjust_four,
    analyze_secondary,
    bootstrap_intervals,
    spend_summary,
    welch_difference,
)
from src.analyze_supporting_effects import analyze_supporting, check_primary
from src.generate_effect_figures import figure_data, render_svg
from src.regression_adjustment import (
    analyze_moderators,
    assignment_design,
    encode_covariates,
    fit_hc3,
    fit_lin,
    interacted_design,
    moderator_groups,
)
from src.supporting_report import render_supporting_report


def test_real_all_zero_primary_score_stops(tmp_path):
    csv = tmp_path / "zeros.csv"
    csv.write_text(
        "segment,conversion\n"
        + "".join(f"{label},0\n" * 5 for label in ARM_LABELS.values())
    )
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=RuntimeWarning, module="statsmodels")
        with pytest.raises(ArithmeticError, match="score test returned a non-finite"):
            run_primary_analysis(csv, expected_total=15, expected_arm_sizes=None)


def test_welch_formula_and_scipy_agree_including_zeros():
    a, b = [0, 4, 12, 0, 20, 0], [0, 0, 4, 0]
    result = welch_difference(spend_summary(a), spend_summary(b))
    direct = stats.ttest_ind(a, b, equal_var=False)
    ci = direct.confidence_interval()
    assert spend_summary(a)["zeros"] == 3
    assert spend_summary(a)["n"] == 6
    assert result["estimate"] == 5
    assert result["se"] == pytest.approx((344 / 30 + 12 / 12) ** 0.5)
    assert result["df"] == pytest.approx(direct.df)
    assert result["statistic"] == pytest.approx(direct.statistic)
    assert result["p_value"] == pytest.approx(direct.pvalue)
    assert list(result["ci"].values()) == pytest.approx(ci)


def test_bootstrap_matches_separate_full_replication_reference():
    spend = {
        key: np.arange(i + 2, dtype=float) ** 2 for i, key in enumerate(ARM_LABELS)
    }
    assert BOOTSTRAP_REPLICATIONS == 2000
    assert BOOTSTRAP_SEED == 20261113
    rng = np.random.default_rng(20261113)
    differences = []
    for _ in range(2000):
        c, m, w = [rng.choice(a, len(a), replace=True).mean() for a in spend.values()]
        differences.append((m - c, w - c))
    expected = np.percentile(differences, [2.5, 97.5], axis=0).T
    actual = bootstrap_intervals(spend)
    assert actual == bootstrap_intervals(spend)
    for arm, limits in zip(("M", "W"), expected, strict=True):
        assert list(actual[arm].values()) == pytest.approx(limits)


def test_secondary_visit_itt_intervals_and_four_p_values():
    codes = np.repeat([0, 1, 2], [5, 6, 7])
    visit = np.array([1, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0])
    spend = visit * np.arange(len(visit))
    doc = analyze_secondary(codes, visit, spend)
    m = doc["visit"][0]
    assert m["estimate"] == pytest.approx(0.3)
    assert list(m["ci"].values()) == pytest.approx(
        confint_proportions_2indep(3, 6, 1, 5, method="newcomb")
    )
    assert doc["arms"]["M"]["spend"]["zeros"] == 3
    rows = doc["visit"] + doc["spend"]
    raw = [r["p_value"] for r in rows]
    assert min(r["holm_p"] for r in rows) == pytest.approx(min(1, 4 * min(raw)))
    with pytest.raises(ValueError, match="exactly four"):
        adjust_four(rows[:2])


def test_pooled_multivariable_encoding_imputation_and_missing_levels():
    frame = pd.DataFrame(
        {
            "history": [0, 8, None],
            "recency": [1, None, 3],
            "newbie": [0, 1, 1],
            "mens": [1, 0, 1],
            "womens": [0, 1, 1],
            "channel": ["Web", "Phone", None],
            "zip_code": ["Urban", "Rural", "Urban"],
            "visit": ["opaque"] * 3,
        }
    )
    x, meta = encode_covariates(frame)
    assert meta["reference_levels"] == {"channel": "Phone", "zip_code": "Rural"}
    assert meta["imputation_medians"] == {"history": 4, "recency": 2}
    assert "visit" not in meta["features"]
    encoded = dict(zip(meta["features"], x.T, strict=True))
    assert encoded["log1p(history)"] == pytest.approx(np.log1p([0, 8, 4]))
    assert encoded["history=Missing"].tolist() == [0, 0, 1]
    assert encoded["channel=Missing"].tolist() == [0, 0, 1]
    assert encoded["zip_code=Urban"].tolist() == [1, 0, 1]
    frame.loc[0, "history"] = -1
    with pytest.raises(ValueError, match="history"):
        encode_covariates(frame)


def heterogeneous_cells():
    # Within-cell binary outcomes give intercept and slope known from proportions.
    ns = ((15, 5), (8, 12), (10, 10))
    buys = ((3, 2), (2, 9), (3, 5))
    cells = [
        (arm, z, n, buy)
        for arm, (sizes, counts) in enumerate(zip(ns, buys, strict=True))
        for z, (n, buy) in enumerate(zip(sizes, counts, strict=True))
    ]
    codes = np.repeat([a for a, _, _, _ in cells], [n for _, _, n, _ in cells])
    z = np.repeat([z for _, z, _, _ in cells], [n for _, _, n, _ in cells])
    y = np.concatenate([[1] * buy + [0] * (n - buy) for _, _, n, buy in cells])
    return y, codes, z


def test_pooled_centering_detects_control_only_and_within_arm_errors():
    y, codes, z = heterogeneous_cells()
    x = z[:, None]
    result = fit_lin(y, codes, x)
    # M - Control is 0.05 at z=0 and 0.35 at z=1.
    expected = 0.05 + 0.30 * z.mean()
    assert result[0]["adjusted"]["estimate"] == pytest.approx(expected)
    base = assignment_design(codes)
    for incorrect in (
        x - x[codes == 0].mean(),
        x - np.array([x[codes == arm].mean() for arm in codes])[:, None],
    ):
        wrong = fit_hc3(y, interacted_design(base, incorrect))
        assert wrong.params[1] != pytest.approx(expected)


def test_multivariable_lin_hc3_against_independent_block_formulas():
    rng = np.random.default_rng(912)
    codes = np.repeat([0, 1, 2], 25)
    x = rng.normal(size=(len(codes), 4))
    y = rng.binomial(1, 0.4, len(codes))
    rows = fit_lin(y, codes, x)
    for label, features in (("adjusted", x - x.mean(axis=0)), ("unadjusted", x[:, :0])):
        estimates = []
        for arm in (0, 1, 2):
            mask = codes == arm
            design = np.column_stack([np.ones(mask.sum()), features[mask]])
            pinv = np.linalg.pinv(design)
            beta = pinv @ y[mask]
            leverage = (design * pinv.T).sum(axis=1)
            residual = (y[mask] - design @ beta) / (1 - leverage)
            estimates.append((beta[0], np.sum((pinv[0] * residual) ** 2)))
        for row, (value, variance) in zip(rows, estimates[1:], strict=True):
            assert row[label]["estimate"] == pytest.approx(value - estimates[0][0])
            assert row[label]["standard_error"] == pytest.approx(
                np.sqrt(variance + estimates[0][1])
            )
    for row in rows:
        adj, unadj = [row[k]["standard_error"] for k in ("adjusted", "unadjusted")]
        assert row["variance_reduction"] == pytest.approx(1 - (adj / unadj) ** 2)
    assert any(row["variance_reduction"] < 0 for row in rows)


def test_moderator_split_and_interactions():
    ties = pd.DataFrame({"newbie": [0, 1, 1, 0], "history": [0, 3, 3, 10]})
    groups, median = moderator_groups(ties)
    assert median == 3
    assert groups["history"].tolist() == [0, 0, 0, 1]
    y, codes, z = heterogeneous_cells()
    frame = pd.DataFrame({"newbie": z, "history": 3 + 10 * z})
    result = analyze_moderators(y, codes, frame)
    assert len(result["interactions"]) == 4
    for first, second in zip(
        result["interactions"][:2], result["interactions"][2:], strict=True
    ):
        assert first["estimate"] == second["estimate"]
    assert result["interactions"][0]["estimate"] == pytest.approx(0.30)
    new = result["subgroups"][1]
    assert new["arms"]["M"]["n"] == 12
    assert list(new["effects"][0]["ci"].values()) == pytest.approx(
        confint_proportions_2indep(9, 12, 2, 5, method="newcomb")
    )
    with pytest.raises(ValueError, match="moderator"):
        moderator_groups(frame.assign(history=np.nan))


def test_invalid_and_degenerate_inputs():
    for invalid in ([-1, 1], [np.nan, 0], [np.inf, 0], [0]):
        with pytest.raises(ValueError, match="spend"):
            spend_summary(invalid)
    zeros = spend_summary([0, 0])
    with pytest.raises(ArithmeticError, match="variance"):
        welch_difference(zeros, zeros)
    y, codes, z = heterogeneous_cells()
    with pytest.raises(ValueError, match="rank"):
        fit_lin(y, codes, np.column_stack((z, z)))
    with pytest.raises(ValueError, match="both values"):
        fit_lin(np.zeros_like(y), codes, z[:, None])
    with pytest.raises(ValueError, match="nonfinite"):
        fit_hc3(y, np.full((len(y), 1), np.nan))


def test_synthetic_report_figures_and_separate_holm_families(tmp_path):
    rng = np.random.default_rng(431)
    n = 180
    frame = pd.DataFrame(
        {
            "segment": np.repeat(list(ARM_LABELS.values()), 60),
            "conversion": rng.binomial(1, 0.3, n).astype(str),
            "visit": rng.binomial(1, 0.6, n).astype(str),
            "spend": rng.integers(0, 5, n),
            "history": rng.integers(0, 50, n),
            "recency": rng.integers(1, 5, n),
            "newbie": rng.integers(0, 2, n),
            "mens": rng.integers(0, 2, n),
            "womens": rng.integers(0, 2, n),
            "channel": rng.choice(["Web", "Phone"], n),
            "zip_code": rng.choice(["Rural", "Urban"], n),
        }
    )
    path = tmp_path / "synthetic.csv"
    frame.to_csv(path, index=False)
    primary = asdict(
        run_primary_analysis(path, expected_total=n, expected_arm_sizes=None)
    )
    with pytest.raises(ValueError, match="denominators"):
        analyze_supporting(
            frame.iloc[:-1], primary, expected_sizes=dict.fromkeys(ARM_LABELS, 60)
        )
    with pytest.raises(ValueError, match="visit"):
        analyze_supporting(
            frame.assign(visit=pd.NA),
            primary,
            expected_sizes=dict.fromkeys(ARM_LABELS, 60),
        )
    result = analyze_supporting(
        frame, primary, expected_sizes=dict.fromkeys(ARM_LABELS, 60)
    )
    result["analysis"] = dict.fromkeys(
        (
            "frozen_plan_tag",
            "frozen_plan_commit",
            "accepted_primary_commit",
            "dataset_sha256",
        ),
        "synthetic",
    )
    doc = json.loads(json.dumps(result, allow_nan=False))
    check_primary(primary, doc["primary"])
    changed = copy.deepcopy(doc["primary"])
    changed["contrasts"][0]["raw_p_value"] *= 2
    with pytest.raises(ValueError, match="raw_p_value"):
        check_primary(primary, changed)

    for family in (
        doc["secondary"]["visit"] + doc["secondary"]["spend"],
        doc["moderators"]["interactions"],
    ):
        assert len(family) == 4
        expected = multipletests([r["p_value"] for r in family], method="holm")[1]
        assert [r["holm_p"] for r in family] == pytest.approx(expected)
    report = render_supporting_report(doc)
    assert "Insufficient evidence" in report
    row = doc["secondary"]["visit"][0]
    assert f"{row['percentage_points']:+.4f}" in report
    figures = figure_data(doc)
    assert len(figures) == 5
    title, subtitle, rows = figures["secondary-visit"]
    svg = ElementTree.fromstring(render_svg(title, subtitle, "Percentage points", rows))
    point = next(node for node in svg.iter() if "data-estimate" in node.attrib)
    assert float(point.attrib["data-estimate"]) == row["percentage_points"]
    assert float(point.attrib["data-low"]) == 100 * row["ci"]["low"]
    assert float(point.attrib["data-high"]) == 100 * row["ci"]["high"]
