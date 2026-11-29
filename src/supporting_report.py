"""Render the Stage B report from the machine-readable results."""


def table(headers, rows):
    return [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
        *("| " + " | ".join(row) + " |" for row in rows),
        "",
    ]


def interval(limits, scale=1):
    return f"[{scale * limits['low']:+.4f}, {scale * limits['high']:+.4f}]"


def robust_interval(row):
    return interval({"low": row["ci_low"], "high": row["ci_high"]}, 100)


def decision(row):
    if not row["reject"]:
        return "Insufficient evidence"
    return "Positive" if row["estimate"] > 0 else "Negative"


def render_supporting_report(doc):
    meta = doc["analysis"]
    secondary, lin, moderation = (
        doc[key] for key in ("secondary", "lin", "moderators")
    )
    prep = lin["preprocessing"]
    boot = secondary["bootstrap"]
    lines = [
        "# Hillstrom supporting inference · Issue #4 Stage B",
        "",
        f"Population: {doc['total_randomized']:,} randomized customers. Effects use "
        "assigned arms and the two-week outcome window. Each comparison subtracts "
        "the no-email Control from the email arm.",
        "",
        f"Frozen plan `{meta['frozen_plan_tag']}` at `{meta['frozen_plan_commit']}`. "
        f"Accepted Stage A commit `{meta['accepted_primary_commit']}`.",
        "",
        f"Local CSV SHA-256: `{meta['dataset_sha256']}`. The Stage B Phase 1.7 "
        "rerun, prior-phase acceptance and Stage A authorization are recorded in "
        "the [dated analysis log](analysis-log.md). The Stage B CLI verifies the "
        "checksum, reconciles ITT denominators and checks accepted primary results.",
        "",
        "Holm families at alpha 0.05: two confirmatory conversion tests, four "
        "exploratory visit/spend tests, and four moderator interaction tests. "
        "Rejection requires unrounded adjusted p < 0.05. Every interval below "
        "is an individual 95% interval.",
        "",
        "## Secondary outcomes",
        "",
        *table(
            (
                "Arm",
                "Randomized",
                "Visitors",
                "Non-visitors",
                "Visit rate",
                "Mean USD/customer",
                "Sample SD",
                "Total USD",
                "Zero spenders",
            ),
            (
                (
                    arm,
                    f"{v['n']:,}",
                    f"{v['count']:,}",
                    f"{v['other']:,}",
                    f"{v['rate']:.4%}",
                    f"{s['mean']:.4f}",
                    f"{s['sd']:.4f}",
                    f"{s['total']:,.2f}",
                    f"{s['zeros']:,}",
                )
                for arm, data in secondary["arms"].items()
                for v, s in [(data["visit"], data["spend"])]
            ),
        ),
        "### Visit rate · exploratory score tests",
        "",
        *table(
            (
                "Contrast",
                "RD (probability)",
                "RD (pp)",
                "Newcombe CI (pp)",
                "Score",
                "Raw p",
                "Holm p",
                "Evidence",
            ),
            (
                (
                    row["arm"] + " − Control",
                    f"{row['estimate']:+.8f}",
                    f"{row['percentage_points']:+.4f}",
                    interval(row["ci"], 100),
                    f"{row['statistic']:+.5f}",
                    f"{row['p_value']:.8g}",
                    f"{row['holm_p']:.8g}",
                    decision(row),
                )
                for row in secondary["visit"]
            ),
        ),
        "### Revenue per randomized customer · exploratory Welch tests",
        "",
        *table(
            (
                "Contrast",
                "Difference (USD/customer)",
                "SE",
                "Welch df",
                "t",
                "Welch CI",
                "Percentile bootstrap CI",
                "Raw p",
                "Holm p",
                "Evidence",
            ),
            (
                (
                    row["arm"] + " − Control",
                    f"{row['estimate']:+.4f}",
                    f"{row['se']:.5f}",
                    f"{row['df']:.2f}",
                    f"{row['statistic']:+.5f}",
                    interval(row["ci"]),
                    interval(row["bootstrap_ci"]),
                    f"{row['p_value']:.8g}",
                    f"{row['holm_p']:.8g}",
                    decision(row),
                )
                for row in secondary["spend"]
            ),
        ),
        f"One {boot['rng']} stream (seed {boot['seed']}) draws "
        f"{boot['replications']:,} resamples in Control, M, W order, preserving "
        "arm sizes and sharing the sampled Control within each replicate. Limits "
        "use linear interpolation at the 2.5th and 97.5th percentiles. Welch "
        "supplies inference, with the bootstrap as a sensitivity check for "
        "zero-heavy, typically right-skewed revenue. Revenue and profit are "
        "different quantities.",
        "",
    ]
    for metric, label in (("visit", "Visit rate"), ("spend", "Revenue per customer")):
        for row in secondary[metric]:
            result = decision(row).lower()
            wording = (
                f"evidence of a {result} assignment effect"
                if row["reject"]
                else "insufficient evidence of an assignment effect"
            )
            lines.append(
                f"- {label}, {row['arm']} versus Control: {wording} after Holm."
            )
    lines.extend(
        [
            "",
            "## Lin/HC3 precision comparison",
            "",
            "The adjusted model includes M, W, the complete centered covariate set, "
            "and both treatment interactions with every feature. The unadjusted "
            "model uses M and W on the same observations. Both use OLS, HC3 and "
            "a normal reference distribution. Regression p-values are supporting.",
            "",
            "Encoded features: "
            + ", ".join(f"`{name}`" for name in prep["features"])
            + ".",
            "Reference levels: "
            + ", ".join(
                f"`{name}={value}`" for name, value in prep["reference_levels"].items()
            )
            + ".",
            "Numeric medians are pooled and on the original scale. Missing indicators "
            "are added when present, with log1p applied after history imputation. "
            "Missing categories get an explicit level when present. All encoded "
            "features are centered using the full randomized sample.",
            "Numeric imputation in this run: "
            + (
                str(prep["imputation_medians"])
                if prep["imputation_medians"]
                else "none"
            )
            + ".",
            "",
            *table(
                (
                    "Contrast",
                    "Model",
                    "RD (pp)",
                    "HC3 SE (pp)",
                    "HC3 CI (pp)",
                    "Raw p",
                    "Variance reduction",
                ),
                (
                    (
                        row["arm"] + " − Control",
                        model,
                        f"{100 * est['estimate']:+.4f}",
                        f"{100 * est['standard_error']:.4f}",
                        robust_interval(est),
                        f"{est['p_value']:.8g}",
                        f"{row['variance_reduction']:+.3%}"
                        if model == "adjusted"
                        else "—",
                    )
                    for row in lin["contrasts"]
                    for model in ("unadjusted", "adjusted")
                    for est in [row[model]]
                ),
            ),
            "Variance reduction is 1 − (adjusted HC3 SE / unadjusted HC3 SE)². "
            "Negative values indicate lower precision after adjustment. The accepted "
            "primary conversion decisions come from the Stage A score tests and Holm.",
            "",
            "## Prespecified moderator analyses",
            "",
            f"Newbie compares new (1) to existing (0) customers. Pooled median "
            f"history is USD {moderation['history_median']:.2f}. High history is "
            "strictly above the median. Low history includes ties.",
            "",
            "Each model fits M, W, the binary moderator and both interactions. "
            "An interaction is the email-minus-Control effect for the higher-coded "
            "subgroup minus that effect for the lower-coded subgroup.",
            "",
            *table(
                (
                    "Moderator",
                    "Contrast",
                    "Interaction (pp)",
                    "HC3 SE (pp)",
                    "HC3 CI (pp)",
                    "Raw p",
                    "Holm p",
                    "Evidence",
                ),
                (
                    (
                        row["moderator"],
                        row["arm"] + " − Control",
                        f"{100 * row['estimate']:+.4f}",
                        f"{100 * row['standard_error']:.4f}",
                        robust_interval(row),
                        f"{row['p_value']:.8g}",
                        f"{row['holm_p']:.8g}",
                        decision(row),
                    )
                    for row in moderation["interactions"]
                ),
            ),
        ]
    )
    for row in moderation["interactions"]:
        lines.append(
            f"- {row['arm']} × {row['moderator']}: {decision(row).lower()} "
            "after the four-test interaction adjustment."
        )
    lines.extend(
        [
            "",
            "Subgroup intervals describe direct ITT risk differences. "
            "Evidence of heterogeneity comes from the interaction tests. Inconclusive "
            "interactions leave room for effect differences within the reported "
            "uncertainty. Comparing subgroup interval significance cannot establish "
            "heterogeneity.",
            "",
            *table(
                (
                    "Subgroup",
                    "Arm",
                    "Randomized",
                    "Purchases",
                    "Conversion rate",
                    "RD vs Control (pp)",
                    "Newcombe CI (pp)",
                ),
                (
                    (
                        group["label"],
                        arm,
                        f"{summary['n']:,}",
                        f"{summary['count']:,}",
                        f"{summary['rate']:.4%}",
                        f"{effect['percentage_points']:+.4f}" if effect else "—",
                        interval(effect["ci"], 100) if effect else "—",
                    )
                    for group in moderation["subgroups"]
                    for arm, summary in group["arms"].items()
                    for effect in [
                        next((e for e in group["effects"] if e["arm"] == arm), None)
                    ]
                ),
            ),
            "## Deviations from pre-specified plan",
            "",
            "There were no methodological deviations. After Stage A acceptance, "
            "implementation clarifications specified the bootstrap percentile "
            "convention and stream order, numeric imputation before log1p, reference "
            "coding, and "
            "descriptive Newcombe intervals for the locked subgroups. The analysis log "
            "preserves the earlier disclosure of an unverified pooled-rate remark.",
            "",
            "## Limitations and reproducibility",
            "",
            "The source lacks customer IDs, limiting verification of uniqueness. "
            "Interpretation depends on random assignment, consistent treatments, "
            "reliable measurements and limited interference. The historical population "
            "may differ from current customers. HC3 uses asymptotic inference. "
            "Subgroup estimates have wider uncertainty, and bootstrap sensitivity "
            "reflects sampling "
            "uncertainty under the observed revenue distribution. Practical value "
            "requires decision context. Profitability and rollout remain pending "
            "Issue #5.",
            "",
            "Effect figures: [primary](../figures/primary-conversion.svg), "
            "[visits](../figures/secondary-visit.svg), "
            "[revenue](../figures/secondary-revenue.svg), "
            "[Lin precision](../figures/lin-precision.svg), and "
            "[subgroups](../figures/subgroup-conversion.svg).",
            "",
            "Run the [Phase 1.7 workflow]"
            "(../data/README.md#phase-17--full-local-phase-1-workflow) "
            "first. The following commands regenerate artifacts in the temp directory:",
            "",
            "```powershell",
            "$stageB = Join-Path ([IO.Path]::GetTempPath()) "
            "('hillstrom-' + [guid]::NewGuid())",
            ".\\.venv\\Scripts\\python.exe -m src.analyze_supporting_effects "
            "--output-dir $stageB",
            "$results = Join-Path $stageB 'supporting-inference-results.json'",
            ".\\.venv\\Scripts\\python.exe -m src.generate_effect_figures "
            "$results --output-dir $stageB",
            "```",
            "",
        ]
    )
    return "\n".join(lines)
