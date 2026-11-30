"""Render the technical report and executive memo from one business result."""

from src.supporting_report import table

LABELS = {"Control": "No-email Control", "M": "Mens", "W": "Womens"}
CATEGORY_TEXT = {
    "positive_across_ci_bounds": "Positive throughout",
    "uncertain_including_break_even": "Uncertain",
    "negative_across_ci_bounds": "Negative throughout",
}


def usd(value, places=2):
    return f"{'-' if value < 0 else ''}${abs(value):,.{places}f}"


def usd_range(limits, places=2):
    return f"[{usd(limits[0], places)}, {usd(limits[1], places)}]"


def render_report(doc):
    p = doc["provenance"]
    accepted = doc["accepted"]
    arms = accepted["historical_arms"]
    grid = doc["contribution_scenarios"]
    thresholds = doc["break_even"]
    population = accepted["historical_total_randomized"]
    lines = [
        "# Incremental revenue and business impact",
        "",
        "This analysis translates the accepted Issue #4 historical assignment "
        "effects into conditional economics. Each email strategy is evaluated "
        "separately against no-email Control.",
        "",
        "## Provenance",
        "",
        f"Frozen plan `{p['frozen_plan']['tag']}` at `{p['frozen_plan']['commit']}`.",
        f"Accepted Issue #4 merge `{p['issue_4_merge_commit']}` "
        f"(Stage A `{p['stage_a_commit']}`, Stage B `{p['stage_b_commit']}`).",
        "The workflow checks the accepted file hashes and exact agreement of the "
        "primary results embedded in both artifacts.",
        "",
        *table(
            ("Source artifact", "SHA-256 (LF-normalized bytes)"),
            ((f"`{a['path']}`", f"`{a['sha256_lf']}`") for a in p["source_artifacts"]),
        ),
        "## Confirmatory conversion impact",
        "",
        f"The historical two-week experiment retained {population:,} "
        "randomized customers. Scaling the intention-to-treat risk difference "
        "and individual Newcombe 95% endpoints by 1,000 gives expected incremental "
        "purchases per 1,000 eligible customers in a comparable population.",
        "",
        *table(
            (
                "Strategy",
                "RD (pp)",
                "Holm p",
                "Accepted decision",
                "Expected incremental conversions / 1,000",
                "Individual 95% CI",
            ),
            (
                (
                    LABELS[c["arm"]],
                    f"{c['risk_difference_pp']:+.4f}",
                    f"{c['holm_p']:.8g}",
                    c["decision"].replace("_", " ").capitalize(),
                    f"{i['incremental_per_1000']:+.3f}",
                    "[{:+.3f}, {:+.3f}]".format(*i["newcombe_95_ci_per_1000"]),
                )
                for c, i in zip(
                    accepted["conversion"], doc["conversion_impact"], strict=True
                )
            ),
        ),
        "## Exploratory revenue impact",
        "",
        "Historical totals are observed arm revenue. Means include every randomized "
        "customer, including zero spenders.",
        "",
        *table(
            (
                "Historical arm",
                "Randomized",
                "Zero spenders",
                "Mean USD/customer",
                "Observed total USD",
            ),
            (
                (
                    LABELS[key],
                    f"{row['randomized']:,}",
                    f"{row['zero_spenders']:,}",
                    usd(row["mean_spend_usd"], 4),
                    usd(row["observed_spend_usd"]),
                )
                for key, row in arms.items()
            ),
        ),
        *table(
            (
                "Strategy",
                "Incremental USD/customer",
                "Welch individual 95% CI",
                "Bootstrap individual 95% CI",
                "Raw p",
                "Secondary Holm p",
                "Accepted exploratory decision",
            ),
            (
                (
                    LABELS[row["arm"]],
                    usd(row["incremental_usd_per_customer"], 4),
                    usd_range(row["welch_95_ci"], 4),
                    usd_range(row["bootstrap_95_ci"], 4),
                    f"{row['raw_p']:.8g}",
                    f"{row['holm_p']:.8g}",
                    row["decision"].replace("_", " ").capitalize(),
                )
                for row in accepted["revenue"]
            ),
        ),
        *table(
            (
                "Strategy",
                "Target",
                "Illustrative incremental revenue (USD)",
                "Scaled Welch 95% CI",
                "Scaled bootstrap 95% CI",
            ),
            (
                (
                    LABELS[r["arm"]],
                    f"{r['target_customers']:,}",
                    usd(r["incremental_usd"]),
                    usd_range(r["welch_95_ci_usd"]),
                    usd_range(r["bootstrap_95_ci_usd"]),
                )
                for r in doc["revenue_impact"]
            ),
        ),
        "## Illustrative incremental contribution",
        "",
        "Each row models an alternative strategy for **10,000 comparable customers**. "
        "The contribution margins of 20%, 40%, and 60% and incremental email costs "
        "of $0.01, $0.05, and $0.20 per customer are hypothetical. Contribution "
        "before email cost is N × margin × incremental revenue/customer. Net "
        "contribution subtracts N × cost. Applying the same formula to the two "
        "accepted Welch endpoints gives the lower and upper scenarios.",
        "",
        "An unrounded lower value above zero is positive throughout. An unrounded "
        "upper value below zero is negative throughout. The uncertain category "
        "includes a zero endpoint. These descriptive Issue #5 reporting conventions "
        "add neither tests nor rollout criteria.",
        "",
        *table(
            (
                "Strategy",
                "Target",
                "Margin",
                "Cost/customer",
                "Incremental revenue",
                "Before email cost",
                "Total email cost",
                "Net contribution",
                "Welch-bound scenarios (USD)",
                "Point sign",
                "Category",
            ),
            (
                (
                    LABELS[r["arm"]],
                    f"{r['target_customers']:,}",
                    f"{r['margin']:.0%}",
                    usd(r["cost_per_customer_usd"]),
                    usd(r["incremental_revenue_usd"]),
                    usd(r["before_email_cost_usd"]),
                    usd(r["email_cost_usd"]),
                    usd(r["net_contribution_usd"]),
                    usd_range(r["welch_bound_scenarios_usd"]),
                    r["point_sign"],
                    CATEGORY_TEXT[r["category"]],
                )
                for r in grid
            ),
        ),
        *table(
            ("Strategy", *CATEGORY_TEXT.values()),
            (
                (LABELS[arm], *(str(counts[key]) for key in CATEGORY_TEXT))
                for arm, counts in doc["category_counts"].items()
            ),
        ),
        "## Break-even incremental email cost",
        "",
        "The point threshold equals margin × incremental revenue/customer. At "
        "that cost modeled contribution is zero before omitted fixed costs. The "
        "lower and upper thresholds transform the accepted individual Welch "
        "endpoints. Costs below the point threshold imply a positive point estimate "
        "only under the stated assumptions.",
        "",
        *table(
            (
                "Strategy",
                "Margin",
                "Break-even cost (USD/customer)",
                "Welch-bound range (USD/customer)",
            ),
            (
                (
                    LABELS[r["arm"]],
                    f"{r['margin']:.0%}",
                    usd(r["cost_per_customer_usd"], 4),
                    usd_range(r["welch_bound_costs_usd_per_customer"], 4),
                )
                for r in thresholds
            ),
        ),
        "A negative threshold means no nonnegative email cost yields a positive "
        "point-estimate contribution.",
        "",
        "## Interpretation and limitations",
        "",
        "The conversion results provide confirmatory historical evidence. The "
        "revenue results are exploratory. Revenue measures customer spending and "
        "modeled incremental contribution is distinct from accounting profit. "
        "Actual costs, margins, profitability, and ROI were unobserved. Fixed or "
        "setup costs, nonlinear pricing, varying margins, returns, and fulfillment "
        "expenses could reverse a modeled gain.",
        "",
        "The economics assume constant incremental margin and per-customer cost. "
        "The individual intervals describe sampling uncertainty in the accepted "
        "effects. They provide neither simultaneous coverage across scenarios nor "
        "prediction intervals or guarantees for future campaign outcomes. They "
        "exclude uncertainty in economic inputs and transportability.",
        "",
        "Historical effects depend on random assignment, reliable measurement, "
        "and limited interference. Audience, seasonality, creative, and "
        "deliverability can differ today. Each comparison uses a shared Control. "
        "There was no direct Mens-versus-Womens hypothesis test or validated "
        "individual targeting policy.",
        "",
        "## Reproduce from the accepted JSON files",
        "",
        "From the repository root, regenerate all five business artifacts to a "
        "new temporary directory using the pinned environment. The aggregate "
        "workflow requires only the two accepted JSON files. Generated files use "
        "LF, so compare against Git blob bytes or normalize checkout line endings.",
        "",
        "```powershell",
        "$out = Join-Path ([IO.Path]::GetTempPath()) "
        "('hillstrom-' + [guid]::NewGuid())",
        ".\\.venv\\Scripts\\python.exe -m src.analyze_business_impact "
        "--output-dir $out",
        "$results = Join-Path $out 'business-impact-results.json'",
        ".\\.venv\\Scripts\\python.exe -m src.generate_business_figures "
        "$results --output-dir $out",
        "```",
        "",
        "[Decision memo](business-decision-memo.md) · "
        "[Contribution sensitivity figure](../figures/contribution-sensitivity.svg) · "
        "[Break-even figure](../figures/break-even-email-cost.svg)",
        "",
    ]
    return "\n".join(lines)


def render_memo(doc):
    accepted = doc["accepted"]
    count = doc["category_counts"]
    m, w = doc["conversion_impact"]
    rm, rw = accepted["revenue"]
    population = accepted["historical_total_randomized"]
    m_gain, w_gain = m["incremental_per_1000"], w["incremental_per_1000"]
    m_ci, w_ci = m["newcombe_95_ci_per_1000"], w["newcombe_95_ci_per_1000"]
    m_revenue = usd(rm["incremental_usd_per_customer"], 4)
    w_revenue = usd(rw["incremental_usd_per_customer"], 4)
    grid = {
        (row["arm"], row["margin"], row["cost_per_customer_usd"]): row
        for row in doc["contribution_scenarios"]
    }
    mid_m, mid_w = (grid[arm, 0.4, 0.05] for arm in ("M", "W"))
    high_m, high_w = (grid[arm, 0.2, 0.2] for arm in ("M", "W"))
    costs = {
        arm: [
            usd(r["cost_per_customer_usd"], 3)
            for r in doc["break_even"]
            if r["arm"] == arm
        ]
        for arm in ("M", "W")
    }

    def scenario(row):
        return (
            f"{usd(row['net_contribution_usd'])} "
            f"(Welch-bound scenarios {usd_range(row['welch_bound_scenarios_usd'])})"
        )

    def tally(arm):
        a, b, c = (count[arm][key] for key in CATEGORY_TEXT)
        return f"{a} positive throughout, {b} uncertain, and {c} negative throughout"

    def positives(arm):
        assumptions = doc["economic_assumptions"]
        margins = assumptions["margins"]
        groups = []
        for cost in assumptions["email_costs_usd"]:
            selected = [
                f"{m:.0%}" for m in margins
                if grid[arm, m, cost]["category"] == "positive_across_ci_bounds"
            ]
            if selected:
                if len(selected) == len(margins):
                    where = "all margins"
                else:
                    where = " and ".join(selected) + (
                        " margin" if len(selected) == 1 else " margins"
                    )
                groups.append(f"{usd(cost)} at {where}")
        if len(groups) <= 1:
            return groups[0] if groups else "none"
        return ", ".join(groups[:-1]) + " and " + groups[-1]

    return "\n".join(
        [
            "# Business decision memo",
            "",
            "**To Marketing and Finance leadership**",
            "",
            "## Decision question",
            "",
            "Do promotional emails actually make more customers buy, "
            "and when is sending them worth the cost?",
            "",
            "## Evidence",
            "",
            f"In the historical Hillstrom experiment, {population:,} "
            "customers were randomized to a Mens email, a Womens email, or no email. "
            "Both email assignments increased two-week purchase conversion versus no "
            "email under the prespecified confirmatory test. In a comparable "
            f"population, the estimated gain per 1,000 eligible customers is "
            f"{m_gain:.2f} purchases for Mens (individual 95% Newcombe CI: "
            f"{m_ci[0]:.2f}\u2013{m_ci[1]:.2f}) and {w_gain:.2f} for Womens "
            f"(individual 95% Newcombe CI: {w_ci[0]:.2f}\u2013{w_ci[1]:.2f}). "
            "These are expected effects under comparable conditions.",
            "",
            f"The exploratory revenue gain was {m_revenue} "
            f"per assigned customer for Mens (individual 95% Welch CI "
            f"{usd_range(rm['welch_95_ci'], 4)}) and "
            f"{w_revenue} for Womens "
            f"({usd_range(rw['welch_95_ci'], 4)}). These estimates include customers "
            "who spent zero. Both comparisons passed the secondary Holm adjustment, "
            "and bootstrap sensitivity gave similar ranges.",
            "",
            "## Illustrative economics",
            "",
            "The prespecified grid evaluates each strategy separately at 10,000 "
            "customers, with 20%, 40%, or 60% contribution margins and $0.01, "
            "$0.05, or $0.20 incremental email costs per customer. These inputs "
            "are hypothetical. "
            f"Across the nine settings per email, Mens had {tally('M')}. Womens had "
            f"{tally('W')}. Mens stayed positive throughout the Welch-bound "
            f"scenarios at {positives('M')}. Womens did so at {positives('W')}.",
            "",
            "At the illustrative grid midpoint (40% margin and $0.05 per customer), "
            f"net modeled contribution is {scenario(mid_m)} for Mens and "
            f"{scenario(mid_w)} for Womens. At 20% margin and $0.20 cost, the figures "
            f"are {scenario(high_m)} and {scenario(high_w)}, respectively. Positive "
            "conversion evidence alone cannot establish profitability.",
            "",
            "The point-estimate break-even costs per customer are "
            f"{', '.join(costs['M'])} for Mens and {', '.join(costs['W'])} "
            "for Womens at 20%, 40%, and 60% "
            "margin, respectively. These are thresholds before setup or fixed costs.",
            "",
            "## Recommendation",
            "",
            "Keep both email strategies under consideration. Have Finance verify "
            "incremental costs, contribution margins after returns and fulfillment, "
            "and fixed costs. Before a production rollout, confirm the economics "
            "and applicability to today's audience with a prospective randomized "
            "test. Mens has higher modeled contribution under the common grid "
            "assumptions. The experiment evaluated each email against Control, "
            "so the modeled ranking is descriptive.",
            "",
            "## Limitations",
            "",
            "Audience behavior, seasonality, creative, and deliverability may have "
            "changed. Interpretation relies on random assignment, reliable "
            "measurement, and limited interference. Each interval reflects "
            "sampling uncertainty for "
            "one historical effect and leaves uncertainty in future campaign outcomes "
            "and costs. Fixed costs or varying margins could reverse the economics. "
            "The experiment yields neither an observed profit or ROI measure nor a "
            "validated individualized targeting policy.",
            "",
        ]
    )
