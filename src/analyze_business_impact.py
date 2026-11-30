"""Translate the accepted Issue #4 aggregate results into Issue #5 scenarios."""

import argparse
import hashlib
import json
import math
from collections import Counter
from decimal import Decimal, localcontext
from itertools import product
from pathlib import Path

from src.business_impact_report import render_memo, render_report

PLAN = {"tag": "plan-v1.1", "commit": "258866fd23f3b82c07827f55bd0f37467d941295"}
MERGE = "9063e1ab30a57069cd4599b3c320b267b150741d"
STAGE_A = "df37fd645ba8ca7a3221bcfbdc9d1a2abbce23f4"
STAGE_B = "b8a28890c28c310a45adeddf8590554fe0281be0"
DATASET = "0e5893329d8b93cefecc571777672028290ab69865718020c78c7284f291aece"
SOURCES = {
    "reports/primary-inference-results.json": (
        "cf7543287a88c580cfed22dc4e576f0c9a" "e9b769dbf4512315925e9459140a08"
    ),
    "reports/supporting-inference-results.json": (
        "d5dba83947115bbd45f8595eee0c9a666" "24ec127416b4bcfd8406c20d31e3352"
    ),
}
ASSIGNMENTS = {"Control": "No E-Mail", "M": "Mens E-Mail", "W": "Womens E-Mail"}
TARGET = 10_000
MARGINS = (0.20, 0.40, 0.60)
COSTS = (0.01, 0.05, 0.20)
POSITIVE = "positive_across_ci_bounds"
NEGATIVE = "negative_across_ci_bounds"
UNCERTAIN = "uncertain_including_break_even"
CATEGORIES = (POSITIVE, UNCERTAIN, NEGATIVE)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value, label, low=-math.inf, high=math.inf):
    require(
        type(value) in (int, float) and math.isfinite(value) and low <= value <= high,
        f"Invalid numeric field: {label}.",
    )
    return value


def ordered(low, high, label, minimum=-math.inf, maximum=math.inf):
    low = number(low, label, minimum, maximum)
    high = number(high, label, minimum, maximum)
    require(low <= high, f"Reversed {label} interval.")
    return [low, high]


def index_rows(rows, field, expected):
    require(
        isinstance(rows, list) and len(rows) == len(expected),
        f"Incorrect number of {field} rows.",
    )
    indexed = {row[field]: row for row in rows}
    require(set(indexed) == set(expected), f"Invalid or duplicate {field} labels.")
    return indexed


def same(actual, expected, label):
    require(
        math.isclose(actual, expected, abs_tol=1e-12, rel_tol=1e-12),
        f"Inconsistent {label}.",
    )


def p_values(raw, adjusted, reject):
    number(raw, "raw p-value", 0, 1)
    number(adjusted, "Holm p-value", 0, 1)
    require(
        raw <= adjusted and type(reject) is bool and reject == (adjusted < 0.05),
        "Inconsistent accepted Holm decision.",
    )


def accepted_estimates(primary, supporting):
    """Validate only the aggregate source fields consumed by the business analysis."""
    try:
        return _accepted_estimates(primary, supporting)
    except (KeyError, TypeError, AttributeError, OverflowError) as exc:
        raise ValueError("Missing or malformed aggregate source fields.") from exc


def _accepted_estimates(primary, supporting):
    for doc in (primary, supporting):
        require(
            all(
                doc["analysis"][key] == value
                for key, value in {
                    "frozen_plan_tag": PLAN["tag"],
                    "frozen_plan_commit": PLAN["commit"],
                    "dataset_sha256": DATASET,
                    "alpha": 0.05,
                }.items()
            ),
            "Invalid frozen plan, dataset or alpha metadata.",
        )
    meta = supporting["analysis"]
    require(
        meta["accepted_primary_commit"] == STAGE_A
        and meta["holm_families"]["secondary"]
        == ["M visit", "W visit", "M spend", "W spend"],
        "Invalid accepted primary commit or secondary Holm family.",
    )
    require(
        primary["analysis"]["estimand"]
        == "intention-to-treat absolute conversion risk difference"
        and primary["analysis"]["confidence_intervals"]
        == "individual 95% Newcombe/Wilson-score intervals"
        and primary["analysis"]["outcome_window"] == "two weeks"
        and primary["analysis"]["multiplicity"] == "Holm across exactly H1 and H2",
        "Invalid primary estimand, outcome window or inference metadata.",
    )
    for key in ("arms", "contrasts"):
        # JSON serialization preserves numeric and Boolean types in the comparison.
        require(
            json.dumps(primary[key], sort_keys=True)
            == json.dumps(supporting["primary"][key], sort_keys=True),
            "Embedded primary results differ from the primary source.",
        )
    arms = index_rows(primary["arms"], "arm", ASSIGNMENTS)
    contrasts = index_rows(primary["contrasts"], "treatment_arm", ("M", "W"))
    secondary = supporting["secondary"]
    require(set(secondary["arms"]) == set(ASSIGNMENTS), "Invalid secondary arm labels.")
    spend = index_rows(secondary["spend"], "arm", ("M", "W"))
    boot = secondary["bootstrap"]
    require(
        boot["replications"] == 2000 and boot["seed"] == 20261113,
        "Invalid accepted bootstrap metadata.",
    )

    observed = {}
    for arm, label in ASSIGNMENTS.items():
        counts = arms[arm]
        n = counts["randomized"]
        require(
            counts["assignment"] == label and type(n) is int and n > 0,
            f"Invalid assignment or denominator for {arm}.",
        )
        rate = number(counts["conversion_rate"], "conversion rate", 0, 1)
        conversions, other = counts["conversions"], counts["non_conversions"]
        require(
            type(conversions) is type(other) is int
            and min(conversions, other) >= 0
            and conversions + other == n,
            "Primary conversion counts do not reconcile.",
        )
        same(rate, conversions / n, "arm conversion rate")
        summary = secondary["arms"][arm]["spend"]
        require(
            type(summary["n"]) is int
            and summary["n"] == n
            and type(summary["zeros"]) is int
            and 0 <= summary["zeros"] <= n,
            "Secondary spend denominators or zero counts do not reconcile.",
        )
        mean = number(summary["mean"], "mean spend", 0)
        total = number(summary["total"], "total spend", 0)
        same(mean * n, total, "arm spend total")
        observed[arm] = {
            "randomized": n,
            "mean_spend_usd": mean,
            "observed_spend_usd": total,
            "zero_spenders": summary["zeros"],
        }
    total = sum(row["randomized"] for row in observed.values())
    require(
        total
        == primary["reconciliation"]["total_randomized"]
        == supporting["total_randomized"],
        "Total randomized counts do not reconcile.",
    )

    conversion, revenue = [], []
    for arm, hypothesis in (("M", "H1"), ("W", "H2")):
        c, s = contrasts[arm], spend[arm]
        require(
            c["control_arm"] == "Control"
            and c["control_assignment"] == ASSIGNMENTS["Control"]
            and c["treatment_assignment"] == ASSIGNMENTS[arm]
            and c["hypothesis"] == hypothesis
            and c["treatment_n"] == observed[arm]["randomized"]
            and c["control_n"] == observed["Control"]["randomized"],
            "Invalid primary contrast or Control reference.",
        )
        rd = number(c["risk_difference"], "conversion risk difference", -1, 1)
        pp = number(
            c["risk_difference_percentage_points"], "percentage points", -100, 100
        )
        same(
            rd,
            arms[arm]["conversion_rate"] - arms["Control"]["conversion_rate"],
            "treatment minus Control conversion effect",
        )
        same(100 * rd, pp, "conversion effect units")
        p_values(c["raw_p_value"], c["holm_adjusted_p_value"], c["confirmatory_reject"])
        direction = "positive" if rd > 0 else "negative"
        decision = (
            f"statistically_supported_{direction}_effect"
            if c["confirmatory_reject"]
            else "insufficient_evidence"
        )
        require(
            c["decision"] == decision and (rd != 0 or not c["confirmatory_reject"]),
            "Invalid primary decision label.",
        )
        conversion.append(
            {
                "arm": arm,
                "reference_arm": "Control",
                "risk_difference": rd,
                "risk_difference_pp": pp,
                "newcombe_95_ci": ordered(
                    c["ci_95_individual_low"],
                    c["ci_95_individual_high"],
                    "Newcombe",
                    -1,
                    1,
                ),
                "raw_p": c["raw_p_value"],
                "holm_p": c["holm_adjusted_p_value"],
                "reject": c["confirmatory_reject"],
                "decision": c["decision"],
            }
        )
        effect = number(s["estimate"], "incremental revenue")
        same(
            effect,
            observed[arm]["mean_spend_usd"] - observed["Control"]["mean_spend_usd"],
            "treatment minus Control revenue effect",
        )
        p_values(s["p_value"], s["holm_p"], s["reject"])
        require(effect != 0 or not s["reject"], "Invalid secondary decision direction.")
        revenue.append(
            {
                "arm": arm,
                "reference_arm": "Control",
                "incremental_usd_per_customer": effect,
                "welch_95_ci": ordered(s["ci"]["low"], s["ci"]["high"], "Welch"),
                "bootstrap_95_ci": ordered(
                    s["bootstrap_ci"]["low"], s["bootstrap_ci"]["high"], "bootstrap"
                ),
                "raw_p": s["p_value"],
                "holm_p": s["holm_p"],
                "reject": s["reject"],
                "decision": ("positive" if effect > 0 else "negative")
                if s["reject"]
                else "insufficient_evidence",
            }
        )
    return {
        "historical_arms": observed,
        "historical_total_randomized": total,
        "conversion": conversion,
        "revenue": revenue,
    }


def scale(value, factor):
    return float(Decimal(str(value)) * factor)


def contribution(estimate, limits, n, margin, cost):
    """Use decimal arithmetic so exact break-even boundaries keep their sign."""
    effect, low, high, m, c = map(
        lambda x: Decimal(str(x)), (estimate, *limits, margin, cost)
    )
    per_customer = m * effect - c
    lower, upper = n * (m * low - c), n * (m * high - c)
    category = POSITIVE if lower > 0 else NEGATIVE if upper < 0 else UNCERTAIN
    return {
        "target_customers": n,
        "margin": margin,
        "cost_per_customer_usd": cost,
        "incremental_revenue_usd": float(n * effect),
        "before_email_cost_usd": float(n * m * effect),
        "email_cost_usd": float(n * c),
        "contribution_per_customer_usd": float(per_customer),
        "net_contribution_usd": float(n * per_customer),
        "welch_bound_scenarios_usd": [float(lower), float(upper)],
        "category": category,
        "point_sign": (
            "positive"
            if per_customer > 0
            else "negative"
            if per_customer < 0
            else "zero"
        ),
    }


def break_even(estimate, limits, margin):
    m = Decimal(str(margin))
    return {
        "margin": margin,
        "cost_per_customer_usd": scale(estimate, m),
        "welch_bound_costs_usd_per_customer": [
            scale(endpoint, m) for endpoint in limits
        ],
    }


def analyze(primary, supporting):
    accepted = accepted_estimates(primary, supporting)
    conversions, revenues, grid, thresholds = [], [], [], []
    with localcontext() as context:
        context.prec = 50
        for row in accepted["conversion"]:
            conversions.append(
                {
                    "arm": row["arm"],
                    "incremental_per_1000": scale(row["risk_difference"], 1000),
                    "newcombe_95_ci_per_1000": [
                        scale(x, 1000) for x in row["newcombe_95_ci"]
                    ],
                }
            )
        for row in accepted["revenue"]:
            arm, delta, ci = (
                row["arm"],
                row["incremental_usd_per_customer"],
                row["welch_95_ci"],
            )
            revenues.append(
                {
                    "arm": arm,
                    "target_customers": TARGET,
                    "incremental_usd": scale(delta, TARGET),
                    "welch_95_ci_usd": [scale(x, TARGET) for x in ci],
                    "bootstrap_95_ci_usd": [
                        scale(x, TARGET) for x in row["bootstrap_95_ci"]
                    ],
                }
            )
            grid.extend(
                {"arm": arm, **contribution(delta, ci, TARGET, m, c)}
                for m, c in product(MARGINS, COSTS)
            )
            thresholds.extend({"arm": arm, **break_even(delta, ci, m)} for m in MARGINS)
    summary = {}
    for arm in ("M", "W"):
        counts = Counter(row["category"] for row in grid if row["arm"] == arm)
        summary[arm] = {category: counts[category] for category in CATEGORIES}
    return {
        "accepted": accepted,
        "conversion_impact": conversions,
        "revenue_impact": revenues,
        "economic_assumptions": {
            "hypothetical": True,
            "target_customers_per_strategy": TARGET,
            "margins": list(MARGINS),
            "email_costs_usd": list(COSTS),
        },
        "contribution_scenarios": grid,
        "break_even": thresholds,
        "category_counts": summary,
        "reporting_conventions": {
            "classification": {
                POSITIVE: "lower > 0",
                NEGATIVE: "upper < 0",
                UNCERTAIN: "lower <= 0 <= upper",
            },
            "interval_basis": (
                "individual accepted Welch endpoints under fixed assumptions"
            ),
            "scenario_classifications": "descriptive Issue #5 conventions",
            "arithmetic": (
                "decimal from full-precision source values, rounded only for display"
            ),
        },
    }


def load_locked_sources():
    docs, artifacts = [], []
    for path, expected in SOURCES.items():
        data = Path(path).read_bytes().replace(b"\r\n", b"\n")
        digest = hashlib.sha256(data).hexdigest()
        require(
            digest == expected, f"{path} differs from the accepted Issue #4 Git blob."
        )
        docs.append(json.loads(data))
        artifacts.append({"path": path, "sha256_lf": digest})
    return docs, {
        "issue_4_merge_commit": MERGE,
        "stage_a_commit": STAGE_A,
        "stage_b_commit": STAGE_B,
        "frozen_plan": PLAN,
        "dataset_sha256_from_issue_4": DATASET,
        "source_artifacts": artifacts,
        "source_hash_basis": "SHA-256 of LF-normalized bytes",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("reports"))
    args = parser.parse_args()
    sources, provenance = load_locked_sources()
    result = {"provenance": provenance, **analyze(*sources)}
    artifacts = {
        "business-impact-results.json": json.dumps(result, indent=2, allow_nan=False)
        + "\n",
        "business-impact-analysis.md": render_report(result),
        "business-decision-memo.md": render_memo(result),
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, content in artifacts.items():
        (args.output_dir / name).write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
