#!/usr/bin/env python3
"""Compose the profile portfolio as one SVG per theme from the live piano assets."""
from __future__ import annotations

import argparse
from html import escape
from pathlib import Path
import re
import xml.etree.ElementTree as ET

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
THEMES = {
    "light": {"bg": "#E8E0D0", "paper": "#F3EFE6", "fg": "#171612", "muted": "#625B50", "gold": "#94724B", "rule": "#CFC1AA"},
    "dark": {"bg": "#1C1A17", "paper": "#25221E", "fg": "#F4EEE2", "muted": "#C6BCAA", "gold": "#C9A879", "rule": "#51483B"},
}
SERIF = "Georgia, 'Times New Roman', serif"
SANS = "Arial, Helvetica, sans-serif"
W = 960


def txt(x, y, value, color, size=24, font=SANS, **attrs):
    extra = "".join(f' {key.replace("_", "-")}="{escape(str(val), quote=True)}"' for key, val in attrs.items())
    return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-family="{font}"{extra}>{escape(value)}</text>'


def panel(y, height, c):
    bottom = y + height
    return (
        f'<rect x="8" y="{y}" width="944" height="{height}" fill="{c["paper"]}"/>'
        f'<path d="M24 {y+40}v-24h24 M912 {y+16}h24v24 M24 {bottom-40}v24h24 M912 {bottom-16}h24v-24" '
        f'stroke="{c["gold"]}" stroke-width="1.2" fill="none" opacity=".8"/>'
    )


def chapter(y, headline, subtitle, c, size):
    # Generous editorial heading and subtitle, as in My Story.
    return (
        f'<text x="44" y="{y+184}" fill="{c["fg"]}" font-size="{size}" font-family="{SERIF}" '
        f'letter-spacing="-4" textLength="868" lengthAdjust="spacingAndGlyphs">{escape(headline)}</text>'
        + txt(46, y+249, subtitle, c["fg"], 23)
    )


def staff(x, y, width, c, phase=0):
    lines = "".join(f'<path d="M{x} {y+i*5}h{width}" stroke="{c["gold"]}" stroke-width=".8" opacity=".4"/>' for i in range(5))
    n = x + width*.53
    static = f'<g fill="{c["gold"]}" transform="translate({n} {y+10})"><ellipse rx="6" ry="4" transform="rotate(-18)"/><path d="M5 0v-18" stroke="{c["gold"]}" stroke-width="1.2" fill="none"/></g>'
    moving = (
        f'<g class="motion" fill="{c["gold"]}" opacity="0">'
        f'<animateMotion path="M{x+5} {y+15} Q{x+width/2} {y-4} {x+width-5} {y+10}" dur="6.8s" begin="{phase}s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0;.8;.8;0" keyTimes="0;.12;.85;1" dur="6.8s" begin="{phase}s" repeatCount="indefinite"/>'
        f'<ellipse rx="5" ry="3.5" transform="rotate(-18)"/><path d="M4 0v-16" stroke="{c["gold"]}" stroke-width="1.2"/></g>'
    )
    return lines + static + moving


JOURNEY = [
    ("AGE 17", "First lines of code", ["Started programming with Java."]),
    ("2025", "UEMG · Information Systems", ["Began studying Information Systems in Passos."]),
    ("NOV 2025", "CroSoften · Frontend Developer", ["Worked with Angular, authentication, role-based access,", "dashboards and administrative interfaces."]),
    ("JAN 2026", "Prefeitura de Passos · IT Support Intern", ["Gained hands-on experience with technical support,", "troubleshooting and IT operations."]),
    ("2026", "UFU · Information Systems", ["Studying computing fundamentals, algorithms", "and software engineering."]),
    ("ALONG THE WAY", "Independent Full Stack Development", ["Built web applications, APIs and management interfaces."]),
]


def journey(y, c):
    parts = [chapter(y, "The Journey", "Education & professional experience", c, 155)]
    top = y+284
    h = 746
    parts.append(panel(top, h, c))
    for i, (period, title, lines) in enumerate(JOURNEY):
        row = top+33+i*113
        parts.append(txt(52, row+26, period, c["gold"], 16, font_weight="700", letter_spacing="1.2"))
        parts.append(staff(52, row+45, 169, c, round(i*.7, 1)))
        parts.append(txt(256, row+33, title, c["fg"], 30, SERIF))
        for j, line in enumerate(lines):
            parts.append(txt(258, row+65+j*27, line, c["muted"], 21))
        if i < len(JOURNEY)-1:
            parts.append(f'<path d="M52 {row+103}H908" stroke="{c["rule"]}" stroke-width=".8"/>')
    return "".join(parts), top+h+8


TECH = [
    ("Backend", ["Java · Spring Boot · REST APIs", "Spring Security · JPA"]),
    ("Frontend", ["Angular · TypeScript · React", "Next.js · RxJS"]),
    ("Data", ["PostgreSQL · MySQL · MongoDB"]),
    ("Cloud & tooling", ["Docker · AWS · Git · CI/CD · Linux"]),
]


def instruments(y, c):
    parts = [chapter(y, "The Instruments", "Technical repertoire", c, 123)]
    top = y+284
    h = 464
    parts.append(panel(top, h, c))
    for i, (name, lines) in enumerate(TECH):
        row = top+25+i*106
        parts.append(txt(52, row+42, name, c["fg"], 33, SERIF))
        for j, line in enumerate(lines):
            parts.append(txt(320, row+34+j*30, line, c["fg"], 24))
        parts.append(staff(52, row+53, 180, c, round(i*.9, 1)))
        if i < len(TECH)-1:
            parts.append(f'<path d="M52 {row+93}H908" stroke="{c["rule"]}" stroke-width=".8"/>')
    return "".join(parts), top+h+8


FOCUS = [
    ("Architecture", ["Exploring software architecture,", "clean code and automated testing."]),
    ("Applications", ["Building APIs and applications", "with Java and TypeScript."]),
    ("Open source", ["Experimenting with developer tooling,", "including my Git commit suggestion skill."]),
    ("Cloud & AI", ["Learning more about cloud infrastructure,", "DevOps and AI integrations."]),
]


def progress(y, c):
    parts = [chapter(y, "In Progress", "What I'm working on", c, 157)]
    top = y+284
    h = 346
    parts.append(panel(top, h, c))
    parts.append(f'<path d="M480 {top+38}V{top+h-38} M52 {top+177}H908" stroke="{c["rule"]}" stroke-width=".8"/>')
    for i, (name, lines) in enumerate(FOCUS):
        x = 52 + (i%2)*454
        row = top+30+(i//2)*155
        parts.append(txt(x, row+35, name, c["fg"], 33, SERIF))
        for j, line in enumerate(lines):
            parts.append(txt(x, row+72+j*28, line, c["muted"], 20.5))
        parts.append(staff(x, row+110, 123, c, round(i*.8, 1)))
    return "".join(parts), top+h+8


def embedded_graphic(path, theme, kind, y):
    """Use the actual daily SVG output, eliminating its separate card backgrounds."""
    root = ET.parse(path).getroot()
    c = THEMES[theme]
    root.set("x", "8")
    root.set("y", str(y))
    root.set("width", "944")
    original_h = 264 if kind == "activity" else 310
    root.set("height", str(original_h * 944/960))
    # Root labels must remain unique when placed into the parent artwork.
    for elem in root.iter():
        if elem.get("id") in {"title", "desc"}:
            elem.set("id", kind+"-"+elem.get("id"))
    root.set("aria-labelledby", kind+"-title "+kind+"-desc")
    # Remove only the enclosing rectangles; keep the keyboard, contribution colors and bars.
    for child in list(root):
        if child.tag == f"{{{NS}}}rect" and (
            (kind == "activity" and child.get("rx") == "16") or
            (kind == "stats" and child.get("rx") == "13")
        ):
            root.remove(child)
    if kind == "stats":
        for group in root.iter(f"{{{NS}}}g"):
            for child in list(group):
                if child.tag == f"{{{NS}}}rect" and child.get("width") == "200" and child.get("height") == "87":
                    group.remove(child)
    shades = (
        {"#24231F": c["fg"], "#655D54": c["muted"], "#94724B": c["gold"], "#D8CDBD": c["rule"]}
        if theme == "light" else
        {"#F7F1E5": c["fg"], "#C7BDAF": c["muted"], "#D5B584": c["gold"], "#4C4438": c["rule"]}
    )
    for elem in root.iter():
        for attr in ("fill", "stroke"):
            if elem.get(attr) in shades:
                elem.set(attr, shades[elem.get(attr)])
    return ET.tostring(root, encoding="unicode")


def rhythm(y, theme, c, assets):
    parts = [chapter(y, "The Rhythm", "GitHub activity & language repertoire", c, 157)]
    top = y+284
    h = 681
    parts.append(panel(top, h, c))
    parts.append(embedded_graphic(assets/f"activity-{theme}.svg", theme, "activity", top+20))
    parts.append(f'<path d="M52 {top+290}H908 M480 {top+316}V{top+583}" stroke="{c["rule"]}" stroke-width=".8"/>')
    parts.append(embedded_graphic(assets/f"stats-{theme}.svg", theme, "stats", top+302))
    parts.append(txt(46, top+629, "Public data, refreshed automatically from GitHub.", c["muted"], 17))
    parts.append(txt(46, top+652, "Language shares count original public repositories by primary language, not code volume or proficiency.", c["muted"], 16))
    return "".join(parts), top+h+8


def compose(theme, assets):
    c = THEMES[theme]
    intro = (assets/f"introduction-{theme}.svg").read_text(encoding="utf-8")
    if not re.search(r'height="1194" viewBox="0 0 960 1194"', intro):
        raise ValueError("Unexpected introduction viewport")
    y = 1194
    segments = []
    for render in (journey, instruments, progress):
        graphic, y = render(y, c)
        segments.append(graphic)
    graphic, y = rhythm(y, theme, c, assets)
    segments.append(graphic)
    segments.append(staff(350, y+38, 260, c, .6))
    segments.append(txt(480, y+116, "Always learning. One line, one note at a time.", c["fg"], 27, SERIF, text_anchor="middle", font_style="italic"))
    h = y+157
    # Extend just the main canvas, leaving the piano's internal clipping unchanged.
    intro = intro.replace('height="1194" viewBox="0 0 960 1194"', f'height="{h}" viewBox="0 0 960 {h}"', 1)
    intro = intro.replace(f'<rect width="960" height="1194" fill="{c["bg"]}"/>', f'<rect width="960" height="{h}" fill="{c["bg"]}"/>', 1)
    intro = re.sub(r'<title id="title">.*?</title>', '<title id="title">Wallace Maia — Piano Portfolio</title>', intro, count=1)
    intro = re.sub(r'<desc id="desc">.*?</desc>', '<desc id="desc">Wallace Maia, full-stack developer and pianist. My Story, The Journey, The Instruments, In Progress and The Rhythm. A continuous editorial portfolio with public GitHub activity and statistics.</desc>', intro, count=1)
    page = intro.rsplit("</svg>", 1)[0] + "\n" + "\n".join(segments) + "\n</svg>\n"
    ET.fromstring(page)
    return page


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--assets", type=Path, default=Path("assets/piano"))
    args = cli.parse_args()
    rendered = {theme: compose(theme, args.assets) for theme in THEMES}
    for theme, page in rendered.items():
        (args.assets/f"portfolio-{theme}.svg").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
