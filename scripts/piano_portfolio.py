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
CHAPTER_HEIGHT = 184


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


def chapter(y, headline, subtitle, c, size=98):
    # Left-aligned, naturally proportioned serif titles with more restrained scale.
    return (
        txt(46, y+108, headline, c["fg"], size, SERIF, letter_spacing="-2.7")
        + txt(48, y+151, subtitle, c["muted"], 23)
    )


def note(x, y, c, size=1):
    return (f'<g transform="translate({x} {y}) scale({size})" fill="{c["gold"]}">'
            f'<ellipse rx="6" ry="4" transform="rotate(-18)"/>'
            f'<path d="M5 0v-18" stroke="{c["gold"]}" stroke-width="1.2" fill="none"/></g>')


def static_staff(x, y, width, c):
    return "".join(f'<path d="M{x} {y+i*5}h{width}" stroke="{c["gold"]}" stroke-width=".8" opacity=".38"/>' for i in range(5))


def ink(x, y, width, c, delay):
    """A quiet, looping pen underline, without animating the legible text."""
    return (
        f'<path class="motion" d="M{x} {y}h{width}" stroke="{c["gold"]}" stroke-width="1.7" '
        f'stroke-linecap="round" stroke-dasharray="{width} {width}" stroke-dashoffset="{width}" opacity="0">'
        f'<animate attributeName="stroke-dashoffset" values="{width};{width};0;0;{-width};{-width}" keyTimes="0;.04;.20;.43;.57;1" dur="12s" begin="{delay}s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0;0;.75;.75;0;0" keyTimes="0;.04;.20;.43;.57;1" dur="12s" begin="{delay}s" repeatCount="indefinite"/></path>'
    )


def hero_motion(c):
    parts = []
    # Silent rising visual accents correspond to the animated keyboard, not a song.
    for i, x in enumerate((210, 360, 498, 648, 775)):
        delay = round(i*1.5, 1)
        parts.append(
            f'<g class="motion" opacity="0" fill="{c["gold"]}">'
            f'<animateTransform attributeName="transform" type="translate" values="{x} 290;{x} 290;{x+8} 250;{x+13} 235;{x+13} 235" keyTimes="0;.07;.34;.50;1" dur="8s" begin="{delay}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;0;.55;0;0" keyTimes="0;.07;.23;.50;1" dur="8s" begin="{delay}s" repeatCount="indefinite"/>'
            f'<ellipse rx="4.5" ry="3" transform="rotate(-18)"/><path d="M4 0v-13" stroke="{c["gold"]}" stroke-width="1.15"/></g>'
        )
    return "".join(parts)


def story(y, c, original):
    parts = [chapter(y, "My Story", "About me", c, 102)]
    top = y+CHAPTER_HEIGHT
    h = 448
    parts.append(panel(top, h, c))
    # Keep the original bio, emphases and line wrapping exactly as authored.
    body = re.search(r'<g fill="[^"]+" font-family="Arial,Helvetica,sans-serif" font-size="24\.5">[\s\S]*?</g>', original)
    if not body:
        raise ValueError("Original biography not found")
    parts.append(f'<g transform="translate(0 {top-738})">{body.group(0)}</g>')
    for x, offset, width, delay in ((215, 103, 470, .2), (58, 265, 459, 3.5), (58, 391, 454, 6.8)):
        parts.append(ink(x, top+offset, width, c, delay))
    parts.append(static_staff(402, top+413, 156, c))
    parts.append(note(480, top+423, c))
    return "".join(parts), top+h+8


def score_playhead(x, y, width, c, index):
    """A different measure lights up in sequence, as a score playhead."""
    delay = round(index*1.55, 2)
    duration = 9.3
    phase = f'keyTimes="0;.025;.055;.135;.165;1" dur="{duration}s" begin="{delay}s" repeatCount="indefinite"'
    return (
        static_staff(x, y, width, c)
        + note(x+width*.52, y+5+(index%3)*5, c, .93)
        + f'<g class="motion" opacity="0" fill="{c["gold"]}">'
        + f'<animate attributeName="opacity" values="0;.55;.9;.9;0;0" {phase}/>'
        + f'<animateTransform attributeName="transform" type="translate" values="{x} {y};{x} {y};{x+width*.24} {y};{x+width*.8} {y};{x+width} {y};{x+width} {y}" {phase}/>'
        + f'<path d="M0 -5v30" stroke="{c["gold"]}" stroke-width="1.6"/><circle cy="-5" r="2.4"/></g>'
    )


def measure_wash(x, y, width, height, c, index):
    """Low-contrast emphasis, underneath the text so it stays readable."""
    delay = round(index*1.55, 2)
    return (
        f'<rect class="motion" x="{x}" y="{y}" width="{width}" height="{height}" fill="{c["gold"]}" opacity="0">'
        f'<animate attributeName="opacity" values="0;.08;.08;0;0" keyTimes="0;.035;.13;.165;1" dur="9.3s" begin="{delay}s" repeatCount="indefinite"/></rect>'
    )


def chord_wave(x, y, c, index):
    """A small, abstract animated bar ensemble beneath each technology group."""
    heights = (5, 11, 17, 10, 7, 15, 20, 13, 8, 14, 6, 10)
    parts = [f'<path d="M{x} {y+1}h176" stroke="{c["gold"]}" stroke-width=".8" opacity=".25"/>']
    for j, h in enumerate(heights):
        pos = x+j*15
        delay = round(index*.55+j*.11, 2)
        peak = 5+(j*7+index*3)%17
        parts.append(f'<rect x="{pos}" y="{y-h}" width="6" height="{h}" rx="1" fill="{c["gold"]}" opacity=".26"/>')
        # Animate alternate bars only: the whole long SVG stays lightweight.
        if j % 2 == 0:
            ratio = round(peak/h, 3)
            parts.append(
                f'<g transform="translate({pos} {y})"><rect class="motion" x="0" y="{-h}" width="6" height="{h}" rx="1" fill="{c["gold"]}" opacity="0">'
                f'<animateTransform attributeName="transform" type="scale" values="1 1;1 1;1 {ratio};1 1;1 1" keyTimes="0;.1;.30;.56;1" dur="4.5s" begin="{delay}s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0;0;.8;.2;0" keyTimes="0;.1;.30;.56;1" dur="4.5s" begin="{delay}s" repeatCount="indefinite"/></rect></g>'
            )
    return "".join(parts)


DIAGRAMS = [
    ("M0 11H27V3H48V11H72V19H93V11H125", [(27, 3), (72, 19), (125, 11)]),
    ("M0 11H24L35 2L48 20L60 11H93L105 2L125 11", [(0, 11), (60, 11), (125, 11)]),
    ("M0 14H125 M28 14Q36 2 48 2H77Q88 2 96 14", [(0, 14), (28, 14), (48, 2), (77, 2), (96, 14), (125, 14)]),
    ("M0 11H24L37 2H63L76 11H101L113 3H125", [(0, 11), (37, 2), (76, 11), (125, 3)]),
]


def trace_diagram(x, y, c, index):
    """A subtle, code-inspired connection drawn along four different circuit shapes."""
    d, nodes = DIAGRAMS[index]
    color = c["gold"]
    delay = round(index*.65, 2)
    parts = [f'<g transform="translate({x} {y})" fill="none" stroke="{color}" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round">']
    parts.append(f'<path d="{d}" opacity=".36"/>')
    for nx, ny in nodes:
        parts.append(f'<circle cx="{nx}" cy="{ny}" r="2.1" fill="{color}" opacity=".58" stroke="none"/>')
    parts.append(
        f'<path class="motion" d="{d}" stroke-width="1.8" pathLength="100" stroke-dasharray="19 81" stroke-dashoffset="100" opacity="0">'
        f'<animate attributeName="stroke-dashoffset" values="100;100;0;-20;-20" keyTimes="0;.08;.65;.78;1" dur="5.7s" begin="{delay}s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0;0;.92;0;0" keyTimes="0;.08;.45;.78;1" dur="5.7s" begin="{delay}s" repeatCount="indefinite"/></path></g>'
    )
    return "".join(parts)


def metronome(x, y, c):
    """A purely visual, slow metronome beside the contribution section."""
    color = c["gold"]
    return (
        f'<g transform="translate({x} {y})" stroke="{color}" fill="none" stroke-linecap="round">'
        f'<path d="M-30 32H30L15 -33H-15Z" stroke-width="1.15" opacity=".45"/>'
        f'<path d="M-22 25H22" stroke-width=".8" opacity=".38"/>'
        f'<path d="M0 26V-23" stroke-width="1.2" opacity=".45"/>'
        f'<g class="motion" transform="rotate(-18 0 25)" opacity=".85">'
        f'<animateTransform attributeName="transform" type="rotate" values="-22 0 25;22 0 25;-22 0 25" keyTimes="0;.5;1" dur="3.4s" repeatCount="indefinite"/>'
        f'<path d="M0 25V-34" stroke-width="1.6"/><rect x="-3.5" y="-20" width="7" height="11" rx="1" fill="{color}" stroke="none"/></g></g>'
    )


def closing_motion(x, y, width, c):
    return (static_staff(x, y, width, c) + note(x+width/2, y+10, c)
            + ink(x, y+10, width, c, .3))


JOURNEY = [
    ("AGE 17", "First lines of code", ["Started programming with Java."]),
    ("2025", "UEMG · Information Systems", ["Began studying Information Systems in Passos."]),
    ("NOV 2025", "CroSoften · Frontend Developer", ["Worked with Angular, authentication, role-based access,", "dashboards and administrative interfaces."]),
    ("JAN 2026", "Prefeitura de Passos · IT Support Intern", ["Gained hands-on experience with technical support,", "troubleshooting and IT operations."]),
    ("2026", "UFU · Information Systems", ["Studying computing fundamentals, algorithms", "and software engineering."]),
    ("ALONG THE WAY", "Independent Full Stack Development", ["Built web applications, APIs and management interfaces."]),
]


def journey(y, c):
    parts = [chapter(y, "The Journey", "Education & professional experience", c, 98)]
    top = y+CHAPTER_HEIGHT
    h = 746
    parts.append(panel(top, h, c))
    for i, (period, title, lines) in enumerate(JOURNEY):
        row = top+33+i*113
        parts.append(measure_wash(38, row+8, 884, 95, c, i))
        parts.append(txt(52, row+26, period, c["gold"], 16, font_weight="700", letter_spacing="1.2"))
        parts.append(score_playhead(52, row+45, 169, c, i))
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
    parts = [chapter(y, "The Instruments", "Technical repertoire", c, 90)]
    top = y+CHAPTER_HEIGHT
    h = 464
    parts.append(panel(top, h, c))
    for i, (name, lines) in enumerate(TECH):
        row = top+25+i*106
        parts.append(txt(52, row+42, name, c["fg"], 33, SERIF))
        for j, line in enumerate(lines):
            parts.append(txt(320, row+34+j*30, line, c["fg"], 24))
        parts.append(chord_wave(52, row+77, c, i))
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
    parts = [chapter(y, "In Progress", "What I'm working on", c, 98)]
    top = y+CHAPTER_HEIGHT
    h = 346
    parts.append(panel(top, h, c))
    parts.append(f'<path d="M480 {top+38}V{top+h-38} M52 {top+177}H908" stroke="{c["rule"]}" stroke-width=".8"/>')
    for i, (name, lines) in enumerate(FOCUS):
        x = 52 + (i%2)*454
        row = top+30+(i//2)*155
        parts.append(txt(x, row+35, name, c["fg"], 33, SERIF))
        for j, line in enumerate(lines):
            parts.append(txt(x, row+72+j*28, line, c["muted"], 20.5))
        parts.append(trace_diagram(x, row+109, c, i))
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
    parts = [chapter(y, "The Rhythm", "GitHub activity & language repertoire", c, 98)]
    top = y+CHAPTER_HEIGHT
    h = 681
    parts.append(metronome(875, y+94, c))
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
    # Use only the original hero, then rebuild the opening chapter with the rest.
    hero = intro.split("<!-- Editorial transition:", 1)[0]
    if hero == intro:
        raise ValueError("Unexpected introduction structure")
    hero = hero.replace('font-size="80" letter-spacing="-2.9"', 'font-size="73" letter-spacing="-2.4"', 1)
    hero = hero.replace('values="0;0;.42;.10;0" keyTimes="0;.09;.22;.45;1"', 'values="0;0;.60;.20;0" keyTimes="0;.065;.12;.32;1"')
    story_svg, y = story(450, c, intro)
    segments = [hero_motion(c), story_svg]
    for render in (journey, instruments, progress):
        graphic, y = render(y, c)
        segments.append(graphic)
    graphic, y = rhythm(y, theme, c, assets)
    segments.append(graphic)
    segments.append(closing_motion(350, y+38, 260, c))
    segments.append(txt(480, y+116, "Always learning. One line, one note at a time.", c["fg"], 27, SERIF, text_anchor="middle", font_style="italic"))
    h = y+157
    # Extend just the main canvas, leaving the piano's internal clipping unchanged.
    intro = hero.replace('height="1194" viewBox="0 0 960 1194"', f'height="{h}" viewBox="0 0 960 {h}"', 1)
    intro = intro.replace(f'<rect width="960" height="1194" fill="{c["bg"]}"/>', f'<rect width="960" height="{h}" fill="{c["bg"]}"/>', 1)
    intro = re.sub(r'<title id="title">.*?</title>', '<title id="title">Wallace Maia — Piano Portfolio</title>', intro, count=1)
    intro = re.sub(r'<desc id="desc">.*?</desc>', '<desc id="desc">Wallace Maia, full-stack developer and pianist. My Story, The Journey, The Instruments, In Progress and The Rhythm. A continuous editorial portfolio with public GitHub activity and statistics.</desc>', intro, count=1)
    page = intro + "\n" + "\n".join(segments) + "\n</svg>\n"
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
