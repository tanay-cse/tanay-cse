#!/usr/bin/env python3
"""
Fetch real public GitHub contribution calendar for a user and render
matching dark/light 16-bit console SVGs (zero fabricated metrics, zero <script>).

Usage:
    py scripts/generate_contribution_table.py [username]
"""

from __future__ import annotations

import datetime as dt
import html
import re
import sys
import urllib.request
from pathlib import Path
from typing import Dict, List, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
SVG_FONT = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', monospace"

THEMES: Dict[str, Dict[str, str]] = {
    "dark": {
        "outer": "#0B1120",
        "panel": "#111827",
        "header": "#1E293B",
        "border": "#334155",
        "inner_bg": "#0F172A",
        "text": "#E6EDF3",
        "muted": "#8B949E",
        "dim": "#4E5B6B",
        "accent": "#00E5A0",
        "rail_bg": "#064E3B",
        "amber": "#FFB454",
        "teal": "#14B8A6",
        "l0": "#161B22",
        "l1": "#0D4429",
        "l2": "#006D32",
        "l3": "#14B8A6",
        "l4": "#00E5A0",
        "cell_stroke": "#0B1120",
    },
    "light": {
        "outer": "#F6F8FA",
        "panel": "#FFFFFF",
        "header": "#F0F3F6",
        "border": "#D0D7DE",
        "inner_bg": "#F6F8FA",
        "text": "#1F2328",
        "muted": "#57606A",
        "dim": "#6E7781",
        "accent": "#008A60",
        "rail_bg": "#D1FAE5",
        "amber": "#D97706",
        "teal": "#0F766E",
        "l0": "#EBEDF0",
        "l1": "#9BE9A8",
        "l2": "#40C463",
        "l3": "#14B8A6",
        "l4": "#008A60",
        "cell_stroke": "#FFFFFF",
    },
}


def fetch_contributions(username: str) -> Tuple[List[Tuple[dt.date, int]], str]:
    url = f"https://github.com/users/{username}/contributions"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; tanay-cse-profile-sync/1.0)"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read().decode("utf-8", errors="replace")

    matches = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="([0-4])"', raw)
    if not matches:
        raise RuntimeError(f"No contribution cells found for user '{username}'.")

    # Deduplicate by date and sort chronologically
    by_date: Dict[dt.date, int] = {}
    for date_str, lvl_str in matches:
        d = dt.date.fromisoformat(date_str)
        by_date[d] = int(lvl_str)

    cells = sorted(by_date.items(), key=lambda item: item[0])

    h2_match = re.search(r"<h2[^>]*>([\s\S]*?)</h2>", raw)
    heading = ""
    if h2_match:
        heading = re.sub(r"<[^>]+>", "", h2_match.group(1))
        heading = re.sub(r"\s+", " ", heading).strip()

    return cells, heading


def compute_stats(cells: List[Tuple[dt.date, int]]) -> Dict[str, int]:
    active_days = sum(1 for _, lvl in cells if lvl > 0)
    longest_streak = 0
    current = 0
    prev_date: dt.date | None = None
    for d, lvl in cells:
        if lvl > 0:
            if prev_date is not None and (d - prev_date).days == 1:
                current += 1
            else:
                current = 1
            if current > longest_streak:
                longest_streak = current
        else:
            current = 0
        prev_date = d

    return {
        "total_days": len(cells),
        "active_days": active_days,
        "longest_streak": longest_streak,
    }


def render_svg(
    username: str,
    cells: List[Tuple[dt.date, int]],
    heading: str,
    theme_name: str,
) -> str:
    t = THEMES[theme_name]
    W, H = 1000, 268
    stats = compute_stats(cells)

    # Grid layout: GitHub rows are Sun (0) .. Sat (6)
    first_date = cells[0][0]
    first_col_sun = first_date - dt.timedelta(days=(first_date.weekday() + 1) % 7)

    cell_size = 13
    gap = 3
    step = cell_size + gap
    grid_x = 94
    grid_y = 92

    level_colors = [t["l0"], t["l1"], t["l2"], t["l3"], t["l4"]]

    rects: List[str] = []
    month_labels: List[str] = []
    seen_months: set[Tuple[int, int]] = set()
    max_col = 0

    for d, lvl in cells:
        delta_days = (d - first_col_sun).days
        col = delta_days // 7
        row = delta_days % 7
        if col > max_col:
            max_col = col
        cx = grid_x + col * step
        cy = grid_y + row * step
        fill = level_colors[lvl]
        rects.append(
            f'<rect x="{cx}" y="{cy}" width="{cell_size}" height="{cell_size}" '
            f'rx="2" ry="2" fill="{fill}" stroke="{t["cell_stroke"]}" stroke-width="0.6">'
            f'<title>{d.isoformat()} — Level {lvl}</title></rect>'
        )

        # Month label at the first week containing that month (avoid cramped col 0 if <4 days)
        ym = (d.year, d.month)
        if ym not in seen_months and d.day <= 7:
            seen_months.add(ym)
            month_labels.append(
                f'<text x="{cx}" y="{grid_y - 9}" fill="{t["muted"]}" '
                f'font-family="{SVG_FONT}" font-size="10.5" font-weight="600">{d.strftime("%b")}</text>'
            )

    grid_w = (max_col + 1) * step - gap
    grid_h = 7 * step - gap

    # Extract total number text cleanly from GitHub's own heading
    total_label = heading if heading else f"Public activity for {username}"
    total_label_esc = html.escape(total_label)
    range_label = f"{cells[0][0].isoformat()} to {cells[-1][0].isoformat()}"

    # Day labels (Mon, Wed, Fri)
    day_labels = [
        (1, "Mon"),
        (3, "Wed"),
        (5, "Fri"),
    ]
    day_labels_xml = "\n  ".join(
        f'<text x="{grid_x - 10}" y="{grid_y + r * step + 10}" text-anchor="end" '
        f'fill="{t["dim"]}" font-family="{SVG_FONT}" font-size="10">{lbl}</text>'
        for r, lbl in day_labels
    )

    # Legend (Less [][][][][] More)
    leg_x = grid_x + grid_w - 92
    leg_y = grid_y + grid_h + 18
    legend_xml = [
        f'<text x="{leg_x - 8}" y="{leg_y + 10}" text-anchor="end" fill="{t["dim"]}" font-family="{SVG_FONT}" font-size="10">Less</text>'
    ]
    for idx, col in enumerate(level_colors):
        legend_xml.append(
            f'<rect x="{leg_x + idx * 15}" y="{leg_y}" width="11" height="11" rx="2" ry="2" fill="{col}" stroke="{t["border"]}" stroke-width="0.5"/>'
        )
    legend_xml.append(
        f'<text x="{leg_x + 5 * 15 + 4}" y="{leg_y + 10}" fill="{t["dim"]}" font-family="{SVG_FONT}" font-size="10">More</text>'
    )

    brackets = (
        f'<path d="M 8 20 V 8 H 20 M {W-20} 8 H {W-8} V 20 '
        f'M 8 {H-20} V {H-8} H 20 M {W-20} {H-8} H {W-8} V {H-20}" '
        f'fill="none" stroke="{t["accent"]}" stroke-width="2" shape-rendering="crispEdges"/>'
    )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="GitHub contribution calendar for {html.escape(username)}: {total_label_esc}">
  <defs>
    <clipPath id="grid-clip">
      <rect x="{grid_x - 2}" y="{grid_y - 2}" width="{grid_w + 4}" height="{grid_h + 4}"/>
    </clipPath>
    <style>
      .pulse {{ animation: pulse 2.2s ease-in-out infinite; }}
      .rail-sweep {{ animation: sweep 5.5s linear infinite; }}
      .scan {{ animation: gscan 7s linear infinite; }}
      @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.4; }} }}
      @keyframes sweep {{ 0% {{ transform: translateX(0px); }} 100% {{ transform: translateX(800px); }} }}
      @keyframes gscan {{ 0% {{ transform: translateX(-16px); opacity: 0; }} 8% {{ opacity: 0.45; }} 92% {{ opacity: 0.45; }} 100% {{ transform: translateX({grid_w + 16}px); opacity: 0; }} }}
      @media (prefers-reduced-motion: reduce) {{
        .pulse, .rail-sweep, .scan {{ animation: none; }}
      }}
    </style>
  </defs>

  <rect x="0" y="0" width="{W}" height="{H}" fill="{t['outer']}" shape-rendering="crispEdges"/>
  <rect x="8" y="8" width="{W-16}" height="{H-16}" fill="{t['panel']}" stroke="{t['border']}" stroke-width="2" shape-rendering="crispEdges"/>
  <rect x="10" y="10" width="{W-20}" height="28" fill="{t['header']}" shape-rendering="crispEdges"/>
  <line x1="10" y1="38" x2="{W-10}" y2="38" stroke="{t['border']}" stroke-width="1"/>
  <rect x="20" y="20" width="8" height="8" fill="{t['accent']}" class="pulse" shape-rendering="crispEdges"/>
  <rect x="33" y="20" width="8" height="8" fill="{t['amber']}" shape-rendering="crispEdges"/>
  <rect x="46" y="20" width="8" height="8" fill="{t['teal']}" shape-rendering="crispEdges"/>
  <text x="64" y="28" fill="{t['text']}" font-family="{SVG_FONT}" font-size="12" font-weight="700" letter-spacing="1.2">CONTRIBUTION TABLE // GITHUB.COM/{html.escape(username.upper())}</text>
  <text x="{W-24}" y="28" text-anchor="end" fill="{t['muted']}" font-family="{SVG_FONT}" font-size="10.5">{range_label}</text>
  <line x1="10" y1="9" x2="{W-10}" y2="9" stroke="{t['rail_bg']}" stroke-width="2"/>
  <line x1="10" y1="9" x2="180" y2="9" stroke="{t['accent']}" stroke-width="2" class="rail-sweep"/>
  {brackets}

  <!-- Summary Telemetry Strip (Real GitHub Calendar Data Only) -->
  <text x="28" y="61" fill="{t['accent']}" font-family="{SVG_FONT}" font-size="12.5" font-weight="700">{total_label_esc}</text>
  <text x="{W-28}" y="61" text-anchor="end" fill="{t['muted']}" font-family="{SVG_FONT}" font-size="11">ACTIVE DAYS: <tspan fill="{t['text']}" font-weight="700">{stats['active_days']}</tspan>   ·   LONGEST STREAK: <tspan fill="{t['amber']}" font-weight="700">{stats['longest_streak']}d</tspan>   ·   SOURCE: <tspan fill="{t['teal']}" font-weight="700">PUBLIC CALENDAR</tspan></text>

  <!-- Inner Grid Container -->
  <rect x="28" y="72" width="{W-56}" height="174" fill="{t['inner_bg']}" stroke="{t['border']}" stroke-width="1" shape-rendering="crispEdges"/>

  <!-- Month & Day Labels -->
  {"".join(month_labels)}
  {day_labels_xml}

  <!-- Contribution Squares -->
  <g shape-rendering="crispEdges">
    {"".join(rects)}
  </g>

  <!-- Subtle Radar Scan Sweep -->
  <g clip-path="url(#grid-clip)">
    <rect x="{grid_x}" y="{grid_y}" width="3" height="{grid_h}" fill="{t['accent']}" class="scan"/>
  </g>

  <!-- Footer Note & Legend -->
  <text x="{grid_x}" y="{leg_y + 10}" fill="{t['dim']}" font-family="{SVG_FONT}" font-size="10">Synced daily from public GitHub activity via GitHub Actions.</text>
  {"".join(legend_xml)}
</svg>
"""
    return svg


def main() -> None:
    username = sys.argv[1] if len(sys.argv) > 1 else "tanay-cse"
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Fetching public contribution calendar for '{username}'...")
    cells, heading = fetch_contributions(username)
    stats = compute_stats(cells)
    print(f"  Heading: {heading}")
    print(f"  Range: {cells[0][0].isoformat()} -> {cells[-1][0].isoformat()} ({stats['total_days']} days)")
    print(f"  Active days: {stats['active_days']} | Longest streak: {stats['longest_streak']}d")

    for theme_name in ("dark", "light"):
        out_path = ASSETS_DIR / f"contribution-table-{theme_name}.svg"
        svg = render_svg(username, cells, heading, theme_name)
        out_path.write_text(svg, encoding="utf-8")
        print(f"  Wrote {out_path.name} ({out_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
