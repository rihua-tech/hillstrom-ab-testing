import json
import os
import subprocess
import sys
from ctypes import create_string_buffer
from pathlib import Path
from shutil import copyfile

import pypdfium2 as pdfium
from pypdfium2 import raw as pdfium_raw

from src import generate_business_brief

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
BUSINESS_ARTIFACTS = (
    "reports/business-impact-results.json",
    "reports/business-impact-analysis.md",
    "reports/business-decision-memo.md",
    "figures/contribution-sensitivity.svg",
    "figures/break-even-email-cost.svg",
)


def read_json(name):
    return json.loads((REPORTS / name).read_text(encoding="utf-8"))


def run_module(directory, *args):
    subprocess.run(
        [sys.executable, "-m", *args],
        cwd=directory,
        env={**os.environ, "PYTHONPATH": str(ROOT)},
        check=True,
    )


def lf_bytes(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def test_business_artifacts_regenerate_from_committed_aggregates(tmp_path):
    inputs = tmp_path / "reports"
    inputs.mkdir()
    for name in ("primary-inference-results.json", "supporting-inference-results.json"):
        copyfile(REPORTS / name, inputs / name)

    output = tmp_path / "output"
    run_module(tmp_path, "src.analyze_business_impact", "--output-dir", str(output))
    run_module(
        tmp_path,
        "src.generate_business_figures",
        str(output / "business-impact-results.json"),
        "--output-dir",
        str(output),
    )
    for relative in BUSINESS_ARTIFACTS:
        committed = ROOT / relative
        assert lf_bytes(output / committed.name) == lf_bytes(committed), relative


def test_readme_headlines_match_accepted_results():
    primary = read_json("primary-inference-results.json")
    supporting = read_json("supporting-inference-results.json")
    business = read_json("business-impact-results.json")
    level = 1 - primary["analysis"]["alpha"]
    labels = {"M": "Men's email", "W": "Women's email"}
    rates = {row["arm"]: row["conversion_rate"] for row in primary["arms"]}
    conversion_rows = [f"| No-email control | {rates['Control']:.2%} | — | — |"]
    for row in primary["contrasts"]:
        arm = row["treatment_arm"]
        gain = row["risk_difference"] * 1000
        low = row["ci_95_individual_low"] * 1000
        high = row["ci_95_individual_high"] * 1000
        conversion_rows.append(
            f"| {labels[arm]} | {rates[arm]:.2%} | {gain:+.2f} | {low:.2f}–{high:.2f} |"
        )

    inputs = business["economic_assumptions"]
    target = inputs["target_customers_per_strategy"]
    margin = inputs["margins"][1]
    cost = inputs["email_costs_usd"][1]
    contribution = {
        row["arm"]: row
        for row in business["contribution_scenarios"]
        if (row["margin"], row["cost_per_customer_usd"]) == (margin, cost)
    }
    break_even = {
        row["arm"]: row["cost_per_customer_usd"]
        for row in business["break_even"]
        if row["margin"] == margin
    }
    revenue = {row["arm"]: row for row in supporting["secondary"]["spend"]}
    economics_columns = [
        (
            "Metric (USD)",
            "Incremental revenue per customer",
            f"Individual {level:.0%} Welch interval",
            "Modeled net contribution",
            "Welch-bound contribution range",
            "Break-even cost per customer",
        )
    ]
    for arm, label in labels.items():
        row = revenue[arm]
        ci = row["ci"]
        modeled = contribution[arm]
        low, high = modeled["welch_bound_scenarios_usd"]
        economics_columns.append(
            (
                label,
                f"{row['estimate']:+.2f}",
                f"{ci['low']:.2f}–{ci['high']:.2f}",
                f"{modeled['net_contribution_usd']:,.0f}",
                f"{low:,.0f}–{high:,.0f}",
                f"{break_even[arm]:.2f}",
            )
        )
    economics_rows = [
        "| " + " | ".join(cells) + " |"
        for cells in zip(*economics_columns, strict=True)
    ]

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    intro, headlines = readme.split("<!-- headlines:start -->")
    headlines, _ = headlines.split("<!-- headlines:end -->")
    randomized = primary["reconciliation"]["total_randomized"]
    assert f"experiment with {randomized:,} customers" in " ".join(intro.split())

    conversion_table, economics_table = [
        block.splitlines() for block in headlines.split("\n\n") if block.startswith("|")
    ]
    assert f"Individual {level:.0%} CI" in conversion_table[0]
    assert conversion_table[2:] == conversion_rows
    assert economics_table[:1] + economics_table[2:] == economics_rows

    prose = " ".join(headlines.split())
    assert (
        f"Assume {target:,} comparable customers per strategy, a {margin:.0%} "
        f"contribution margin, and a ${cost:.2f} email cost per customer."
    ) in prose


def link_at(document, page, x, y):
    link = pdfium_raw.FPDFLink_GetLinkAtPoint(page.raw, x, y)
    assert link, f"No clickable link at ({x}, {y})"
    action = pdfium_raw.FPDFLink_GetAction(link)
    assert action and pdfium_raw.FPDFAction_GetType(action) == pdfium_raw.PDFACTION_URI
    size = pdfium_raw.FPDFAction_GetURIPath(document.raw, action, None, 0)
    uri = create_string_buffer(size)
    pdfium_raw.FPDFAction_GetURIPath(document.raw, action, uri, size)
    return uri.value.decode("utf-8")


def test_business_brief_default_build_synchronizes_both_copies(tmp_path, monkeypatch):
    canonical = tmp_path / "reports" / "business-decision-brief.pdf"
    root_copy = tmp_path / canonical.name
    monkeypatch.setattr(generate_business_brief, "OUTPUT", canonical)
    monkeypatch.setattr(generate_business_brief, "ROOT_COPY", root_copy)

    generate_business_brief.main([])
    expected = canonical.read_bytes()
    assert root_copy.read_bytes() == expected

    canonical.unlink()
    root_copy.unlink()
    temporary = tmp_path / "verify" / "brief.pdf"
    generate_business_brief.main(["--output", str(temporary)])
    assert temporary.read_bytes() == expected
    assert not canonical.exists()
    assert not root_copy.exists()


def test_business_brief_builds_with_one_letter_page_and_accepted_values(tmp_path):
    output = tmp_path / "brief.pdf"
    run_module(tmp_path, "src.generate_business_brief", "--output", str(output))
    canonical = REPORTS / "business-decision-brief.pdf"
    assert output.read_bytes() == canonical.read_bytes()
    assert (ROOT / canonical.name).read_bytes() == canonical.read_bytes()
    with pdfium.PdfDocument(output) as document:
        assert len(document) == 1
        page = document[0]
        assert page.get_size() == (612, 792)
        repository_link = link_at(document, page, 500, 30)
        assert repository_link == "https://github.com/rihua-tech/hillstrom-ab-testing"
        assert link_at(document, page, 60, 44) == (
            "https://blog.minethatdata.com/2008/03/"
            "minethatdata-e-mail-analytics-and-data.html"
        )
        content = page.get_textpage().get_text_range()
    content = " ".join(content.split())
    assert repository_link in content
    assert "Revenue is exploratory and includes $0 spenders." in content
    assert "actual margins, costs, profit and ROI were not measured." in content
    assert "a new randomized test with a no-email holdout" in content

    business = read_json("business-impact-results.json")
    accepted = business["accepted"]
    assert f"{accepted['historical_total_randomized']:,}" in content
    for arm in read_json("primary-inference-results.json")["arms"]:
        assert f"conversion: {arm['conversion_rate']:.2%}" in content or (
            f"conversion {arm['conversion_rate']:.2%}" in content
        )
    for row in business["conversion_impact"]:
        low, high = row["newcombe_95_ci_per_1000"]
        assert f"{row['incremental_per_1000']:+.2f}" in content
        assert f"95% CI {low:.2f} to {high:.2f}" in content
    for row in accepted["revenue"]:
        low, high = row["welch_95_ci"]
        assert f"+${row['incremental_usd_per_customer']:.2f}" in content
        assert f"Exploratory 95% CI ${low:.2f} to ${high:.2f}" in content

    inputs = business["economic_assumptions"]
    margin, cost = inputs["margins"][1], inputs["email_costs_usd"][1]
    assert f"{inputs['target_customers_per_strategy']:,} assigned customers" in content
    assert f"at {margin:.0%} margin and ${cost:.2f} email cost" in content
    for row in business["contribution_scenarios"]:
        if (row["margin"], row["cost_per_customer_usd"]) == (margin, cost):
            low, high = row["welch_bound_scenarios_usd"]
            assert f"${row['net_contribution_usd']:,.0f}" in content
            assert f"Range ${low:,.0f} to ${high:,.0f}" in content
    for row in business["break_even"]:
        if row["margin"] == margin:
            assert f"${row['cost_per_customer_usd']:.2f}" in content
    scenarios = business["contribution_scenarios"]
    positive = sum(row["net_contribution_usd"] > 0 for row in scenarios)
    uncertain = sum(
        row["category"] == "uncertain_including_break_even" for row in scenarios
    )
    assert (
        f"Across all {len(scenarios)} cost-and-margin scenarios, {positive} have a "
        f"positive point estimate and {uncertain} have an uncertain sign."
    ) in content
