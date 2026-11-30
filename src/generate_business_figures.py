"""Render deterministic static SVGs from the Issue #5 result JSON."""

import argparse
import json
from pathlib import Path

from src.generate_effect_figures import render_svg

LABEL = {"M": "Mens email", "W": "Womens email"}


def color(value, limit):
    neutral = (248, 250, 252)
    end = (245, 174, 129) if value < 0 else (131, 190, 232)
    fraction = abs(value) / limit
    rgb = (round(a + fraction * (b - a)) for a, b in zip(neutral, end, strict=True))
    return "#" + "".join(f"{part:02x}" for part in rgb)


def render_sensitivity(doc):
    assumptions = doc["economic_assumptions"]
    margins = assumptions["margins"]
    costs = assumptions["email_costs_usd"]
    rows = {
        (r["arm"], r["margin"], r["cost_per_customer_usd"]): r
        for r in doc["contribution_scenarios"]
    }
    limit = max(abs(r["net_contribution_usd"]) for r in rows.values()) or 1

    def label(x, y, value, *, size=15, anchor="start", weight=400):
        return (
            f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{value}</text>'
        )

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="928" height="434" '
        'viewBox="0 0 928 434" role="img" aria-labelledby="title desc">',
        '<title id="title">Illustrative contribution sensitivity</title>',
        '<desc id="desc">Modeled net incremental contribution in USD at three '
        "hypothetical margins and three costs, separately for Mens and Womens "
        "emails. Both panels use the same color scale centered at zero.</desc>",
        '<rect width="928" height="434" fill="white"/>',
        '<g fill="#172d44" font-family="system-ui, sans-serif">',
        label(29, 39, "Illustrative contribution sensitivity", size=25, weight=700),
        label(
            29,
            64,
            f"{assumptions['target_customers_per_strategy']:,} hypothetical "
            "customers per strategy · Net contribution (USD)",
        ),
    ]
    for panel, (arm, name) in enumerate(LABEL.items()):
        x = 29 + panel * 455
        parts.extend(
            [
                label(x, 110, name, size=19, weight=650),
                label(
                    x + 253,
                    139,
                    "Incremental email cost (USD/customer)",
                    anchor="middle",
                ),
                label(x, 167, "Margin", size=13),
            ]
        )
        for j, cost in enumerate(costs):
            parts.append(label(x + 131 + j * 121, 167, f"${cost:.2f}", anchor="middle"))
        for i, margin in enumerate(margins):
            y = 179 + i * 48
            parts.append(label(x + 5, y + 27, f"{margin:.0%}"))
            for j, cost in enumerate(costs):
                point = rows[arm, margin, cost]["net_contribution_usd"]
                cell = x + 73 + j * 121
                parts.extend(
                    [
                        f'<g data-arm="{arm}" data-margin="{margin}" '
                        f'data-cost="{cost}" '
                        f'data-contribution="{point!r}">',
                        f'<rect x="{cell}" y="{y}" width="116" height="43" rx="4" '
                        f'fill="{color(point, limit)}" stroke="#d2dce8"/>',
                        label(
                            cell + 58,
                            y + 27,
                            f"{point:+,.0f}",
                            anchor="middle",
                            weight=600,
                        ),
                        "</g>",
                    ]
                )
    parts.extend(
        [
            '<defs><linearGradient id="scale">'
            f'<stop offset="0%" stop-color="{color(-limit, limit)}"/>'
            f'<stop offset="50%" stop-color="{color(0, limit)}"/>'
            f'<stop offset="100%" stop-color="{color(limit, limit)}"/>'
            "</linearGradient></defs>",
            '<rect x="315" y="341" width="298" height="12" rx="3" fill="url(#scale)" '
            'stroke="#d2dce8"/>',
            label(315, 370, f"−{limit:,.0f}", size=13, anchor="middle"),
            label(464, 370, "0", size=13, anchor="middle"),
            label(613, 370, f"+{limit:,.0f}", size=13, anchor="middle"),
            label(
                29,
                410,
                "Point estimates only. See the report for Welch-bound scenarios.",
                size=14,
            ),
            "</g>",
            "</svg>",
            "",
        ]
    )
    return "\n".join(parts)


def render_break_even(doc):
    rows = [
        (
            f"{LABEL[row['arm']]} · {row['margin']:.0%} margin",
            row["cost_per_customer_usd"],
            *row["welch_bound_costs_usd_per_customer"],
        )
        for row in doc["break_even"]
    ]
    return render_svg(
        "Break-even incremental email cost",
        "Hypothetical · Welch-based",
        "USD per targeted customer",
        rows,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "results",
        type=Path,
        nargs="?",
        default=Path("reports/business-impact-results.json"),
    )
    parser.add_argument("--output-dir", type=Path, default=Path("figures"))
    args = parser.parse_args()
    results = json.loads(args.results.read_text(encoding="utf-8"))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, figure in (
        ("contribution-sensitivity.svg", render_sensitivity(results)),
        ("break-even-email-cost.svg", render_break_even(results)),
    ):
        (args.output_dir / name).write_text(figure, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
