#!/usr/bin/env python3
"""Generate both themed GitHub-stat cards from public profile and repo data."""
from __future__ import annotations

import argparse
from collections import Counter
from html import escape
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen

THEMES = {
    "light": {
        "panel": "#F7F3EA", "border": "#D8CDBD", "title": "#24231F",
        "secondary": "#655D54", "accent": "#94724B", "rule": "#D8CDBD",
        "track": "#E6DED0", "bar": "#B58C52", "glow": "#F0DCAF", "tile": "#FDFBF6",
    },
    "dark": {
        "panel": "#181715", "border": "#39352E", "title": "#F7F1E5",
        "secondary": "#C7BDAF", "accent": "#D5B584", "rule": "#4C4438",
        "track": "#332E27", "bar": "#D5B584", "glow": "#FFF1D0", "tile": "#211F1B",
    },
}


def fetch_json(path: str):
    # Never query private repositories; the public user endpoints return public data.
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "PianoProfileReadme/1.0",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    # The runner's short-lived repo token keeps the requests away from shared unauthenticated
    # rate limits. The script still explicitly filters public repositories.
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    req = Request(f"https://api.github.com{path}", headers=headers)
    with urlopen(req, timeout=30) as res:
        return json.load(res)


def load_public(username: str):
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", username):
        raise ValueError("Invalid GitHub username.")
    user = fetch_json(f"/users/{username}")
    if not isinstance(user, dict) or not isinstance(user.get("followers"), int):
        raise ValueError("Invalid public user response.")
    repos: list[dict] = []
    page = 1
    while True:
        batch = fetch_json(
            f"/users/{username}/repos?type=owner&sort=full_name&direction=asc&per_page=100&page={page}"
        )
        if not isinstance(batch, list):
            raise ValueError("Invalid public repository response.")
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
        if page > 100:
            raise ValueError("Unexpectedly large public repo list.")
    return {"user": user, "repos": repos}


def summarize(data: dict, username: str):
    user, repos = data["user"], data["repos"]
    if not isinstance(user.get("followers"), int) or user["followers"] < 0:
        raise ValueError("Invalid followers.")
    public = [
        repo for repo in repos
        if repo.get("private") is False
        and repo.get("visibility", "public") == "public"
        and repo.get("owner", {}).get("login", "").lower() == username.lower()
    ]
    if len({repo.get("id") for repo in public}) != len(public):
        raise ValueError("Duplicate repositories; keeping last valid cards.")
    originals = [repo for repo in public if repo.get("fork") is False]
    for repo in originals:
        for key in ("stargazers_count", "forks_count"):
            if not isinstance(repo.get(key), int) or repo[key] < 0:
                raise ValueError(f"Invalid public repository metric: {key}")
    counts = Counter(repo["language"] for repo in originals if isinstance(repo.get("language"), str) and repo["language"])
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0].lower()))
    if len(ranked) > 5:
        ranked = ranked[:4] + [("Other", sum(count for _, count in ranked[4:]))]
    return {
        "metrics": [
            ("Public repositories", len(public)),
            ("Stars received", sum(repo["stargazers_count"] for repo in originals)),
            ("Forks received", sum(repo["forks_count"] for repo in originals)),
            ("Followers", user["followers"]),
        ],
        "languages": ranked,
        "language_total": sum(counts.values()),
    }


def render(summary: dict, c: dict):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="310" viewBox="0 0 960 310" role="img" aria-labelledby="title desc">',
        '<title id="title">Public GitHub statistics and language repertoire</title>',
        '<desc id="desc">' + escape(
            "; ".join(f"{label}: {value}" for label, value in summary["metrics"])
            + ". Primary languages in original public repositories with a detected language: "
            + ", ".join(f"{name}: {count} repositories" for name, count in summary["languages"])
        ) + '</desc>',
        '<style>@media (prefers-reduced-motion: reduce){.motion{display:none}}</style>',
    ]
    for x in (10, 490):
        parts.append(f'<rect x="{x+.5}" y="10.5" width="459" height="289" rx="13" fill="{c["panel"]}" stroke="{c["border"]}"/>')
    # Primary profile statistics, with a subtle animated note marker on each measure.
    parts.append(f'<text x="33" y="48" fill="{c["title"]}" font-family="Georgia,Times New Roman,serif" font-size="30">GitHub in numbers</text>')
    parts.append(f'<text x="34" y="70" fill="{c["secondary"]}" font-family="Arial,Helvetica,sans-serif" font-size="14">Public profile · stars and forks on original repos</text>')
    for i, (label, value) in enumerate(summary["metrics"]):
        x, y = 31 + (i % 2) * 213, 87 + (i // 2) * 101
        parts.append(f'<g transform="translate({x} {y})"><rect x=".5" y=".5" width="200" height="87" rx="8" fill="{c["tile"]}" stroke="{c["border"]}" stroke-width=".7"/>')
        parts.append(f'<text x="13" y="40" fill="{c["title"]}" font-family="Georgia,Times New Roman,serif" font-size="37">{value:,}</text>')
        parts.append(f'<text x="14" y="63" fill="{c["secondary"]}" font-family="Arial,Helvetica,sans-serif" font-size="13.5">{escape(label)}</text>')
        parts.append(f'<path d="M145 69H187 M145 74H187 M145 79H187" stroke="{c["rule"]}" stroke-width=".6"/>')
        delay = i * .7
        parts.append(f'<g class="motion" fill="{c["accent"]}" opacity="0"><animateMotion path="M148 74H184" dur="4.8s" begin="{delay:.1f}s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;.95;.95;0" keyTimes="0;.15;.85;1" dur="4.8s" begin="{delay:.1f}s" repeatCount="indefinite"/><ellipse rx="3.9" ry="2.6" transform="rotate(-16)"/><path d="M3 -1v-10" fill="none" stroke="{c["accent"]}" stroke-width="1.2"/></g></g>')
    # Language card: the number and share both count repos, not bytes or ability.
    parts.append(f'<text x="513" y="48" fill="{c["title"]}" font-family="Georgia,Times New Roman,serif" font-size="30">Language repertoire</text>')
    total = summary["language_total"]
    parts.append(f'<text x="514" y="70" fill="{c["secondary"]}" font-family="Arial,Helvetica,sans-serif" font-size="14">Primary language · {total} original repos</text>')
    if not total:
        parts.append(f'<text x="514" y="132" fill="{c["secondary"]}" font-family="Arial,Helvetica,sans-serif" font-size="17">No detected primary language yet.</text>')
    for i, (name, count) in enumerate(summary["languages"]):
        y = 95 + i * 38
        share = 100 * count / total
        bar_w = 407 * count / total
        delay = i * .45
        shown_name = name if len(name) <= 25 else name[:22] + "…"
        parts.extend([
            f'<text x="514" y="{y}" fill="{c["title"]}" font-family="Arial,Helvetica,sans-serif" font-size="15.5" font-weight="bold">{escape(shown_name)}</text>',
            f'<text x="922" y="{y}" text-anchor="end" fill="{c["secondary"]}" font-family="Arial,Helvetica,sans-serif" font-size="14">{count} · {share:.0f}%</text>',
            f'<rect x="514" y="{y+8}" width="407" height="8" rx="4" fill="{c["track"]}"/>',
            f'<rect x="514" y="{y+8}" width="{bar_w:.2f}" height="8" rx="4" fill="{c["bar"]}"/>',
            f'<rect class="motion" x="514" y="{y+8}" width="0" height="8" rx="4" fill="{c["glow"]}" opacity="0"><animate attributeName="width" values="0;{bar_w:.2f};{bar_w:.2f};0" keyTimes="0;.22;.45;1" dur="5.8s" begin="{delay:.2f}s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;.65;0;0" keyTimes="0;.15;.5;1" dur="5.8s" begin="{delay:.2f}s" repeatCount="indefinite"/></rect>',
        ])
    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--username", default="wallacemaia2007")
    cli.add_argument("--output", type=Path, default=Path("assets/piano"))
    cli.add_argument("--fixture", type=Path, help="Local JSON fixture (testing only).")
    args = cli.parse_args()
    data = json.loads(args.fixture.read_text(encoding="utf-8")) if args.fixture else load_public(args.username)
    summary = summarize(data, args.username)
    assets = {theme: render(summary, colors) for theme, colors in THEMES.items()}
    args.output.mkdir(parents=True, exist_ok=True)
    for theme, graphic in assets.items():
        (args.output / f"stats-{theme}.svg").write_text(graphic, encoding="utf-8")


if __name__ == "__main__":
    main()
