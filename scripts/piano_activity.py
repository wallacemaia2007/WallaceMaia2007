#!/usr/bin/env python3
"""Render a silent piano-shaped view of the last 28 public contribution days."""
from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

THEMES = {
    "light": {
        "bg": "#F7F3EA", "border": "#D8CDBD", "title": "#24231F",
        "secondary": "#655D54", "accent": "#94724B", "black": "#24221F",
        "key": "#FFFEF9", "key_edge": "#CBC0B0",
        "levels": ["#E8E0D2", "#E8D3A8", "#D6B67A", "#B58C52", "#95703F"],
        "shine": "#FFF4D8",
    },
    "dark": {
        "bg": "#181715", "border": "#39352E", "title": "#F7F1E5",
        "secondary": "#C7BDAF", "accent": "#D5B584", "black": "#100F0D",
        "key": "#E9E0D0", "key_edge": "#685D4C",
        "levels": ["#62594E", "#846D4B", "#AA8752", "#D3AA63", "#F0CC8A"],
        "shine": "#FFF4D8",
    },
}
DAYS = 28


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.levels: dict[date, int] = {}

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag != "td" or not {"data-date", "data-level"} <= attributes.keys():
            return
        try:
            day = date.fromisoformat(attributes["data-date"])
            level = int(attributes["data-level"])
        except (TypeError, ValueError):
            return
        if 0 <= level <= 4:
            if day in self.levels and self.levels[day] != level:
                raise ValueError(f"Conflicting levels for {day}")
            self.levels[day] = level


def recent_days(html: str, today: date) -> list[tuple[date, int]]:
    parser = Calendar()
    parser.feed(html)
    eligible = [day for day in parser.levels if day <= today]
    if not eligible:
        raise ValueError("No public contribution calendar found.")
    end = max(eligible)
    if today - end > timedelta(days=2):
        raise ValueError("Public calendar is stale.")
    dates = [end - timedelta(days=i) for i in range(DAYS - 1, -1, -1)]
    if any(day not in parser.levels for day in dates):
        raise ValueError("Calendar is incomplete; keeping last valid assets.")
    return [(day, parser.levels[day]) for day in dates]


def fetch_public_calendar(username: str) -> str:
    # Intentionally unauthenticated: use only the graph available to public visitors.
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", username):
        raise ValueError("Invalid GitHub username.")
    request = Request(
        f"https://github.com/users/{username}/contributions",
        headers={"User-Agent": "PianoProfileReadme/1.0", "Accept": "text/html"},
    )
    with urlopen(request, timeout=30) as response:
        payload = response.read(2_000_001)
        if len(payload) > 2_000_000:
            raise ValueError("Contribution response is unexpectedly large.")
        return payload.decode("utf-8")


def render(days: list[tuple[date, int]], theme: dict) -> str:
    if len(days) != DAYS:
        raise ValueError("Expected 28 days.")
    c = theme
    start, end = days[0][0], days[-1][0]
    active = sum(level > 0 for _, level in days)
    period = f"{start.strftime('%d %b %Y')} – {end.strftime('%d %b %Y')}"
    x0, key_width = 29, 32.2
    white, black, pulses, dates = [], [], [], []

    for i, (day, level) in enumerate(days):
        x = x0 + i * key_width
        fill = c["levels"][level]
        white.append(
            f'<g><title>{day.isoformat()} · activity level {level} of 4</title>'
            f'<rect x="{x:.2f}" y="105" width="{key_width-1:.2f}" height="92" rx="3" fill="{c["key"]}" stroke="{c["key_edge"]}" stroke-width=".7"/>'
            f'<rect x="{x+2:.2f}" y="172" width="{key_width-5:.2f}" height="22" rx="2" fill="{fill}"/></g>'
        )
        if level > 0:
            pulses.append(
                f'<rect class="motion" x="{x+2:.2f}" y="172" width="{key_width-5:.2f}" height="22" rx="2" fill="{c["shine"]}" opacity="0">'
                f'<animate attributeName="opacity" values="0;0;0.85;0;0" keyTimes="0;.05;.10;.22;1" dur="7s" begin="{i*.18:.2f}s" repeatCount="indefinite"/></rect>'
            )
        if i % 7 in (0, 1, 3, 4, 5) and i < DAYS - 1:
            black.append(f'<rect x="{x+key_width-9.5:.2f}" y="105" width="18" height="58" rx="2.3" fill="{c["black"]}"/>')
        if i % 7 == 0:
            dates.append(f'<text x="{x:.2f}" y="216" font-family="Arial,Helvetica,sans-serif" font-size="14" fill="{c["secondary"]}">{day.strftime("%d %b")}</text>')
    legend = "".join(f'<rect x="{774+i*20}" y="232" width="16" height="11" rx="2" fill="{color}"/>' for i, color in enumerate(c["levels"]))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="264" viewBox="0 0 960 264" role="img" aria-labelledby="title desc">
<title id="title">Coding rhythm — 28 days of public GitHub contributions</title>
<desc id="desc">{escape(period)}; {active} days with contributions. Each white key represents one day and gold intensity follows GitHub's contribution levels. Silent visual animation.</desc>
<style>@media (prefers-reduced-motion: reduce){{.motion{{display:none}}}}</style>
<rect x=".5" y=".5" width="959" height="263" rx="16" fill="{c["bg"]}" stroke="{c["border"]}"/>
<text x="29" y="47" font-family="Georgia,Times New Roman,serif" font-size="34" fill="{c["title"]}">Coding rhythm</text>
<text x="30" y="74" font-family="Arial,Helvetica,sans-serif" font-size="16" fill="{c["secondary"]}">{escape(period)}</text>
<text x="930" y="44" font-family="Arial,Helvetica,sans-serif" font-size="25" font-weight="bold" text-anchor="end" fill="{c["accent"]}">{active} / {DAYS}</text>
<text x="930" y="69" font-family="Arial,Helvetica,sans-serif" font-size="15" text-anchor="end" fill="{c["secondary"]}">active days</text>
<rect x="26" y="101" width="908" height="100" rx="5" fill="{c["black"]}"/>
{"".join(white)}{"".join(pulses)}{"".join(black)}{"".join(dates)}
<text x="30" y="242" font-family="Arial,Helvetica,sans-serif" font-size="13" fill="{c["secondary"]}">One white key = one day · public contribution intensity</text>
<text x="766" y="242" text-anchor="end" font-family="Arial,Helvetica,sans-serif" font-size="12" fill="{c["secondary"]}">Less</text>
{legend}
<text x="885" y="242" font-family="Arial,Helvetica,sans-serif" font-size="12" fill="{c["secondary"]}">More</text>
</svg>
'''


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--username", default="wallacemaia2007")
    args.add_argument("--output", type=Path, default=Path("assets/piano"))
    args.add_argument("--html", type=Path, help="Use a local calendar fixture instead of fetching (testing).")
    args.add_argument("--today", type=date.fromisoformat, help="Override the local date (testing).")
    options = args.parse_args()
    today = options.today or datetime.now(ZoneInfo("America/Sao_Paulo")).date()
    html = options.html.read_text(encoding="utf-8") if options.html else fetch_public_calendar(options.username)
    days = recent_days(html, today)
    # Write only after all date data has been validated and both variants rendered.
    assets = {theme: render(days, colors) for theme, colors in THEMES.items()}
    options.output.mkdir(parents=True, exist_ok=True)
    for theme, svg in assets.items():
        (options.output / f"activity-{theme}.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
