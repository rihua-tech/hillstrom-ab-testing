"""Build the one-page executive PDF from accepted aggregate results.

Every displayed number is read from ``reports/business-impact-results.json``
and ``reports/primary-inference-results.json`` and only rounded for display.
No inference is recalculated here.
"""

import argparse
import json
from pathlib import Path
from shutil import copyfile

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "reports/business-impact-results.json"
PRIMARY = ROOT / "reports/primary-inference-results.json"
OUTPUT = ROOT / "reports/business-decision-brief.pdf"
ROOT_COPY = ROOT / OUTPUT.name
REPO_URL = "https://github.com/rihua-tech/hillstrom-ab-testing"
DATA_URL = (
    "https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html"
)

# Dark, high-contrast palette: body text is never lighter than SECONDARY.
NAVY = HexColor("#14273B")
INK = HexColor("#111827")
SECONDARY = HexColor("#374151")
TEAL = HexColor("#0B6B66")
BLUE = HexColor("#1F5C99")
FRAME = HexColor("#8A99A8")
RULE = HexColor("#CBD5DF")
TEAL_BG = HexColor("#E6F2F1")
BLUE_BG = HexColor("#E7EEF7")
GREY_BG = HexColor("#EEF2F5")
AMBER_BG = HexColor("#FBF0D9")
AMBER = HexColor("#7A4A00")

PAGE_W, PAGE_H = letter
INSET = 14
LEFT, RIGHT = 40, PAGE_W - 40
ARMS = {"M": "Men's email", "W": "Women's email"}
MID_MARGIN, MID_COST = 0.4, 0.05


# ---------------------------------------------------------------- formatting
def money(value, digits=2):
    sign = "−" if value < 0 else ""
    return f"{sign}${abs(value):,.{digits}f}"


def is_(value, target):
    return abs(value - target) < 1e-12


# ---------------------------------------------------------------- drawing
def text(page, x, y, value, size=10.5, *, bold=False, fill=INK, align="left"):
    page.setFillColor(fill)
    page.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    if align == "center":
        page.drawCentredString(x, y, value)
    elif align == "right":
        page.drawRightString(x, y, value)
    else:
        page.drawString(x, y, value)


def wrapped(page, x, y, value, size, width, *, bold=False, fill=INK, leading=None):
    """Draw ``value`` word-wrapped to ``width``; return the next baseline."""
    font = "Helvetica-Bold" if bold else "Helvetica"
    leading = leading or size * 1.3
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


def section(page, y, label):
    text(page, LEFT, y, label, 15, bold=True, fill=NAVY)
    return y - 17


def panel(page, x, y_top, width, height, fill, accent=None):
    page.setFillColor(fill)
    page.roundRect(x, y_top - height, width, height, 5, stroke=0, fill=1)
    if accent is not None:
        page.setFillColor(accent)
        page.rect(x, y_top - 4, width, 4, stroke=0, fill=1)


# ---------------------------------------------------------------- data access
def load(results=RESULTS, primary=PRIMARY):
    doc = json.loads(Path(results).read_text(encoding="utf-8"))
    arms = json.loads(Path(primary).read_text(encoding="utf-8"))["arms"]
    conv = {row["arm"]: row for row in doc["accepted"]["conversion"]}
    for arm in ARMS:
        if not conv[arm]["reject"]:
            raise ValueError(f"{arm}: primary Holm decision is not positive")
    return {
        "n": doc["accepted"]["historical_total_randomized"],
        "rate": {row["arm"]: row["conversion_rate"] for row in arms},
        "per1000": {row["arm"]: row for row in doc["conversion_impact"]},
        "revenue": {row["arm"]: row for row in doc["accepted"]["revenue"]},
        "mid": {
            row["arm"]: row
            for row in doc["contribution_scenarios"]
            if is_(row["margin"], MID_MARGIN)
            and is_(row["cost_per_customer_usd"], MID_COST)
        },
        "break_even": {
            row["arm"]: row["cost_per_customer_usd"]
            for row in doc["break_even"]
            if is_(row["margin"], MID_MARGIN)
        },
        "scenarios": doc["contribution_scenarios"],
        "customers": doc["economic_assumptions"]["target_customers_per_strategy"],
    }


# ---------------------------------------------------------------- page parts
def frame(page):
    """A visible page edge, so the brief reads as a page in white viewers."""
    page.setStrokeColor(FRAME)
    page.setLineWidth(1)
    page.rect(INSET, INSET, PAGE_W - 2 * INSET, PAGE_H - 2 * INSET, stroke=1, fill=0)


def header(page, data):
    top, band = PAGE_H - INSET, 118
    page.setFillColor(NAVY)
    page.rect(INSET, top - band, PAGE_W - 2 * INSET, band, stroke=0, fill=1)
    text(page, LEFT, top - 32, "Marketing Campaign A/B/n Testing", 23, bold=True,
         fill=white)
    text(page, LEFT, top - 51, "Hillstrom Email Experiment  |  Causal Impact Brief",
         12.5, bold=True, fill=HexColor("#D6E4EF"))
    text(page, LEFT, top - 78, "Both emails increased purchase conversion.", 17,
         bold=True, fill=white)
    text(page, LEFT, top - 98, "Profitability depends on email cost and margin.",
         13, fill=HexColor("#E3ECF3"))

    y = top - band - 14
    panel(page, LEFT, y, RIGHT - LEFT, 40, AMBER_BG)
    text(
        page,
        LEFT + 14,
        y - 16,
        f"Historical 2008 randomized experiment  |  {data['n']:,} customers  |  "
        "3 arms  |  2 weeks",
        10.5,
        bold=True,
        fill=AMBER,
    )
    text(page, LEFT + 14, y - 31,
         "Not evidence of current campaign profitability; validate before rollout.",
         10, fill=AMBER)
    return y - 40 - 20


def experiment(page, y, data):
    y = section(page, y, "1. What did the experiment show?")
    text(page, LEFT, y - 2,
         f"No-email control conversion: {data['rate']['Control']:.2%}. "
         "Each email is compared with control.", 10.5, fill=SECONDARY)
    top = y - 16
    gap = 16
    width = (RIGHT - LEFT - gap) / 2
    height = 112
    for index, (arm, accent, tint) in enumerate(
        (("M", TEAL, TEAL_BG), ("W", BLUE, BLUE_BG))
    ):
        x = LEFT + index * (width + gap)
        per1000 = data["per1000"][arm]
        low, high = per1000["newcombe_95_ci_per_1000"]
        revenue = data["revenue"][arm]
        r_low, r_high = revenue["welch_95_ci"]
        panel(page, x, top, width, height, tint, accent)
        text(page, x + 14, top - 22, ARMS[arm], 13, bold=True, fill=NAVY)
        text(page, x + 14, top - 50, f"+{per1000['incremental_per_1000']:.2f}", 27,
             bold=True, fill=accent)
        text(page, x + 96, top - 42, "additional buyers", 10.5, bold=True)
        text(page, x + 96, top - 54, "per 1,000 assigned customers", 10.5)
        text(page, x + 14, top - 68,
             f"95% CI {low:.2f} to {high:.2f}  |  conversion {data['rate'][arm]:.2%}",
             9.5, fill=SECONDARY)
        page.setStrokeColor(RULE)
        page.setLineWidth(0.8)
        page.line(x + 14, top - 77, x + width - 14, top - 77)
        text(page, x + 14, top - 93,
             f"+{money(revenue['incremental_usd_per_customer'])}", 15, bold=True)
        text(page, x + 70, top - 93, "revenue gain per assigned customer", 10)
        text(page, x + 14, top - 105,
             f"Exploratory 95% CI {money(r_low)} to {money(r_high)}", 9.5,
             fill=SECONDARY)
    y = top - height - 17
    return wrapped(
        page,
        LEFT,
        y,
        "Both conversion effects passed Holm-adjusted tests. Revenue is exploratory "
        "and includes $0 spenders.",
        10.5,
        RIGHT - LEFT,
    ) - 10


def economics(page, y, data):
    y = section(page, y, "2. When could sending pay off?")
    text(page, LEFT, y - 2,
         f"Illustrative contribution per {data['customers']:,} assigned customers "
         f"at {MID_MARGIN:.0%} margin and {money(MID_COST)} email cost per customer",
         10.5, fill=SECONDARY)
    y -= 14
    col_contrib, col_be = 400, RIGHT - 12
    page.setFillColor(GREY_BG)
    page.rect(LEFT, y - 22, RIGHT - LEFT, 22, stroke=0, fill=1)
    text(page, LEFT + 12, y - 15, "Email strategy", 10.5, bold=True)
    text(page, col_contrib, y - 15, "Net contribution*", 10.5, bold=True,
         align="right")
    text(page, col_be, y - 15, "Break-even cost†", 10.5, bold=True, align="right")
    y -= 22
    for arm in ARMS:
        row = data["mid"][arm]
        low, high = row["welch_bound_scenarios_usd"]
        text(page, LEFT + 12, y - 18, ARMS[arm], 11.5, bold=True)
        text(page, col_contrib, y - 18, money(row["net_contribution_usd"], 0), 13,
             bold=True, fill=TEAL, align="right")
        text(page, col_contrib, y - 31, f"Range {money(low, 0)} to {money(high, 0)}",
             9.5, fill=SECONDARY, align="right")
        text(page, col_be, y - 18, money(data["break_even"][arm]), 13, bold=True,
             fill=TEAL, align="right")
        y -= 38
        page.setStrokeColor(RULE)
        page.setLineWidth(0.8)
        page.line(LEFT, y, RIGHT, y)

    scenarios = data["scenarios"]
    positive = sum(r["net_contribution_usd"] > 0 for r in scenarios)
    uncertain = sum(
        r["category"] == "uncertain_including_break_even" for r in scenarios
    )
    y -= 14
    for note in (
        "* Range uses the individual 95% Welch revenue CI bounds.   "
        "† Point-estimate cost per customer. Both exclude fixed costs.",
        f"Across all {len(scenarios)} cost-and-margin scenarios, {positive} have a "
        f"positive point estimate and {uncertain} have an uncertain sign.",
    ):
        y = wrapped(page, LEFT, y, note, 9.5, RIGHT - LEFT, fill=SECONDARY)
    y -= 2
    text(page, LEFT, y, "Higher costs or lower margins can reverse these results.",
         10.5, bold=True)
    text(page, LEFT, y - 14,
         "Revenue is customer spending, not profit; "
         "actual margins, costs, profit and ROI were not measured.", 10.5)
    return y - 14 - 22


def recommendation(page, y):
    y = section(page, y, "3. Recommended next step")
    panel(page, LEFT, y + 4, RIGHT - LEFT, 44, TEAL_BG)
    page.setFillColor(TEAL)
    page.rect(LEFT, y + 4 - 44, 4, 44, stroke=0, fill=1)
    wrapped(
        page,
        LEFT + 16,
        y - 12,
        "Keep both emails under consideration; confirm current margins and costs, "
        "then run a new randomized test with a no-email holdout before full rollout.",
        11,
        RIGHT - LEFT - 30,
    )
    return y - 40 - 20


def limits_and_footer(page, y):
    y = section(page, y, "Key limitations & methods")
    y = wrapped(
        page,
        LEFT,
        y - 2,
        "Historical audience, creative and deliverability may differ today. No direct "
        "email-to-email comparison; no unsubscribe or other guardrail metrics. "
        "Intervals reflect sampling uncertainty only.",
        10,
        RIGHT - LEFT,
    )
    wrapped(
        page,
        LEFT,
        y - 2,
        "Methods: intention-to-treat; score tests with individual Newcombe CIs and "
        "Holm correction; individual Welch CIs for revenue.",
        9.5,
        RIGHT - LEFT,
        fill=SECONDARY,
    )

    page.setStrokeColor(RULE)
    page.setLineWidth(0.8)
    page.line(LEFT, 58, RIGHT, 58)
    data = "Data: Kevin Hillstrom, MineThatData E-Mail Challenge (2008)"
    text(page, LEFT, 44, data, 9, fill=SECONDARY)
    data_width = page.stringWidth(data, "Helvetica", 9)
    page.linkURL(DATA_URL, (LEFT, 40, LEFT + data_width, 53))
    repo = f"Code, heatmap and full analysis: {REPO_URL}"
    text(page, RIGHT, 30, repo, 9, bold=True, fill=TEAL, align="right")
    width = page.stringWidth(repo, "Helvetica-Bold", 9)
    page.linkURL(REPO_URL, (RIGHT - width, 26, RIGHT, 39))


# ---------------------------------------------------------------- entry point
def build(results=RESULTS, output=None, primary=PRIMARY):
    """Build the default pair, or write just the explicitly requested output."""
    data = load(results, primary)
    sync_root = output is None
    output = OUTPUT if sync_root else Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Avoid byte differences from platform-specific zlib compression.
    page = Canvas(str(output), pagesize=letter, invariant=1, pageCompression=0)
    page.setTitle("Business Decision Brief: Hillstrom Email Experiment")
    page.setAuthor("Rihua Van Steenburgh")
    y = header(page, data)
    y = experiment(page, y, data)
    y = economics(page, y, data)
    y = recommendation(page, y)
    limits_and_footer(page, y)
    frame(page)
    page.showPage()
    page.save()
    if sync_root:
        copyfile(output, ROOT_COPY)
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", default=RESULTS)
    parser.add_argument("--primary", default=PRIMARY)
    parser.add_argument(
        "--output",
        type=Path,
        help="Write a single PDF to this path. The default build writes both copies.",
    )
    args = parser.parse_args(argv)
    print(build(args.results, args.output, args.primary))


if __name__ == "__main__":
    main()
