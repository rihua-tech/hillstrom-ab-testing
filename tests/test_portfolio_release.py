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
    labels = ("Mens", "Womens")
    expected = []
    for label, row in zip(labels, primary["contrasts"], strict=True):
        gain = row["risk_difference"] * 1000
        low = row["ci_95_individual_low"] * 1000
        high = row["ci_95_individual_high"] * 1000
        expected.append(
            f"- **Confirmatory conversion, {label}** {gain:+.2f} purchases per "
            f"1,000 eligible customers (individual {level:.0%} Newcombe CI "
            f"{low:.2f}–{high:.2f})."
        )
    for label, row in zip(labels, supporting["secondary"]["spend"], strict=True):
        expected.append(
            f"- **Exploratory revenue, {label}** +${row['estimate']:.4f} per assigned "
            f"customer (individual {level:.0%} Welch CI "
            f"${row['ci']['low']:.4f}–${row['ci']['high']:.4f})."
        )
    inputs = business["economic_assumptions"]
    target = inputs["target_customers_per_strategy"]
    margin = inputs["margins"][1]
    cost = inputs["email_costs_usd"][1]
    m, w = (
        row
        for row in business["contribution_scenarios"]
        if row["margin"] == margin and row["cost_per_customer_usd"] == cost
    )
    m_low, m_high = m["welch_bound_scenarios_usd"]
    w_low, w_high = w["welch_bound_scenarios_usd"]
    expected.append(
        f"- **Hypothetical net contribution** At {target:,} customers per strategy, "
        f"{margin:.0%} margin, and ${cost:.2f} email cost per customer, "
        f"Mens models ${m['net_contribution_usd']:,.2f} "
        f"(Welch-bound range ${m_low:,.2f}–${m_high:,.2f}) "
        f"and Womens ${w['net_contribution_usd']:,.2f} (${w_low:,.2f}–${w_high:,.2f})."
    )

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    intro, headlines = readme.split("<!-- headlines:start -->")
    headlines, _ = headlines.split("<!-- headlines:end -->")
    randomized = primary["reconciliation"]["total_randomized"]
    assert f"randomized {randomized:,} customers" in intro
    assert headlines.strip().splitlines() == expected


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
