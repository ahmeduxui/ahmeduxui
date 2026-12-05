#!/usr/bin/env python3
"""Render the animated SVG cards used by the ahmeduxui profile README.

The output is intentionally SVG-only: every card carries its own inline CSS,
keyframes, SMIL decoration, and subsetted WOFF data URI so GitHub can display
it through a plain <img> tag. Run with STATIC=1 for screenshot-ready final
frames.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import mimetypes
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
CARDS = ROOT / "cards"
PROFILE_PATH = ROOT / "data" / "profile.json"
CONTRIBUTIONS_PATH = ROOT / "data" / "contributions.json"
FONT_SOURCES = {
    400: ROOT / "fonts" / "Manrope-400.woff2",
    700: ROOT / "fonts" / "Manrope-700.woff2",
}


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def parse_day(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def rgba(hex_colour: str, alpha: float) -> str:
    colour = hex_colour.lstrip("#")
    return f"rgba({int(colour[0:2], 16)},{int(colour[2:4], 16)},{int(colour[4:6], 16)},{alpha})"


def theme_colours(base: dict, theme: str) -> dict:
    """Return a readable light or dark palette derived from the brand colours."""
    if theme == "dark":
        return {
            **base,
            "surface": "#1B1648",
            "deep": "#120F2E",
            "ink": "#FFFFFF",
            "white": "#FFFFFF",
            "muted": "#C9C5EC",
            "lavender": "#C9C5EC",
            "primary": "#8B7BD8",
            "soft": "#3D348B",
            "accent": "#F7B801",
        }
    return {
        **base,
        "surface": "#FFFFFF",
        "deep": "#F4F3FB",
        "ink": "#231D57",
        "white": "#231D57",
        "muted": "#5A5590",
        "lavender": "#6E68A6",
        "primary": "#3D348B",
        "soft": "#E7E4F6",
        "accent": "#B88700",
    }


def prepare_fonts(glyph_text: str) -> dict[int, str]:
    """Subset brand font sources to WOFF and return base64 payloads."""
    executable = shutil.which("pyftsubset")
    if executable:
        command = [executable]
    else:
        command = [sys.executable, "-m", "fontTools.subset"]

    payloads: dict[int, str] = {}
    with tempfile.TemporaryDirectory(prefix="profile-fonts-") as temp_dir:
        for weight, source in FONT_SOURCES.items():
            if not source.exists():
                continue
            output = Path(temp_dir) / f"manrope-{weight}.woff"
            try:
                subprocess.run(
                    command
                    + [
                        str(source),
                        f"--output-file={output}",
                        "--flavor=woff",
                        f"--text={glyph_text}",
                        "--layout-features=*",
                        "--name-IDs=0,1,2,4,6",
                    ],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                    text=True,
                )
            except (OSError, subprocess.CalledProcessError):
                continue
            payloads[weight] = base64.b64encode(output.read_bytes()).decode("ascii")
    if not payloads:
        # Keep local renders self-contained when fontTools is not installed.
        # Existing generated cards are a safe source for the already-subsetted
        # brand fonts; CI installs fontTools and will regenerate them normally.
        import re

        pattern = re.compile(
            r"font-weight:(?P<weight>400|700);[^}]*"
            r"src:url\(data:font/woff;base64,(?P<payload>[A-Za-z0-9+/=]+)\)"
        )
        for existing in CARDS.glob("*.svg"):
            for match in pattern.finditer(existing.read_text(encoding="utf-8")):
                payloads.setdefault(int(match.group("weight")), match.group("payload"))
            if len(payloads) == len(FONT_SOURCES):
                break
    return payloads


def local_or_remote_image(source: str) -> str:
    """Return an image URL or a local file as an inline data URI."""
    path = Path(source)
    if not path.is_absolute():
        path = ROOT / path
    if path.exists():
        mime = mimetypes.guess_type(path.name)[0] or "image/png"
        return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"
    return source


def style_block(colours: dict, fonts: dict[int, str], static: bool) -> str:
    font_faces = ""
    for weight, payload in fonts.items():
        font_faces += (
            f"@font-face{{font-family:'Manrope';font-style:normal;"
            f"font-weight:{weight};src:url(data:font/woff;base64,{payload}) format('woff')}}"
        )
    motion = "" if static else """
      @keyframes enter{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:translateY(0)}}
      @keyframes rise{from{transform:scaleY(.04);transform-origin:center bottom}to{transform:scaleY(1);transform-origin:center bottom}}
      @keyframes draw{from{stroke-dashoffset:1000}to{stroke-dashoffset:0}}
      @keyframes glow{0%,100%{opacity:.28}50%{opacity:.8}}
      .reveal{animation:enter .7s cubic-bezier(.2,.8,.2,1) both}
      .rise{animation:rise .8s cubic-bezier(.2,.8,.2,1) both}
      .draw{stroke-dasharray:1000;animation:draw 1.4s ease-out both}
      .glow{animation:glow 2.4s ease-in-out infinite}
    """
    return f"""<style>
      {font_faces}
      text{{font-family:'Manrope',Arial,sans-serif}}
      .ink{{fill:{colours['ink']}}}.white{{fill:{colours['white']}}}.muted{{fill:{colours['muted']}}}
      .primary{{fill:{colours['primary']}}}.accent,.gold{{fill:{colours['accent']}}}
      .stroke-primary{{stroke:{colours['primary']}}}.stroke-soft{{stroke:{colours['soft']}}}
      {motion}
      @media(prefers-reduced-motion:reduce){{
        *,*::before,*::after{{animation-duration:.001ms!important;animation-iteration-count:1!important;animation-delay:0s!important;scroll-behavior:auto!important}}
        .motion-decor{{display:none!important}}
      }}
    </style>"""


def svg_start(width: int, height: int, label: str, colours: dict, fonts: dict[int, str], static: bool) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{esc(label)}">'
        f"{style_block(colours, fonts, static)}"
    )


def card_bg(width: int, height: int, colours: dict, fill: str | None = None) -> str:
    return (
        f'<rect width="{width}" height="{height}" rx="24" fill="{fill or colours["surface"]}"/>'
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="23" fill="none" stroke="{rgba(colours["primary"], .16)}"/>'
    )


def write_card(name: str, content: str) -> None:
    CARDS.mkdir(parents=True, exist_ok=True)
    (CARDS / name).write_text(content, encoding="utf-8")


def render_hero(profile: dict, colours: dict, fonts: dict[int, str], static: bool, theme: str) -> None:
    width, height = 1200, 360
    svg = [svg_start(width, height, f"{profile['name']} — {profile['headline']}", colours, fonts, static)]
    svg.append(card_bg(width, height, colours, colours["deep"]))
    svg.append(f'<circle class="motion-decor glow" cx="1030" cy="-10" r="180" fill="{rgba(colours["accent"], .14)}"/>')
    svg.append(f'<circle class="motion-decor" cx="1130" cy="315" r="120" fill="{rgba(colours["primary"], .36)}"><animate attributeName="r" values="112;126;112" dur="4s" repeatCount="indefinite"/></circle>')
    svg.append(f'<text class="muted reveal" x="58" y="54" font-size="12" font-weight="700" letter-spacing="2.2" style="animation-delay:.06s">PRODUCT DESIGNER · 7+ YEARS</text>')
    svg.append(f'<text class="muted reveal" x="820" y="54" font-size="12" font-weight="700" letter-spacing="1.8" text-anchor="end" style="animation-delay:.1s">CAIRO · REMOTE OR ON-SITE</text>')
    svg.append(f'<line x1="58" y1="72" x2="862" y2="72" stroke="{rgba(colours["white"], .18)}"/>')
    svg.append(f'<text class="white reveal" x="58" y="150" font-size="50" font-weight="700" letter-spacing="-1.8" style="animation-delay:.18s">I turn</text>')
    svg.append(f'<rect class="accent reveal" x="205" y="113" width="58" height="34" rx="17" style="animation-delay:.22s"/><circle class="reveal" cx="246" cy="130" r="12" fill="#FFFFFF" style="animation-delay:.25s"/>')
    svg.append(f'<text class="white reveal" x="280" y="150" font-size="50" font-weight="700" letter-spacing="-1.8" style="animation-delay:.28s">complex workflows</text>')
    svg.append(f'<text class="white reveal" x="58" y="214" font-size="50" font-weight="700" letter-spacing="-1.8" style="animation-delay:.34s">into products that</text>')
    svg.append(f'<rect class="accent reveal" x="510" y="176" width="145" height="54" rx="13" style="animation-delay:.4s"/><text class="white reveal" x="527" y="214" font-size="40" font-weight="700" letter-spacing="-1.2" style="animation-delay:.43s">convert.</text>')
    svg.append(f'<text class="muted reveal" x="58" y="270" font-size="15" style="animation-delay:.48s;fill:{colours["lavender"]}">{esc(profile["subline"])}</text>')
    svg.append(f'<text class="muted reveal" x="58" y="316" font-size="14" style="animation-delay:.54s;fill:{colours["lavender"]}">{esc(urlparse(profile["website"]).netloc)} ↗</text>')
    portrait = profile.get("portrait")
    if portrait:
        image_source = local_or_remote_image(portrait)
        svg.append('<defs><clipPath id="avatar"><circle cx="1010" cy="174" r="92"/></clipPath></defs>')
        svg.append(f'<circle class="reveal" cx="1010" cy="174" r="103" fill="{colours["accent"]}" style="animation-delay:.18s"/>')
        svg.append(f'<circle class="reveal" cx="1010" cy="174" r="96" fill="{colours["deep"]}" style="animation-delay:.22s"/>')
        svg.append(f'<image class="reveal" href="{esc(image_source)}" x="918" y="82" width="184" height="184" preserveAspectRatio="xMidYMid slice" clip-path="url(#avatar)" style="animation-delay:.3s"/>')
    else:
        svg.append(f'<text class="accent" x="946" y="188" font-size="88" font-weight="700">AZ</text>')
    svg.append("</svg>")
    write_card(f"hero-{theme}.svg", "".join(svg))


def render_link(link: dict, index: int, profile: dict, colours: dict, fonts: dict[int, str], static: bool, theme: str) -> None:
    width, height = 380, 188
    slug = link["slug"]
    svg = [svg_start(width, height, f"{link['title']} — {link['detail']}", colours, fonts, static)]
    svg.append(card_bg(width, height, colours))
    svg.append(f'<rect class="motion-decor" x="302" y="-42" width="120" height="120" rx="32" transform="rotate(28 302 -42)" fill="{rgba(colours["accent"], .18)}"><animateTransform attributeName="transform" type="rotate" values="28 302 -42;38 302 -42;28 302 -42" dur="7s" repeatCount="indefinite"/></rect>')
    svg.append(f'<text class="gold reveal" x="28" y="34" font-size="12" font-weight="700" letter-spacing="2.4" style="animation-delay:{index * .08:.2f}s">{esc(link["eyebrow"])}</text>')
    svg.append(f'<text class="ink reveal" x="28" y="82" font-size="26" font-weight="700" style="animation-delay:{index * .08 + .08:.2f}s">{esc(link["title"])}</text>')
    svg.append(f'<text class="muted reveal" x="28" y="114" font-size="14" style="animation-delay:{index * .08 + .16:.2f}s">{esc(link["detail"])}</text>')
    svg.append(f'<text class="primary reveal" x="28" y="158" font-size="14" font-weight="700" style="animation-delay:{index * .08 + .24:.2f}s">{esc(urlparse(link["href"]).netloc)} ↗</text>')
    svg.append(f'<circle class="primary reveal" cx="334" cy="142" r="17" style="animation-delay:{index * .08 + .3:.2f}s"/><text class="accent" x="327" y="149" font-size="18" font-weight="700">↗</text>')
    svg.append("</svg>")
    write_card(f"link-{slug}-{theme}.svg", "".join(svg))


def contribution_stats(contributions: dict) -> tuple[dict[str, int], list[tuple[date, int]], int, int, tuple[date, int]]:
    day_map = {parse_day(item["date"]): int(item.get("count", 0)) for item in contributions.get("days", [])}
    as_of = parse_day(contributions.get("as_of", date.today().isoformat()))
    start = as_of - timedelta(days=364)
    full_days = [(start + timedelta(days=offset), day_map.get(start + timedelta(days=offset), 0)) for offset in range(365)]
    months: dict[str, int] = {}
    for offset in range(11, -1, -1):
        month = (as_of.replace(day=1) - timedelta(days=offset * 31)).replace(day=1)
        key = month.strftime("%Y-%m")
        months[key] = 0
    for current, count in full_days:
        key = current.strftime("%Y-%m")
        if key in months:
            months[key] += count
    longest = current_streak = 0
    for _, count in full_days:
        if count:
            current_streak += 1
            longest = max(longest, current_streak)
        else:
            current_streak = 0
    busiest = max(full_days, key=lambda item: item[1], default=(as_of, 0))
    active_days = sum(1 for _, count in full_days if count)
    return months, full_days, longest, active_days, busiest


def render_contributions(contributions: dict, colours: dict, fonts: dict[int, str], static: bool, theme: str) -> None:
    width, height = 1200, 420
    months, _, streak, active_days, busiest = contribution_stats(contributions)
    max_month = max(months.values(), default=1) or 1
    svg = [svg_start(width, height, "Contribution summary", colours, fonts, static), card_bg(width, height, colours)]
    svg.append(f'<text class="gold reveal" x="42" y="45" font-size="13" font-weight="700" letter-spacing="3">GITHUB CONTRIBUTIONS / LAST 12 MONTHS</text>')
    svg.append(f'<text class="ink reveal" x="42" y="92" font-size="32" font-weight="700" style="animation-delay:.08s">A steady practice beats a loud streak.</text>')
    stats = [("STREAK", f"{streak} days"), ("ACTIVE DAYS", str(active_days)), ("BUSIEST DAY", f"{busiest[1]} commits")]
    for index, (label, value) in enumerate(stats):
        x = 42 + index * 148
        svg.append(f'<rect class="reveal" x="{x}" y="122" width="132" height="66" rx="13" fill="{colours["soft"]}" style="animation-delay:{.14 + index * .07:.2f}s"/>')
        svg.append(f'<text class="gold" x="{x + 14}" y="143" font-size="10" font-weight="700" letter-spacing="1.4">{label}</text>')
        svg.append(f'<text class="primary" x="{x + 14}" y="171" font-size="20" font-weight="700">{esc(value)}</text>')
    chart_x, chart_y, chart_w, chart_h = 545, 128, 590, 170
    svg.append(f'<line x1="{chart_x}" y1="{chart_y + chart_h}" x2="{chart_x + chart_w}" y2="{chart_y + chart_h}" stroke="{rgba(colours["primary"], .2)}"/>')
    values = list(months.items())
    bar_width = 30
    gap = (chart_w - len(values) * bar_width) / (len(values) - 1)
    for index, (key, value) in enumerate(values):
        x = chart_x + index * (bar_width + gap)
        bar_h = max(6, value / max_month * (chart_h - 28))
        y = chart_y + chart_h - bar_h
        svg.append(f'<rect class="primary rise" x="{x:.1f}" y="{y:.1f}" width="{bar_width}" height="{bar_h:.1f}" rx="10" style="animation-delay:{.16 + index * .045:.2f}s"/>')
        svg.append(f'<text class="muted" x="{x + bar_width / 2:.1f}" y="{chart_y + chart_h + 24}" text-anchor="middle" font-size="10">{key[5:]}</text>')
        if value:
            svg.append(f'<text class="primary" x="{x + bar_width / 2:.1f}" y="{y - 8:.1f}" text-anchor="middle" font-size="11" font-weight="700">{value}</text>')
    svg.append(f'<text class="muted" x="42" y="254" font-size="13">Most active on {busiest[0].strftime("%b %-d, %Y")}.</text>')
    svg.append(f'<text class="gold" x="42" y="330" font-size="12" font-weight="700" letter-spacing="2">SMALL ITERATIONS / BIG MOMENTUM</text>')
    svg.append(f'<path class="motion-decor" d="M42 354 C 180 315, 300 390, 450 342 S 740 330, 1130 356" fill="none" stroke="{colours["accent"]}" stroke-width="2" opacity=".5"><animate attributeName="stroke-dashoffset" from="0" to="-180" dur="5s" repeatCount="indefinite"/></path>')
    svg.append("</svg>")
    write_card(f"contributions-{theme}.svg", "".join(svg))


def render_repo(repo: dict, index: int, profile: dict, colours: dict, fonts: dict[int, str], static: bool, theme: str) -> None:
    width, height = 1200, 250
    svg = [svg_start(width, height, f"Featured repository {repo['name']}", colours, fonts, static), card_bg(width, height, colours)]
    svg.append(f'<rect x="0" y="0" width="9" height="250" rx="4" fill="{colours["accent"]}"/>')
    svg.append(f'<text class="gold reveal" x="42" y="40" font-size="12" font-weight="700" letter-spacing="2.6" style="animation-delay:{.3 + index * .12:.2f}s">FEATURED REPOSITORY / {esc(repo["language"].upper())}</text>')
    svg.append(f'<text class="ink reveal" x="42" y="87" font-size="31" font-weight="700" style="animation-delay:{.38 + index * .12:.2f}s">{esc(repo["name"])}</text>')
    svg.append(f'<text class="muted reveal" x="42" y="126" font-size="15" style="animation-delay:{.46 + index * .12:.2f}s">{esc(repo["description"])}</text>')
    stats = [("LANGUAGE", repo["language"]), ("STARS", str(repo.get("stars", 0))), ("FORKS", str(repo.get("forks", 0)))]
    for stat_index, (label, value) in enumerate(stats):
        x = 42 + stat_index * 146
        svg.append(f'<text class="gold" x="{x}" y="178" font-size="10" font-weight="700" letter-spacing="1.2">{label}</text>')
        svg.append(f'<text class="primary" x="{x}" y="202" font-size="16" font-weight="700">{esc(value)}</text>')
    svg.append(f'<rect class="primary reveal" x="960" y="174" width="185" height="44" rx="22" style="animation-delay:{.55 + index * .12:.2f}s"/>')
    svg.append(f'<text class="white" x="1052" y="202" text-anchor="middle" font-size="14" font-weight="700">View repository ↗</text>')
    svg.append("</svg>")
    write_card(f"repo-{repo['slug']}-{theme}.svg", "".join(svg))


def render_graph(contributions: dict, colours: dict, fonts: dict[int, str], static: bool, theme: str) -> None:
    width, height = 1200, 300
    _, full_days, _, _, _ = contribution_stats(contributions)
    day_map = dict(full_days)
    start = full_days[0][0]
    start -= timedelta(days=(start.weekday() + 1) % 7)
    weeks = []
    current = start
    while current <= full_days[-1][0]:
        weeks.append([day_map.get(current + timedelta(days=offset), 0) for offset in range(7)])
        current += timedelta(days=7)
    max_count = max((max(week) for week in weeks), default=1) or 1
    if theme == "dark":
        palette = ["#2A2453", "#3D348B", "#5D4F9E", "#8B7BD8", colours["accent"]]
    else:
        palette = [colours["soft"], "#D2CBE9", "#A9A0D5", "#6D62B2", colours["primary"]]
    svg = [svg_start(width, height, "Contribution graph", colours, fonts, static), card_bg(width, height, colours, colours["deep"])]
    svg.append('<text class="accent reveal" x="42" y="46" font-size="13" font-weight="700" letter-spacing="3">CONTRIBUTION CONSTELLATION</text>')
    svg.append(f'<text class="white reveal" x="42" y="89" font-size="30" font-weight="700" style="animation-delay:.08s">Every square is a small signal of momentum.</text>')
    grid_x, grid_y, cell, gap = 42, 126, 13, 4
    for week_index, week in enumerate(weeks):
        for day_index, count in enumerate(week):
            if count == 0:
                level = 0
            elif count >= max_count * .75:
                level = 4
            elif count >= max_count * .5:
                level = 3
            elif count >= max_count * .25:
                level = 2
            else:
                level = 1
            x = grid_x + week_index * (cell + gap)
            y = grid_y + day_index * (cell + gap)
            delay = .12 + (week_index * 7 + day_index) * .004
            svg.append(f'<rect class="reveal" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{palette[level]}" style="animation-delay:{delay:.3f}s"/>')
    svg.append(f'<text class="muted" x="42" y="270" font-size="11" style="fill:{colours["lavender"]}">LESS</text>')
    for idx, colour in enumerate(palette):
        svg.append(f'<rect x="{82 + idx * 22}" y="261" width="13" height="13" rx="3" fill="{colour}"/>')
    svg.append(f'<text class="muted" x="205" y="270" font-size="11" style="fill:{colours["lavender"]}">MORE</text>')
    svg.append(f'<circle class="motion-decor glow" cx="1132" cy="66" r="5" fill="{colours["accent"]}"/><circle class="motion-decor" cx="1160" cy="72" r="2.5" fill="{colours["accent"]}"><animate attributeName="opacity" values=".2;1;.2" dur="2.2s" repeatCount="indefinite"/></circle>')
    svg.append("</svg>")
    write_card(f"graph-{theme}.svg", "".join(svg))


def all_glyphs(profile: dict, contributions: dict) -> str:
    chunks = [json.dumps(profile, ensure_ascii=False), json.dumps(contributions, ensure_ascii=False), "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 /—·↗.,:;+-"]
    return "".join(chunks)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--static", action="store_true", help="Render final frames without motion")
    parser.add_argument("--profile", type=Path, default=PROFILE_PATH)
    parser.add_argument("--contributions", type=Path, default=CONTRIBUTIONS_PATH)
    args = parser.parse_args()
    static = args.static or os.environ.get("STATIC") == "1"
    profile = load_json(args.profile)
    contributions = load_json(args.contributions)
    fonts = prepare_fonts(all_glyphs(profile, contributions))
    for theme in ("light", "dark"):
        colours = theme_colours(profile["brand"], theme)
        render_hero(profile, colours, fonts, static, theme)
        for index, link in enumerate(profile["links"]):
            render_link(link, index, profile, colours, fonts, static, theme)
        render_contributions(contributions, colours, fonts, static, theme)
        for index, repo in enumerate(profile["featured_repos"]):
            render_repo(repo, index, profile, colours, fonts, static, theme)
        render_graph(contributions, colours, fonts, static, theme)
    print(f"Rendered {len(list(CARDS.glob('*.svg')))} cards in {CARDS}")


if __name__ == "__main__":
    main()
