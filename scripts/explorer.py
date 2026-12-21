#!/usr/bin/env python3
"""Render an original contribution-grid explorer as light and dark SVG files."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Any


CELL = 11
GAP = 3
STEP = CELL + GAP
LEFT = 34
TOP = 34


@dataclass(frozen=True)
class Theme:
    name: str
    background: str
    text: str
    empty: str
    levels: tuple[str, str, str, str]
    robot: str
    robot_dark: str
    glow: str


THEMES = (
    Theme("light", "#ffffff", "#57606a", "#ebedf0", ("#9be9a8", "#40c463", "#30a14e", "#216e39"), "#8250df", "#512a97", "#ffdf5d"),
    Theme("dark", "#0d1117", "#8b949e", "#161b22", ("#0e4429", "#006d32", "#26a641", "#39d353"), "#d2a8ff", "#8957e5", "#ffdf5d"),
)


def load_weeks(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    weeks = data.get("weeks")
    if not isinstance(weeks, list):
        raise ValueError("calendar JSON must contain a 'weeks' list")
    return weeks


def level(count: int, maximum: int) -> int:
    if count <= 0 or maximum <= 0:
        return -1
    ratio = count / maximum
    return min(3, int(ratio * 4))


def render(weeks: list[dict[str, Any]], theme: Theme) -> str:
    width = LEFT + max(1, len(weeks)) * STEP + 24
    height = TOP + 7 * STEP + 34
    days: list[tuple[int, int, int, str]] = []
    maximum = 0
    for column, week in enumerate(weeks):
        for raw in week.get("contributionDays", []):
            count = max(0, int(raw.get("contributionCount", 0)))
            weekday = min(6, max(0, int(raw.get("weekday", 0))))
            date = str(raw.get("date", "Unknown date"))
            days.append((column, weekday, count, date))
            maximum = max(maximum, count)

    active = [(x, y) for x, y, count, _ in days if count]
    route = active[-24:] or [(0, 0)]
    points = [(LEFT + x * STEP + CELL / 2, TOP + y * STEP + CELL / 2) for x, y in route]
    motion_path = "M " + " L ".join(f"{x:g} {y:g}" for x, y in points)
    duration = max(8, len(points) * 0.75)

    cells = []
    for x, y, count, date in days:
        shade = theme.empty if count == 0 else theme.levels[level(count, maximum)]
        delay = ((x * 7 + y) % 24) * 0.16
        title = escape(f"{date}: {count} contributions")
        cells.append(
            f'<g><title>{title}</title><rect class="cell" x="{LEFT + x * STEP}" '
            f'y="{TOP + y * STEP}" width="{CELL}" height="{CELL}" rx="2" fill="{shade}" '
            f'style="animation-delay:{delay:.2f}s"/></g>'
        )

    labels = "".join(
        f'<text x="8" y="{TOP + row * STEP + 9}" class="label">{name}</text>'
        for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri"))
    )
    title = "Contribution Explorer — a tiny robot following recent activity"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
  <title id="title">{title}</title>
  <desc id="desc">An animated pixel robot explores the contribution calendar and lights up active days.</desc>
  <style>
    .label {{ fill: {theme.text}; font: 9px -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }}
    .heading {{ fill: {theme.text}; font: 600 12px -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; letter-spacing:.4px; }}
    .cell {{ transform-box: fill-box; transform-origin: center; animation: beacon 4s ease-in-out infinite; }}
    .scanner {{ animation: scan 1.1s ease-in-out infinite alternate; transform-origin: 0 0; }}
    @keyframes beacon {{ 0%,74%,100% {{ opacity:1; transform:scale(1) }} 82% {{ opacity:.72; transform:scale(.72) }} 90% {{ filter:drop-shadow(0 0 3px {theme.glow}); transform:scale(1.08) }} }}
    @keyframes scan {{ from {{ opacity:.35 }} to {{ opacity:1 }} }}
  </style>
  <rect width="100%" height="100%" rx="10" fill="{theme.background}"/>
  <text x="{LEFT}" y="19" class="heading">CONTRIBUTION EXPLORER</text>
  {labels}
  {''.join(cells)}
  <path d="{motion_path}" fill="none" stroke="{theme.robot}" stroke-width="1" stroke-dasharray="2 5" opacity=".22"/>
  <g>
    <animateMotion dur="{duration:g}s" repeatCount="indefinite" rotate="auto" path="{motion_path}"/>
    <circle class="scanner" r="10" fill="none" stroke="{theme.glow}" stroke-width="1" opacity=".6"/>
    <rect x="-5" y="-5" width="10" height="9" rx="2" fill="{theme.robot}" stroke="{theme.robot_dark}" stroke-width="1"/>
    <rect x="-3" y="-3" width="2" height="2" fill="{theme.glow}"/><rect x="1" y="-3" width="2" height="2" fill="{theme.glow}"/>
    <path d="M-3 1h6M-7-2h2M5-2h2M-3 4v3M3 4v3" stroke="{theme.robot_dark}" stroke-width="1.5" stroke-linecap="round"/>
    <path d="M0-5v-3" stroke="{theme.robot_dark}" stroke-width="1.5"/><circle cy="-9" r="1.5" fill="{theme.glow}"/>
  </g>
  <text x="{LEFT}" y="{height - 10}" class="label">Signals found: {len(active)} active days · robot route refreshes daily</text>
</svg>'''


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("calendar", type=Path, help="GitHub contribution calendar JSON")
    parser.add_argument("output_dir", type=Path, help="directory for generated SVG files")
    args = parser.parse_args()
    weeks = load_weeks(args.calendar)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        target = args.output_dir / f"explorer-{theme.name}.svg"
        target.write_text(render(weeks, theme), encoding="utf-8")


if __name__ == "__main__":
    main()
