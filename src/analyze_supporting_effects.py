"""Run the authorized Hillstrom supporting analyses after Phase 1.7 review."""

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from src.analyze_primary_effects import (
    ARM_LABELS,
    EXPECTED_TOTAL,
    PHASE1_ARM_SIZES,
    results_document,
    run_primary_analysis,
    verify_sha256,
)
from src.analyze_secondary_effects import analyze_secondary, binary_summary
from src.regression_adjustment import (
    COVARIATES,
    analyze_moderators,
    encode_covariates,
    fit_lin,
)
from src.supporting_report import render_supporting_report

RAW_CSV = Path(
    "data/raw/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_"
    "2008.03.20.csv"
)
PRIMARY_JSON = Path("reports/primary-inference-results.json")
PRIMARY_COMMIT = "df37fd645ba8ca7a3221bcfbdc9d1a2abbce23f4"
PLAN_COMMIT = "258866fd23f3b82c07827f55bd0f37467d941295"


def read_projected(path):
    fields = ("segment", "conversion", "visit", "spend", *COVARIATES)
    return pd.read_csv(
        path,
        usecols=list(fields),
        dtype="string",
        keep_default_na=False,
        skip_blank_lines=False,
    ).replace(r"^\s*$", pd.NA, regex=True)


def check_primary(preserved, recalculated):
    """Compare every statistical field, allowing only floating-point roundoff."""
    for section in ("arms", "contrasts"):
        first, second = preserved[section], recalculated[section]
        for old, new in zip(first, second, strict=True):
            if old.keys() != new.keys():
                raise ValueError(f"Primary {section} fields changed.")
            for field, value in old.items():
                actual = new[field]
                if isinstance(value, float) and isinstance(actual, float):
                    equal = math.isclose(value, actual, rel_tol=1e-12, abs_tol=0)
                else:
                    equal = type(value) is type(actual) and value == actual
                if not equal:
                    raise ValueError(f"Accepted primary {section}.{field} changed.")


def analyze_supporting(frame, primary, *, expected_sizes):
    lookup = {label: i for i, label in enumerate(ARM_LABELS.values())}
    assignment = frame["segment"].map(lookup)
    if assignment.isna().any():
        raise ValueError("Missing or invalid assignment.")
    codes = assignment.to_numpy(dtype=int)
    denominators = {
        arm: int(np.count_nonzero(codes == i)) for i, arm in enumerate(ARM_LABELS)
    }
    if denominators != expected_sizes or len(frame) != sum(expected_sizes.values()):
        raise ValueError("ITT denominators fail reconciliation.")
    outcomes = {}
    for field in ("conversion", "visit"):
        if not frame[field].isin(("0", "1")).all():
            raise ValueError(f"Missing or invalid {field} outcome.")
        outcomes[field] = frame[field].to_numpy(dtype=int)
    y = outcomes["conversion"]
    spend = pd.to_numeric(frame["spend"], errors="raise").to_numpy(
        dtype=float, na_value=np.nan
    )
    if not np.isfinite(spend).all() or (spend < 0).any():
        raise ValueError("Missing or invalid spend outcome.")
    for i, accepted in enumerate(primary["arms"]):
        observed = binary_summary(y[codes == i])
        if (
            accepted["arm"] != tuple(ARM_LABELS)[i]
            or observed["n"] != accepted["randomized"]
            or observed["count"] != accepted["conversions"]
        ):
            raise ValueError("Projected primary counts differ from accepted Stage A.")

    features, preprocessing = encode_covariates(frame)
    lin = fit_lin(y, codes, features)
    for row, accepted in zip(lin, primary["contrasts"], strict=True):
        if not math.isclose(
            row["unadjusted"]["estimate"],
            accepted["risk_difference"],
            rel_tol=1e-10,
            abs_tol=1e-14,
        ):
            raise ArithmeticError("Unadjusted HC3 coefficient differs from primary RD.")
    return {
        "primary": {key: primary[key] for key in ("arms", "contrasts")},
        "total_randomized": len(frame),
        "secondary": analyze_secondary(codes, outcomes["visit"], spend),
        "lin": {"preprocessing": preprocessing, "contrasts": lin},
        "moderators": analyze_moderators(y, codes, frame),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path, nargs="?", default=RAW_CSV)
    parser.add_argument("--output-dir", type=Path, default=Path("reports"))
    args = parser.parse_args()

    checksum = verify_sha256(args.csv_path)
    primary = json.loads(PRIMARY_JSON.read_text(encoding="utf-8"))
    recalculated = results_document(
        run_primary_analysis(args.csv_path),
        analysis_date="2026-11-29",
        dataset_sha256=checksum,
    )
    check_primary(primary, recalculated)
    result = analyze_supporting(
        read_projected(args.csv_path), primary, expected_sizes=PHASE1_ARM_SIZES
    )
    if result["total_randomized"] != EXPECTED_TOTAL:
        raise ValueError("Unexpected total randomized population.")
    result["analysis"] = {
        "frozen_plan_tag": "plan-v1.1",
        "frozen_plan_commit": PLAN_COMMIT,
        "accepted_primary_commit": PRIMARY_COMMIT,
        "dataset_sha256": checksum,
        "alpha": 0.05,
        "holm_families": {
            "primary": ["M conversion", "W conversion"],
            "secondary": ["M visit", "W visit", "M spend", "W spend"],
            "moderators": ["M newbie", "W newbie", "M history", "W history"],
        },
    }
    serialized = json.dumps(result, indent=2, allow_nan=False) + "\n"
    report = render_supporting_report(json.loads(serialized))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "supporting-inference-results.json").write_text(
        serialized, encoding="utf-8", newline="\n"
    )
    (args.output_dir / "supporting-inference.md").write_text(
        report, encoding="utf-8", newline="\n"
    )
    print(f"Stage B reports written to {args.output_dir}")


if __name__ == "__main__":
    main()
