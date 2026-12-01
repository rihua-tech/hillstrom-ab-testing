"""Build the one-page executive PDF from the accepted Issue #5 aggregate results.

Every displayed number is read from ``reports/business-impact-results.json``
and only rounded for display. No inference is recalculated here.
"""

import argparse
import json
from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "reports/business-impact-results.json"
OUTPUT = ROOT / "reports/business-decision-brief.pdf"
REPO_URL = "https://github.com/rihua-tech/hillstrom-ab-testing"
DATA_URL = (
    "https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html"
)

NAVY = HexColor("#16293D")
INK = HexColor("#1F2D3A")
MUTED = HexColor("#5A6B7B")
ACCENT = HexColor("#0E6B74")
RULE = HexColor("#D8E1E8")
PANEL = HexColor("#F3F7F9")
POS = ((235, 243, 250), (55, 116, 172))  # light to dark blue
NEG = ((251, 236, 228), (201, 102, 52))  # light to dark orange

PAGE_W, PAGE_H = letter
LEFT, RIGHT = 40, PAGE_W - 40
ARMS = {"M": "Men's email", "W": "Women's email"}


# ---------------------------------------------------------------- formatting
def money(value, digits=2):
    sign = "−" if value < 0 else ""
    return f"{sign}${abs(value):,.{digits}f}"


def pct(value):
    return f"{value:.0%}"


# ---------------------------------------------------------------- drawing
def text(page, x, y, value, size=9.5, *, bold=False, fill=INK, align="left"):
    page.setFillColor(fill)
    page.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    if align == "center":
        page.drawCentredString(x, y, value)
    elif align == "right":
        page.drawRightString(x, y, value)
    else:
        page.drawString(x, y, value)


def heading(page, y, label):
    text(page, LEFT, y, label.upper(), 9, bold=True, fill=ACCENT)
    page.setStrokeColor(RULE)
    page.setLineWidth(0.8)
    page.line(LEFT, y - 6, RIGHT, y - 6)


def tag(page, x, y, label, fill):
    width = page.stringWidth(label, "Helvetica-Bold", 6.5) + 8
    page.setFillColor(fill)
    page.roundRect(x, y - 2.5, width, 10, 2.5, stroke=0, fill=1)
    text(page, x + 4, y, label, 6.5, bold=True, fill=white)


def shade(value, limit):
    low, high = POS if value >= 0 else NEG
    t = 0.15 + 0.85 * min(abs(value) / limit, 1.0)
    rgb = [round(a + (b - a) * t) / 255 for a, b in zip(low, high, strict=True)]
    return HexColor("#" + "".join(f"{round(c * 255):02x}" for c in rgb)), t


# ---------------------------------------------------------------- data access
def load(path):
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    conv = {row["arm"]: row for row in doc["accepted"]["conversion"]}
    per1000 = {row["arm"]: row for row in doc["conversion_impact"]}
    revenue = {row["arm"]: row for row in doc["revenue_impact"]}
    for arm in ARMS:
        if not conv[arm]["reject"]:
            raise ValueError(f"{arm}: primary Holm decision is not positive")
    return doc, conv, per1000, revenue


# ---------------------------------------------------------------- page parts
def header(page, doc):
    band = 132
    page.setFillColor(NAVY)
    page.rect(0, PAGE_H - band, PAGE_W, band, stroke=0, fill=1)
    text(
        page,
        LEFT,
        PAGE_H - 34,
        "BUSINESS DECISION BRIEF  ·  HILLSTROM EMAIL EXPERIMENT",
        7.5,
        bold=True,
        fill=HexColor("#9FC3D6"),
    )
    text(
        page,
        LEFT,
        PAGE_H - 62,
        "Both promotional emails increased purchases.",
        20,
        bold=True,
        fill=white,
    )
    text(
        page,
        LEFT,
        PAGE_H - 86,
        "Whether they pay off depends on email cost and margin.",
        20,
        bold=True,
        fill=HexColor("#BFD9E6"),
    )
    n = doc["accepted"]["historical_total_randomized"]
    text(
        page,
        LEFT,
        PAGE_H - 112,
        f"Randomized experiment: {n:,} customers, three arms (men's email, "
        "women's email, no email), two-week purchase window.",
        9,
        fill=HexColor("#DCE8EF"),
    )


def kpis(page, per1000, doc):
    top = PAGE_H - 150
    height, gap = 66, 12
    width = (RIGHT - LEFT - 2 * gap) / 3
    breakeven = {
        row["arm"]: row["cost_per_customer_usd"]
        for row in doc["break_even"]
        if abs(row["margin"] - 0.4) < 1e-12
    }
    cards = [
        (
            ARMS["M"],
            f"+{per1000['M']['incremental_per_1000']:.2f}",
            "incremental purchases per 1,000 customers",
            "Individual 95% CI {:.2f} to {:.2f}".format(
                *per1000["M"]["newcombe_95_ci_per_1000"]
            ),
        ),
        (
            ARMS["W"],
            f"+{per1000['W']['incremental_per_1000']:.2f}",
            "incremental purchases per 1,000 customers",
            "Individual 95% CI {:.2f} to {:.2f}".format(
                *per1000["W"]["newcombe_95_ci_per_1000"]
            ),
        ),
        (
            "Break-even email cost",
            f"{money(breakeven['M'])} / {money(breakeven['W'])}",
            "per customer, men's / women's email",
            "at an assumed 40% margin, before fixed costs",
        ),
    ]
    for index, (label, big, unit, note) in enumerate(cards):
        x = LEFT + index * (width + gap)
        page.setFillColor(PANEL)
        page.roundRect(x, top - height, width, height, 5, stroke=0, fill=1)
        page.setFillColor(ACCENT)
        page.rect(x, top - height, 3, height, stroke=0, fill=1)
        text(page, x + 12, top - 15, label, 8, bold=True, fill=MUTED)
        text(page, x + 12, top - 36, big, 17 if index < 2 else 15, bold=True)
        text(page, x + 12, top - 49, unit, 7.5, fill=INK)
        text(page, x + 12, top - 59, note, 7, fill=MUTED)
    return top - height


def evidence(page, y, per1000, revenue):
    heading(page, y, "What the experiment showed (each email vs. no email)")
    y -= 24
    col_m, col_w = 380, 500
    text(page, col_m, y, ARMS["M"], 8.5, bold=True, align="center")
    text(page, col_w, y, ARMS["W"], 8.5, bold=True, align="center")

    rows = []
    for arm in ARMS:
        low, high = per1000[arm]["newcombe_95_ci_per_1000"]
        rows.append(
            (f"+{per1000[arm]['incremental_per_1000']:.2f}", f"{low:.2f} to {high:.2f}")
        )
    conv_cells = rows
    rows = []
    for arm in ARMS:
        n = revenue[arm]["target_customers"]
        low, high = (v / n for v in revenue[arm]["welch_95_ci_usd"])
        rows.append(
            (
                money(revenue[arm]["incremental_usd"] / n),
                f"{money(low)} to {money(high)}",
            )
        )
    rev_cells = rows

    for label, sub, cells, badge, color in (
        (
            "Incremental purchases per 1,000 customers",
            "Individual 95% Newcombe CI; Holm-adjusted test across both emails",
            conv_cells,
            "PRIMARY",
            ACCENT,
        ),
        (
            "Incremental revenue per assigned customer",
            "Individual 95% Welch CI; includes customers who spent $0",
            rev_cells,
            "EXPLORATORY",
            MUTED,
        ),
    ):
        y -= 26
        text(page, LEFT, y, label, 9.5, bold=True)
        tag(
            page,
            LEFT + page.stringWidth(label, "Helvetica-Bold", 9.5) + 6,
            y + 0.5,
            badge,
            color,
        )
        text(page, LEFT, y - 11, sub, 7.5, fill=MUTED)
        for x, (value, ci) in zip((col_m, col_w), cells, strict=True):
            text(page, x, y, value, 11, bold=True, align="center")
            text(page, x, y - 11, ci, 7.5, fill=MUTED, align="center")
        y -= 8
    return y - 34


def economics(page, y, doc):
    heading(
        page,
        y,
        "When does sending pay off? Hypothetical contribution per 10,000 customers",
    )
    y -= 18
    text(
        page,
        LEFT,
        y,
        "Contribution = N × (margin × revenue gain - email cost), both per customer, "
        "N = 10,000. Margins and costs are assumed; fixed costs excluded.",
        7.8,
        fill=MUTED,
    )
    margins = doc["economic_assumptions"]["margins"]
    costs = doc["economic_assumptions"]["email_costs_usd"]
    grid = {
        (r["arm"], r["margin"], r["cost_per_customer_usd"]): r
        for r in doc["contribution_scenarios"]
    }
    limit = max(abs(r["net_contribution_usd"]) for r in grid.values())
    breakeven = {
        (r["arm"], r["margin"]): r["cost_per_customer_usd"] for r in doc["break_even"]
    }
    cell_w, cell_h, label_w = 62, 24, 40

    y -= 22
    for x0, arm in ((LEFT, "M"), (316, "W")):
        text(page, x0, y, ARMS[arm], 9.5, bold=True)
        text(
            page,
            x0 + label_w + 1.5 * cell_w,
            y - 13,
            "Email cost per customer",
            7,
            fill=MUTED,
            align="center",
        )
        text(page, x0, y - 24, "Margin", 7, fill=MUTED)
        for c, cost in enumerate(costs):
            text(
                page,
                x0 + label_w + c * cell_w + cell_w / 2,
                y - 24,
                money(cost),
                7.5,
                bold=True,
                align="center",
            )
        for m, margin in enumerate(margins):
            top = y - 30 - m * (cell_h + 2)
            text(page, x0, top - 14, pct(margin), 8, bold=True)
            for c, cost in enumerate(costs):
                row = grid[(arm, margin, cost)]
                value = row["net_contribution_usd"]
                fill, t = shade(value, limit)
                left = x0 + label_w + c * cell_w
                page.setFillColor(fill)
                page.rect(left, top - cell_h, cell_w - 2, cell_h, stroke=0, fill=1)
                uncertain = row["category"] == "uncertain_including_break_even"
                label = money(value, 0) + ("*" if uncertain else "")
                if abs(margin - 0.4) < 1e-12 and abs(cost - 0.05) < 1e-12:
                    page.setStrokeColor(NAVY)
                    page.setLineWidth(1.4)
                    page.rect(left, top - cell_h, cell_w - 2, cell_h, stroke=1, fill=0)
                text(
                    page,
                    left + (cell_w - 2) / 2,
                    top - 14,
                    label,
                    8,
                    bold=not uncertain,
                    fill=white if t > 0.6 else INK,
                    align="center",
                )
        be = "  ".join(f"{pct(m)}: {money(breakeven[(arm, m)])}" for m in margins)
        text(
            page,
            x0,
            y - 30 - 3 * (cell_h + 2) - 10,
            f"Break-even cost  {be}",
            7,
            fill=MUTED,
        )
    bottom = y - 30 - 3 * (cell_h + 2) - 26
    text(
        page,
        LEFT,
        bottom,
        "Blue = gain, orange = loss (point estimates, shared scale).  * The individual "
        "Welch-based range includes zero, so the sign is uncertain.",
        7,
        fill=MUTED,
    )
    mid = {
        r["arm"]: r
        for r in doc["contribution_scenarios"]
        if abs(r["margin"] - 0.4) < 1e-12
        and abs(r["cost_per_customer_usd"] - 0.05) < 1e-12
    }
    parts = []
    for arm in ARMS:
        low, high = mid[arm]["welch_bound_scenarios_usd"]
        parts.append(
            f"{ARMS[arm]} {money(mid[arm]['net_contribution_usd'], 0)} "
            f"(range {money(low, 0)} to {money(high, 0)})"
        )
    text(
        page,
        LEFT,
        bottom - 12,
        "Outlined example, 40% margin and $0.05 cost:  " + ";  ".join(parts),
        7.5,
        bold=True,
        fill=INK,
    )
    return bottom - 40


def recommendation(page, y):
    heading(page, y, "Recommendation")
    y -= 22
    steps = [
        "Keep both emails under consideration; "
        "they were not compared directly with each other.",
        "Confirm today's contribution margin, per-email cost and fixed campaign costs.",
        "Roll out as a new randomized test with a no-email holdout "
        "before full deployment.",
    ]
    for number, step in enumerate(steps, 1):
        page.setFillColor(ACCENT)
        page.circle(LEFT + 6, y + 3, 6, stroke=0, fill=1)
        text(
            page,
            LEFT + 6,
            y + 0.5,
            str(number),
            7.5,
            bold=True,
            fill=white,
            align="center",
        )
        text(page, LEFT + 18, y, step, 9)
        y -= 18
    return y - 22


def limits_and_footer(page, y):
    heading(page, y, "Limitations")
    y -= 18
    for line in (
        "Historical 2008 experiment: today's customers, creative and "
        "deliverability may differ.",
        "Revenue is customer spending, not profit; "
        "actual margins, costs, profit and ROI were not measured.",
        "Unsubscribes and other guardrail metrics are not available in the dataset. "
        "Intervals reflect sampling uncertainty only.",
    ):
        text(page, LEFT, y, "•  " + line, 8.5, fill=INK)
        y -= 13

    page.setStrokeColor(RULE)
    page.line(LEFT, 52, RIGHT, 52)
    text(
        page,
        LEFT,
        40,
        "Methods: intention-to-treat; two-proportion score tests with Newcombe "
        "intervals and Holm correction; Welch intervals for revenue.",
        6.8,
        fill=MUTED,
    )
    data = "Data: Kevin Hillstrom, MineThatData E-Mail Analytics Challenge (2008)."
    text(page, LEFT, 29, data, 6.8, fill=MUTED)
    page.linkURL(
        DATA_URL, (LEFT, 26, LEFT + page.stringWidth(data, "Helvetica", 6.8), 36)
    )
    repo = f"Code and full analysis: {REPO_URL}"
    text(page, RIGHT, 29, repo, 6.8, bold=True, fill=ACCENT, align="right")
    width = page.stringWidth(repo, "Helvetica-Bold", 6.8)
    page.linkURL(REPO_URL, (RIGHT - width, 26, RIGHT, 36))


# ---------------------------------------------------------------- entry point
def build(results=RESULTS, output=OUTPUT):
    doc, _, per1000, revenue = load(results)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    page = Canvas(str(output), pagesize=letter, invariant=1)
    page.setTitle("Business Decision Brief: Hillstrom Email Experiment")
    page.setAuthor("Rihua Van Steenburgh")
    header(page, doc)
    y = kpis(page, per1000, doc) - 32
    y = evidence(page, y, per1000, revenue)
    y = economics(page, y, doc)
    y = recommendation(page, y)
    limits_and_footer(page, y)
    page.showPage()
    page.save()
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", default=RESULTS)
    parser.add_argument("--output", default=OUTPUT)
    args = parser.parse_args(argv)
    print(build(args.results, args.output))


if __name__ == "__main__":
    main()
