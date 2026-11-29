"""Frozen visit and revenue analyses for the separate four-test Holm family."""

from dataclasses import asdict

import numpy as np
from scipy.stats import t

from src.analyze_primary_effects import ARM_LABELS
from src.statistical_inference import (
    ALPHA,
    absolute_risk_difference,
    holm_adjust,
    newcombe_risk_difference_interval,
    score_test_risk_difference,
)

BOOTSTRAP_SEED = 20261113
BOOTSTRAP_REPLICATIONS = 2000


def binary_summary(values):
    values = np.asarray(values)
    if values.ndim != 1 or not values.size or not np.isin(values, (0, 1)).all():
        raise ValueError("Expected a nonempty vector of valid binary outcomes.")
    count = int(values.sum())
    return {
        "n": values.size,
        "count": count,
        "other": values.size - count,
        "rate": count / values.size,
    }


def binary_difference(treatment, control):
    counts = (treatment["count"], treatment["n"], control["count"], control["n"])
    estimate = absolute_risk_difference(*counts)
    return {
        "estimate": estimate,
        "percentage_points": 100 * estimate,
        "ci": asdict(newcombe_risk_difference_interval(*counts)),
    }


def spend_summary(values):
    values = np.asarray(values, dtype=float)
    if (
        values.ndim != 1
        or values.size < 2
        or not np.isfinite(values).all()
        or (values < 0).any()
    ):
        raise ValueError("Expected at least two finite nonnegative spend observations.")
    return {
        "n": values.size,
        "mean": float(values.mean()),
        "sd": float(values.std(ddof=1)),
        "total": float(values.sum()),
        "zeros": int(np.count_nonzero(values == 0)),
    }


def welch_difference(treatment, control):
    estimate = treatment["mean"] - control["mean"]
    a, b = (arm["sd"] ** 2 / arm["n"] for arm in (treatment, control))
    variance = a + b
    if not np.isfinite(variance) or variance <= 0:
        raise ArithmeticError("Welch inference requires positive finite variance.")
    se = np.sqrt(variance)
    df = variance**2 / (a**2 / (treatment["n"] - 1) + b**2 / (control["n"] - 1))
    statistic = estimate / se
    p_value = 2 * t.sf(abs(statistic), df)
    margin = t.ppf(1 - ALPHA / 2, df) * se
    if not np.isfinite([estimate, se, df, statistic, p_value, margin]).all():
        raise ArithmeticError("Welch inference produced a nonfinite result.")
    return {
        "estimate": estimate,
        "se": float(se),
        "df": df,
        "statistic": float(statistic),
        "p_value": float(p_value),
        "ci": {"low": float(estimate - margin), "high": float(estimate + margin)},
    }


def bootstrap_intervals(spend):
    """Draw each arm once per replication, sharing that Control draw."""
    rng = np.random.Generator(np.random.PCG64(BOOTSTRAP_SEED))
    differences = np.empty((BOOTSTRAP_REPLICATIONS, 2))
    for row in differences:
        control, mens, womens = (
            values[rng.integers(len(values), size=len(values))].mean()
            for values in (spend[arm] for arm in ARM_LABELS)
        )
        row[:] = mens - control, womens - control
    limits = np.quantile(differences, [0.025, 0.975], axis=0, method="linear")
    if not np.isfinite(limits).all():
        raise ArithmeticError("Bootstrap produced nonfinite limits.")
    return {
        arm: {"low": float(low), "high": float(high)}
        for arm, (low, high) in zip(("M", "W"), limits.T, strict=True)
    }


def adjust_four(rows):
    if len(rows) != 4:
        raise ValueError("Expected exactly four p-values in this Holm family.")
    adjusted = holm_adjust([row["p_value"] for row in rows])
    for row, p, reject in zip(
        rows, adjusted.adjusted_p_values, adjusted.reject, strict=True
    ):
        row.update(holm_p=p, reject=reject)


def analyze_secondary(codes, visit, spend):
    spend_by_arm = {arm: spend[codes == i] for i, arm in enumerate(ARM_LABELS)}
    arms = {
        arm: {
            "visit": binary_summary(visit[codes == i]),
            "spend": spend_summary(spend_by_arm[arm]),
        }
        for i, arm in enumerate(ARM_LABELS)
    }
    bootstrap = bootstrap_intervals(spend_by_arm)
    visits, revenue = [], []
    for arm in ("M", "W"):
        v, c = (arms[key]["visit"] for key in (arm, "Control"))
        test = score_test_risk_difference(v["count"], v["n"], c["count"], c["n"])
        visits.append({"arm": arm, **binary_difference(v, c), **asdict(test)})
        revenue.append(
            {
                "arm": arm,
                **welch_difference(arms[arm]["spend"], arms["Control"]["spend"]),
                "bootstrap_ci": bootstrap[arm],
            }
        )
    adjust_four(visits + revenue)
    return {
        "arms": arms,
        "visit": visits,
        "spend": revenue,
        "bootstrap": {
            "seed": BOOTSTRAP_SEED,
            "replications": BOOTSTRAP_REPLICATIONS,
            "rng": "PCG64",
            "arm_order": list(ARM_LABELS),
            "quantile_method": "linear",
        },
    }
