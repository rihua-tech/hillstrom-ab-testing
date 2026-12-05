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
FRAME = HexColor("#9AA9B6")
POS = ((235, 243, 250), (55, 116, 172))  # light to dark blue
NEG = ((251, 236, 228), (201, 102, 52))  # light to dark orange

PAGE_W, PAGE_H = letter
INSET = 14
LEFT, RIGHT = 38, PAGE_W - 38
ARMS = {"M": "Men's email", "W": "Women's email"}


# ---------------------------------------------------------------- formatting
def money(value, digits=2):
    sign = "−" if value < 0 else ""
    return f"{sign}${abs(value):,.{digits}f}"


def pct(value):
    return f"{value:.0%}"


# ---------------------------------------------------------------- drawing
def text(page, x, y, value, size=10, *, bold=False, fill=INK, align="left"):
    page.setFillColor(fill)
    page.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    if align == "center":
        page.drawCentredString(x, y, value)
    elif align == "right":
        page.drawRightString(x, y, value)
    else:
        page.drawString(x, y, value)


def wrapped(page, x, y, value, size, width, *, bold=False, fill=INK, leading=None):
    """Draw ``value`` word-wrapped to ``width``; return the baseline below it."""
    font = "Helvetica-Bold" if bold else "Helvetica"
    leading = leading or size * 1.32
    line = ""
    for word in value.split():
        trial = f"{line} {word}".strip()
        if line and page.stringWidth(trial, font, size) > width:
            text(page, x, y, line, size, bold=bold, fill=fill)
            y -= leading
            line = word
        else:
            line = trial
    text(page, x, y, line, size, bold=bold, fill=fill)
    return y - leading


def heading(page, y, label):
    text(page, LEFT, y, label.upper(), 10.5, bold=True, fill=ACCENT)
    page.setStrokeColor(RULE)
    page.setLineWidth(0.9)
    page.line(LEFT, y - 7, RIGHT, y - 7)


def tag(page, x, y, label, fill):
    width = page.stringWidth(label, "Helvetica-Bold", 7.5) + 10
    page.setFillColor(fill)
    page.roundRect(x, y - 3, width, 12, 3, stroke=0, fill=1)
    text(page, x + 5, y, label, 7.5, bold=True, fill=white)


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


def is_(value, target):
    return abs(value - target) < 1e-12


# ---------------------------------------------------------------- page parts
def frame(page):
    """A visible page edge, so the brief reads as a page on white viewers."""
    page.setStrokeColor(FRAME)
    page.setLineWidth(1)
    page.rect(INSET, INSET, PAGE_W - 2 * INSET, PAGE_H - 2 * INSET, stroke=1, fill=0)


def header(page, doc):
    top, band = PAGE_H - INSET, 112
    page.setFillColor(NAVY)
    page.rect(INSET, top - band, PAGE_W - 2 * INSET, band, stroke=0, fill=1)
    text(
        page,
        LEFT,
        top - 26,
        "BUSINESS DECISION BRIEF  ·  HILLSTROM EMAIL EXPERIMENT",
        8.5,
        bold=True,
        fill=HexColor("#9FC3D6"),
    )
    text(page, LEFT, top - 50, "Both promotional emails increased purchases.", 19,
         bold=True, fill=white)
    text(page, LEFT, top - 72, "Whether they pay off depends on email cost and margin.",
         19, bold=True, fill=HexColor("#BFD9E6"))
    n = doc["accepted"]["historical_total_randomized"]
    text(
        page,
        LEFT,
        top - 95,
        f"Randomized experiment: {n:,} customers, three arms (men's email, "
        "women's email, no email), two-week purchase window.",
        10,
        fill=HexColor("#DCE8EF"),
    )
    return top - band


def evidence(page, y, per1000, revenue):
    heading(page, y, "What the experiment showed (each email vs. no email)")
    y -= 26
    col_m, col_w = 402, 512
    text(page, col_m, y, ARMS["M"], 10, bold=True, fill=MUTED, align="center")
    text(page, col_w, y, ARMS["W"], 10, bold=True, fill=MUTED, align="center")

    conv_cells = []
    for arm in ARMS:
        low, high = per1000[arm]["newcombe_95_ci_per_1000"]
        conv_cells.append(
            (f"+{per1000[arm]['incremental_per_1000']:.2f}", f"{low:.2f} to {high:.2f}")
        )
    rev_cells = []
    for arm in ARMS:
        n = revenue[arm]["target_customers"]
        low, high = (v / n for v in revenue[arm]["welch_95_ci_usd"])
        point = money(revenue[arm]["incremental_usd"] / n)
        rev_cells.append((point, f"{money(low)} to {money(high)}"))

    for label, sub, cells, badge, color in (
        (
            "Incremental purchases per 1,000 customers",
            ["Individual 95% Newcombe CI;", "Holm-adjusted test across both emails"],
            conv_cells,
            "PRIMARY",
            ACCENT,
        ),
        (
            "Incremental revenue per assigned customer",
            ["Individual 95% Welch CI;", "includes customers who spent $0"],
            rev_cells,
            "EXPLORATORY",
            MUTED,
        ),
    ):
        y -= 31
        page.setFillColor(PANEL)
        page.roundRect(LEFT, y - 30, RIGHT - LEFT, 46, 4, stroke=0, fill=1)
        text(page, LEFT + 10, y, label, 11, bold=True)
        tag(page, LEFT + 14 + page.stringWidth(label, "Helvetica-Bold", 11), y + 0.5,
            badge, color)
        text(page, LEFT + 10, y - 14, " ".join(sub), 8.8, fill=MUTED)
        for x, (value, ci) in zip((col_m, col_w), cells, strict=True):
            text(page, x, y - 2, value, 17, bold=True, align="center")
            text(page, x, y - 17, ci, 9, fill=MUTED, align="center")
        y -= 18
    return y - 34


def economics(page, y, doc):
    heading(page, y, "When does sending pay off? Contribution per 10,000 customers")
    y = wrapped(
        page,
        LEFT,
        y - 22,
        "Contribution = N × (margin × revenue gain - email cost), per customer, "
        "N = 10,000. Assumed margins and costs; excludes fixed costs.",
        9,
        RIGHT - LEFT,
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
    cell_w, cell_h, label_w = 68, 24, 40

    y -= 10
    for x0, arm in ((LEFT, "M"), (316, "W")):
        text(page, x0, y, ARMS[arm], 11, bold=True)
        text(page, x0 + label_w + 1.5 * cell_w, y - 15, "Email cost per customer", 8.5,
             fill=MUTED, align="center")
        text(page, x0, y - 28, "Margin", 8.5, fill=MUTED)
        for c, cost in enumerate(costs):
            text(page, x0 + label_w + c * cell_w + cell_w / 2, y - 28, money(cost), 9.5,
                 bold=True, align="center")
        for m, margin in enumerate(margins):
            top = y - 34 - m * (cell_h + 2)
            text(page, x0, top - 16, pct(margin), 10, bold=True)
            for c, cost in enumerate(costs):
                row = grid[(arm, margin, cost)]
                value = row["net_contribution_usd"]
                fill, t = shade(value, limit)
                left = x0 + label_w + c * cell_w
                page.setFillColor(fill)
                page.rect(left, top - cell_h, cell_w - 2, cell_h, stroke=0, fill=1)
                uncertain = row["category"] == "uncertain_including_break_even"
                label = money(value, 0) + ("*" if uncertain else "")
                if is_(margin, 0.4) and is_(cost, 0.05):
                    page.setStrokeColor(NAVY)
                    page.setLineWidth(1.6)
                    page.rect(left, top - cell_h, cell_w - 2, cell_h, stroke=1, fill=0)
                text(page, left + (cell_w - 2) / 2, top - 16, label, 10,
                     bold=not uncertain, fill=white if t > 0.6 else INK, align="center")
        be = "   ".join(f"{pct(m)}: {money(breakeven[(arm, m)])}" for m in margins)
        text(page, x0, y - 34 - 3 * (cell_h + 2) - 12, f"Break-even cost   {be}", 8.8,
             fill=MUTED)
    y = y - 34 - 3 * (cell_h + 2) - 28
    y = wrapped(
        page,
        LEFT,
        y,
        "Blue = gain, orange = loss (point estimates, shared scale).  * The individual "
        "Welch-based range includes zero, so the sign is uncertain.",
        8.8,
        RIGHT - LEFT,
        fill=MUTED,
    )

    mid = {
        r["arm"]: r
        for r in doc["contribution_scenarios"]
        if is_(r["margin"], 0.4) and is_(r["cost_per_customer_usd"], 0.05)
    }
    be40 = {arm: breakeven[(arm, 0.4)] for arm in ARMS}
    lines = [
        f"Break-even email cost at 40% margin: {money(be40['M'])} / {money(be40['W'])} "
        "per customer (men's / women's), before fixed costs.",
    ]
    example = [
        f"{ARMS[arm]} {money(mid[arm]['net_contribution_usd'], 0)} (range "
        f"{money(mid[arm]['welch_bound_scenarios_usd'][0], 0)} to "
        f"{money(mid[arm]['welch_bound_scenarios_usd'][1], 0)})"
        for arm in ARMS
    ]
    lead = "Outlined example, 40% margin and $0.05 cost:  "
    lines += [lead + example[0] + ";", example[1]]
    box_top = y + 6
    page.setFillColor(HexColor("#E8F2F3"))
    page.roundRect(LEFT, box_top - 56, RIGHT - LEFT, 54, 4, stroke=0, fill=1)
    page.setFillColor(ACCENT)
    page.rect(LEFT, box_top - 56, 3, 54, stroke=0, fill=1)
    indent = page.stringWidth(lead, "Helvetica-Bold", 9.5)
    for k, line in enumerate(lines):
        x = LEFT + 12 + (indent if k == 2 else 0)
        text(page, x, box_top - 16 - k * 15, line, 9.5, bold=True, fill=INK)
    return box_top - 56 - 24


def recommendation(page, y):
    heading(page, y, "Recommendation")
    y -= 23
    steps = [
        "Keep both emails under consideration; "
        "they were not compared directly with each other.",
        "Confirm today's contribution margin, per-email cost and fixed campaign costs.",
        "Roll out as a new randomized test with a no-email holdout "
        "before full deployment.",
    ]
    for number, step in enumerate(steps, 1):
        page.setFillColor(ACCENT)
        page.circle(LEFT + 7, y + 3.5, 7, stroke=0, fill=1)
        text(page, LEFT + 7, y + 0.5, str(number), 8.5, bold=True, fill=white,
             align="center")
        text(page, LEFT + 22, y, step, 10.5)
        y -= 18
    return y - 14


def limits_and_footer(page, y):
    heading(page, y, "Limitations")
    y -= 23
    for line in (
        "Historical 2008 experiment: today's customers, creative and "
        "deliverability may differ.",
        "Revenue is customer spending, not profit; "
        "actual margins, costs, profit and ROI were not measured.",
        "Unsubscribes and other guardrail metrics are not available in the dataset. "
        "Intervals reflect sampling uncertainty only.",
    ):
        text(page, LEFT, y, "•  " + line, 9.5, fill=INK)
        y -= 14

    page.setStrokeColor(RULE)
    page.line(LEFT, 60, RIGHT, 60)
    text(
        page,
        LEFT,
        46,
        "Methods: intention-to-treat; two-proportion score tests with Newcombe "
        "intervals and Holm correction; Welch intervals for revenue.",
        8,
        fill=MUTED,
    )
    data = "Data: Kevin Hillstrom, MineThatData E-Mail Analytics Challenge (2008)."
    text(page, LEFT, 31, data, 8, fill=MUTED)
    data_width = page.stringWidth(data, "Helvetica", 8)
    page.linkURL(DATA_URL, (LEFT, 27, LEFT + data_width, 39))
    repo = f"Code and full analysis: {REPO_URL}"
    text(page, RIGHT, 31, repo, 8, bold=True, fill=ACCENT, align="right")
    width = page.stringWidth(repo, "Helvetica-Bold", 8)
    page.linkURL(REPO_URL, (RIGHT - width, 27, RIGHT, 39))


# ---------------------------------------------------------------- entry point
def build(results=RESULTS, output=OUTPUT):
    doc, _, per1000, revenue = load(results)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    page = Canvas(str(output), pagesize=letter, invariant=1)
    page.setTitle("Business Decision Brief: Hillstrom Email Experiment")
    page.setAuthor("Rihua Van Steenburgh")
    frame(page)
    y = header(page, doc) - 26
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
