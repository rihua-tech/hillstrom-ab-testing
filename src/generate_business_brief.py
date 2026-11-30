"""Build the executive PDF from the committed Issue #5 aggregate results."""

import argparse
import json
from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen.canvas import Canvas

from src.business_impact_report import LABELS, usd, usd_range
from src.generate_business_figures import color

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "reports/business-impact-results.json"
OUTPUT = ROOT / "reports/business-decision-brief.pdf"
INK = HexColor("#172D44")
MUTED = HexColor("#40566B")
ACCENT = HexColor("#0D6570")
DIVIDER = HexColor("#D9E3EA")
EXPERIMENT = (
    "https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html"
)
REPOSITORY = "https://github.com/rihua-tech/hillstrom-ab-testing"


def text(page, x, y, value, size=10, *, bold=False, fill=INK, center=False):
    page.setFillColor(fill)
    page.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    draw = page.drawCentredString if center else page.drawString
    draw(x, y, value)


def section(page, y, label):
    page.setStrokeColor(DIVIDER)
    page.line(36, y + 14, 576, y + 14)
    text(page, 36, y - 3, label, 12, bold=True, fill=ACCENT)


def draw_heatmap(page, doc):
    assumptions = doc["economic_assumptions"]
    margins = assumptions["margins"]
    costs = assumptions["email_costs_usd"]
    grid = {
        (row["arm"], row["margin"], row["cost_per_customer_usd"]): row[
            "net_contribution_usd"
        ]
        for row in doc["contribution_scenarios"]
    }
    limit = max(abs(value) for value in grid.values()) or 1
    cell_width, cell_height = 62, 24

    for x, arm in ((36, "M"), (316, "W")):
        text(page, x, 350, f"{LABELS[arm]} email", 11, bold=True)
        text(page, x + 93, 350, "Email cost per customer", 9, fill=MUTED)
        text(page, x, 335, "Margin", 9, fill=MUTED)
        for column, cost in enumerate(costs):
            left = x + 55 + column * cell_width
            text(page, left + cell_width / 2, 335, usd(cost), 9, center=True)

        for index, margin in enumerate(margins):
            bottom = 308 - cell_height * index
            text(page, x, bottom + 8, f"{margin:.0%}", 9)
            for column, cost in enumerate(costs):
                left = x + 55 + column * cell_width
                value = grid[arm, margin, cost]
                page.setFillColor(HexColor(color(value, limit)))
                page.rect(
                    left, bottom, cell_width - 2, cell_height - 2, fill=1, stroke=0
                )
                text(
                    page,
                    left + (cell_width - 2) / 2,
                    bottom + 8,
                    usd(value),
                    9,
                    center=True,
                )

    text(
        page,
        36,
        242,
        "Blue = positive  /  Orange = negative  /  Shared scale",
        9,
        fill=MUTED,
    )


def build_brief(output, doc):
    output.parent.mkdir(parents=True, exist_ok=True)
    page = Canvas(str(output), pagesize=letter, invariant=1)
    page.setTitle("Hillstrom A/B/n Experiment | Business Decision Brief")
    page.setSubject("Historical email assignment effects and hypothetical contribution")
    page.setFillColor(INK)
    page.rect(0, 655, letter[0], 137, fill=1, stroke=0)
    text(page, 36, 754, "BUSINESS DECISION BRIEF", 10, bold=True, fill=white)
    text(page, 36, 718, "What did promotional email change?", 25, bold=True, fill=white)
    text(
        page,
        36,
        689,
        "Do promotional emails actually make more customers buy,",
        12,
        fill=white,
    )
    text(page, 36, 672, "and when is sending them worth the cost?", 12, fill=white)

    accepted = doc["accepted"]
    population = accepted["historical_total_randomized"]
    text(page, 36, 632, "Randomized design", 12, bold=True, fill=ACCENT)
    text(
        page,
        36,
        614,
        f"{population:,} customers in three arms. Each email was "
        "compared with no-email Control.",
    )
    text(page, 36, 599, "The primary outcome was purchase conversion within two weeks.")

    section(page, 571, "Incremental effects versus no-email Control")
    text(page, 36, 545, "Per strategy", 10, bold=True)
    text(page, 358, 545, "Mens", 10, bold=True, center=True)
    text(page, 498, 545, "Womens", 10, bold=True, center=True)
    text(page, 36, 524, "Confirmatory purchases per 1,000", 10, bold=True)
    text(page, 36, 509, "Individual 95% Newcombe CI", 9, fill=MUTED)
    text(page, 36, 485, "Exploratory revenue per assigned customer", 10, bold=True)
    text(page, 36, 470, "Individual 95% Welch CI", 9, fill=MUTED)
    for x, conversion, revenue in zip(
        (358, 498), doc["conversion_impact"], accepted["revenue"], strict=True
    ):
        low, high = conversion["newcombe_95_ci_per_1000"]
        text(
            page,
            x,
            524,
            f"{conversion['incremental_per_1000']:+.2f}",
            11,
            bold=True,
            center=True,
        )
        text(page, x, 509, f"[{low:.2f}, {high:.2f}]", 9, center=True)
        text(
            page,
            x,
            485,
            usd(revenue["incremental_usd_per_customer"], 4),
            11,
            bold=True,
            center=True,
        )
        text(page, x, 470, usd_range(revenue["welch_95_ci"], 4), 9, center=True)
    text(
        page,
        36,
        450,
        "Both conversion effects passed Holm correction. "
        "Revenue includes zero spenders.",
        9,
        fill=MUTED,
    )

    section(page, 428, "Hypothetical net contribution")
    assumptions = doc["economic_assumptions"]
    margin = assumptions["margins"][1]
    cost = assumptions["email_costs_usd"][1]
    target = assumptions["target_customers_per_strategy"]
    text(page, 36, 403, f"Point estimates in USD per {target:,} comparable customers.")
    text(
        page,
        36,
        384,
        f"At {margin:.0%} margin and {usd(cost)} cost per customer "
        "(modeled net and Welch-bound ranges):",
        9,
        fill=MUTED,
    )
    for x, arm in ((36, "M"), (316, "W")):
        row = next(
            r
            for r in doc["contribution_scenarios"]
            if (r["arm"], r["margin"], r["cost_per_customer_usd"])
            == (arm, margin, cost)
        )
        text(
            page,
            x,
            371,
            f"{LABELS[arm]} {usd(row['net_contribution_usd'])} "
            f"{usd_range(row['welch_bound_scenarios_usd'])}",
            9,
            bold=True,
        )
    draw_heatmap(page, doc)

    section(page, 207, "Recommendation")
    text(
        page,
        36,
        184,
        "Keep both strategies under consideration. Verify current "
        "contribution margins and costs,",
    )
    text(
        page,
        36,
        169,
        "including fixed costs. Before rollout, confirm the economics "
        "in a prospective randomized",
    )
    text(page, 36, 154, "test with a no-email holdout.")

    section(page, 125, "Limitations")
    text(page, 36, 103, "Today's audience, creative and deliverability may differ.", 9)
    text(
        page,
        36,
        89,
        "Ranges reflect historical sampling uncertainty. Future effects "
        "and input costs may vary.",
        9,
    )
    text(
        page,
        36,
        75,
        "The grid excludes fixed costs. Each strategy was tested "
        "against Control separately.",
        9,
    )
    text(
        page,
        36,
        61,
        "Contribution is modeled. Actual profit and ROI were not measured.",
        9,
    )
    citation = (
        "Data: Kevin Hillstrom, MineThatData E-Mail Analytics and Data Mining "
        "Challenge (2008)."
    )
    text(page, 36, 46, citation, 9, fill=ACCENT)
    page.linkURL(EXPERIMENT, (36, 43, 418, 56), relative=0)
    text(page, 36, 32, REPOSITORY, 9, fill=ACCENT)
    link_right = 36 + page.stringWidth(REPOSITORY, "Helvetica", 9)
    page.linkURL(REPOSITORY, (36, 29, link_right, 41), relative=0)
    page.showPage()
    page.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    build_brief(args.output, json.loads(RESULTS.read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
