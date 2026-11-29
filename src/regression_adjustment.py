"""Frozen multivariable Lin precision analysis and two moderator models."""

from dataclasses import asdict

import numpy as np
import pandas as pd
import statsmodels.api as sm

from src.analyze_primary_effects import ARM_LABELS
from src.analyze_secondary_effects import adjust_four, binary_difference, binary_summary
from src.statistical_inference import ALPHA, _regression_estimate, variance_reduction

NUMERIC = ("history", "recency", "newbie", "mens", "womens")
CATEGORICAL = ("channel", "zip_code")
COVARIATES = NUMERIC + CATEGORICAL
SUBGROUPS = {"newbie": ("Existing", "New"), "history": ("Low history", "High history")}


def numeric_covariate(series):
    return pd.to_numeric(series, errors="raise").to_numpy(dtype=float, na_value=np.nan)


def encode_covariates(frame):
    columns, references, medians = {}, {}, {}
    for name in NUMERIC:
        values = numeric_covariate(frame[name])
        missing = np.isnan(values)
        observed = values[~missing]
        if not observed.size or not np.isfinite(observed).all() or (observed < 0).any():
            raise ValueError(f"Invalid or entirely missing numeric covariate: {name}.")
        if name in ("newbie", "mens", "womens") and not np.isin(observed, (0, 1)).all():
            raise ValueError(f"Expected a binary covariate: {name}.")
        if missing.any():
            medians[name] = float(np.median(observed))
            values = np.where(missing, medians[name], values)
        encoded_name = "log1p(history)" if name == "history" else name
        columns[encoded_name] = np.log1p(values) if name == "history" else values
        if missing.any():
            columns[f"{name}=Missing"] = missing.astype(float)

    for name in CATEGORICAL:
        values = frame[name].astype("string").fillna("Missing")
        levels = sorted(set(values) - {"Missing"})
        if not levels:
            raise ValueError(f"Entirely missing categorical covariate: {name}.")
        reference = references[name] = levels[0]
        for level in sorted(set(values) - {reference}):
            columns[f"{name}={level}"] = (values == level).to_numpy(dtype=float)
    return np.column_stack(list(columns.values())), {
        "features": list(columns),
        "reference_levels": references,
        "imputation_medians": medians,
    }


def assignment_design(codes):
    codes = np.asarray(codes)
    if codes.ndim != 1 or set(codes) != {0, 1, 2}:
        raise ValueError("Expected the three frozen assignment codes.")
    return np.column_stack((np.ones(len(codes)), codes == 1, codes == 2))


def interacted_design(base, features):
    return np.column_stack(
        (base, features, base[:, 1:2] * features, base[:, 2:3] * features)
    )


def fit_hc3(y, design):
    if not np.isin(y, (0, 1)).all() or np.unique(y).size != 2:
        raise ValueError("Expected a binary conversion outcome with both values.")
    if (
        not np.isfinite(design).all()
        or design.shape[0] <= design.shape[1]
        or np.linalg.matrix_rank(design) != design.shape[1]
    ):
        raise ValueError("HC3 design is nonfinite or rank deficient.")
    model = sm.OLS(y, design).fit(cov_type="HC3", use_t=False)
    if not np.isfinite(model.cov_params()).all():
        raise ArithmeticError("Nonfinite HC3 covariance.")
    return model


def fit_lin(y, codes, features):
    base = assignment_design(codes)
    centered = features - features.mean(axis=0)
    np.testing.assert_allclose(centered.mean(axis=0), 0, atol=1e-12)
    adjusted = fit_hc3(y, interacted_design(base, centered))
    unadjusted = fit_hc3(y, base)
    rows = []
    for index, arm in enumerate(("M", "W"), 1):
        adj = _regression_estimate(adjusted, index, ALPHA)
        unadj = _regression_estimate(unadjusted, index, ALPHA)
        rows.append(
            {
                "arm": arm,
                "adjusted": asdict(adj),
                "unadjusted": asdict(unadj),
                "variance_reduction": variance_reduction(
                    adj.standard_error, unadj.standard_error
                ),
            }
        )
    return rows


def moderator_groups(frame):
    newbie = numeric_covariate(frame["newbie"])
    history = numeric_covariate(frame["history"])
    if (
        not np.isin(newbie, (0, 1)).all()
        or not np.isfinite(history).all()
        or (history < 0).any()
    ):
        raise ValueError("Missing or invalid locked moderator values.")
    median = float(np.median(history))
    return {
        "newbie": newbie.astype(int),
        "history": (history > median).astype(int),
    }, median


def analyze_moderators(y, codes, frame):
    groups, median = moderator_groups(frame)
    base = assignment_design(codes)
    interactions, subgroups = [], []
    for name, variable in groups.items():
        model = fit_hc3(y, interacted_design(base, variable[:, None]))
        for index, arm in enumerate(("M", "W"), 4):
            effect = _regression_estimate(model, index, ALPHA)
            interactions.append({"moderator": name, "arm": arm, **asdict(effect)})
        for level, label in enumerate(SUBGROUPS[name]):
            arms = {
                arm: binary_summary(y[(codes == i) & (variable == level)])
                for i, arm in enumerate(ARM_LABELS)
            }
            effects = [
                {"arm": arm, **binary_difference(arms[arm], arms["Control"])}
                for arm in ("M", "W")
            ]
            subgroups.append(
                {"moderator": name, "label": label, "arms": arms, "effects": effects}
            )
    adjust_four(interactions)
    return {
        "history_median": median,
        "interactions": interactions,
        "subgroups": subgroups,
    }
