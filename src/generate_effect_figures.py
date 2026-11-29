"""Generate static effect-size SVGs from the Stage B JSON."""

import argparse
import json
from html import escape
from pathlib import Path

LABEL = {"M": "Mens email", "W": "Womens email"}


def effect_row(label, estimate, low, high, scale=100):
    return label, scale * estimate, scale * low, scale * high


def interval_row(label, row, *, scale=100, key="ci"):
    return effect_row(label, row["estimate"], row[key]["low"], row[key]["high"], scale)


def figure_data(doc):
    primary = [
        effect_row(
            LABEL[c["treatment_arm"]],
            c["risk_difference"],
            c["ci_95_individual_low"],
            c["ci_95_individual_high"],
        )
        for c in doc["primary"]["contrasts"]
    ]
    visit = [interval_row(LABEL[c["arm"]], c) for c in doc["secondary"]["visit"]]
    spend = [
        interval_row(f"{LABEL[c['arm']]} · {method}", c, scale=1, key=key)
        for c in doc["secondary"]["spend"]
        for method, key in (("Welch", "ci"), ("Bootstrap", "bootstrap_ci"))
    ]
    lin = [
        effect_row(
            f"{LABEL[c['arm']]} · {model}",
            fit["estimate"],
            fit["ci_low"],
            fit["ci_high"],
        )
        for c in doc["lin"]["contrasts"]
        for model in ("unadjusted", "adjusted")
        for fit in [c[model]]
    ]
    subgroup = [
        interval_row(f"{g['label']} · {LABEL[c['arm']]}", c)
        for g in doc["moderators"]["subgroups"]
        for c in g["effects"]
    ]
    return {
        "primary-conversion": (
            "Purchase conversion",
            "Confirmatory · Newcombe",
            primary,
        ),
        "secondary-visit": ("Website visits", "Exploratory · Newcombe", visit),
        "secondary-revenue": (
            "Revenue per customer",
            "Exploratory · Welch and bootstrap",
            spend,
        ),
        "lin-precision": ("Conversion precision", "Supporting · HC3", lin),
        "subgroup-conversion": (
            "Conversion by subgroup",
            "Descriptive · Newcombe",
            subgroup,
        ),
    }


def render_svg(title, subtitle, unit, rows):
    left, right, top = 260, 601, 95
    bottom = top + 37 * len(rows)
    height = bottom + 66
    minimum = min(0, *(min(row[1:]) for row in rows))
    maximum = max(0, *(max(row[1:]) for row in rows))
    pad = (maximum - minimum) * 0.07 or 0.01
    minimum, maximum = minimum - pad, maximum + pad

    def x(value):
        return f"{left + (right - left) * (value - minimum) / (maximum - minimum):.3f}"

    def label(px, py, content, *, size=14, color="#293d54", weight=400, anchor="start"):
        return (
            f'<text x="{px}" y="{py}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}">'
            f"{escape(content)}</text>"
        )

    items = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="860" height="{height}" '
        f'viewBox="0 0 860 {height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="desc">{escape(subtitle)}. Individual 95% intervals. '
        f"Email minus no-email Control. Units: {escape(unit)}.</desc>",
        f'<rect width="860" height="{height}" fill="#ffffff"/>',
        '<g font-family="system-ui, sans-serif">',
        label(24, 34, title, size=24, weight=700, color="#142943"),
        label(24, 59, subtitle + " · Individual 95% intervals · Email minus Control"),
        label(623, 84, "Estimate [95% interval]", size=13, weight=600),
        f'<path d="M {left} {bottom} H {right}" stroke="#9aaaba"/>',
        f'<path d="M {x(0)} {top} V {bottom}" stroke="#647991" '
        'stroke-dasharray="4 4"/>',
    ]
    # Keep axis ticks legible near the zero reference.
    ticks = [0.0]
    for fraction in (0, 0.25, 0.5, 0.75, 1):
        tick = minimum + fraction * (maximum - minimum)
        if abs(float(x(tick)) - float(x(0))) > 40:
            ticks.append(tick)
    for tick in ticks:
        items.append(f'<path d="M {x(tick)} {bottom} v 5" stroke="#647991"/>')
        items.append(
            label(x(tick), bottom + 20, f"{tick:.2f}", anchor="middle", size=12)
        )
    for index, (name, estimate, low, high) in enumerate(rows):
        y = top + 19 + index * 37
        color = "#156a83" if name.startswith("Mens") or "· Mens" in name else "#954c24"
        items += [
            label(24, y + 5, name),
            f'<g data-estimate="{estimate!r}" data-low="{low!r}" data-high="{high!r}">',
            f'<path d="M {x(low)} {y} H {x(high)} M {x(low)} {y - 5} v 10 '
            f'M {x(high)} {y - 5} v 10" stroke="{color}" stroke-width="2.4"/>',
            f'<circle cx="{x(estimate)}" cy="{y}" r="4.6" fill="{color}"/>',
            "</g>",
            label(623, y + 5, f"{estimate:+.4f} [{low:+.4f}, {high:+.4f}]", size=13),
        ]
    items += [
        label((left + right) // 2, bottom + 49, unit, anchor="middle"),
        "</g>",
        "</svg>",
        "",
    ]
    return "\n".join(items)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "results",
        type=Path,
        nargs="?",
        default=Path("reports/supporting-inference-results.json"),
    )
    parser.add_argument("--output-dir", type=Path, default=Path("figures"))
    args = parser.parse_args()
    figures = figure_data(json.loads(args.results.read_text(encoding="utf-8")))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, (title, subtitle, rows) in figures.items():
        unit = (
            "USD per randomized customer"
            if name == "secondary-revenue"
            else ("Percentage points")
        )
        (args.output_dir / f"{name}.svg").write_text(
            render_svg(title, subtitle, unit, rows), encoding="utf-8", newline="\n"
        )


if __name__ == "__main__":
    main()
