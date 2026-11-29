"""통계를 SVG로 그리고, README 구간을 만든다."""

from __future__ import annotations

import math
from datetime import date

from stats import Stats

WEEKDAYS_KO = ["월", "화", "수", "목", "금", "토", "일"]
BUCKET_COLORS = {
    "morning": "hsl(48, 100%, 50%)",
    "day": "hsl(125, 52%, 50%)",
    "evening": "hsl(350, 100%, 50%)",
    "night": "hsl(242, 100%, 65%)",
}
BUCKET_LABELS = [
    ("morning", "아침 06–12"),
    ("day", "낮 12–18"),
    ("evening", "저녁 18–24"),
    ("night", "심야 00–06"),
]

W, H = 400, 260
BG, BORDER, TEXT, MUTED = "#ffffff", "#d0d7de", "#1f2328", "#656d76"
FONT = "-apple-system, 'Segoe UI', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif"


def hour_color(hour: int) -> str:
    if hour < 6:
        return BUCKET_COLORS["night"]
    if hour < 12:
        return BUCKET_COLORS["morning"]
    if hour < 18:
        return BUCKET_COLORS["day"]
    return BUCKET_COLORS["evening"]


def _frame(title: str, body: str, updated: date) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" font-family="{FONT}">'
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="8" '
        f'fill="{BG}" stroke="{BORDER}"/>'
        f'<text x="20" y="32" font-size="15" font-weight="600" fill="{TEXT}">{title}</text>'
        f"{body}"
        f'<text x="20" y="{H - 16}" font-size="11" fill="{MUTED}">'
        f"공개 레포 기준 · {updated.isoformat()} 갱신</text>"
        "</svg>"
    )


def _polar(cx: float, cy: float, r: float, deg: float) -> str:
    rad = math.radians(deg)
    return f"{cx + r * math.cos(rad):.1f} {cy + r * math.sin(rad):.1f}"


def render_clock(stats: Stats, updated: date) -> str:
    cx, cy, inner, outer = 130, 130, 20, 80
    peak = max(stats.by_hour)
    parts = [f'<circle cx="{cx}" cy="{cy}" r="{outer}" fill="none" stroke="{BORDER}" stroke-dasharray="2 3"/>']
    for h, count in enumerate(stats.by_hour):
        r = inner + (outer - inner) * count / peak if peak else inner
        if r <= inner:
            continue
        a0 = -90 + h * 15 + 1
        a1 = a0 + 13
        parts.append(
            f'<path d="M{_polar(cx, cy, inner, a0)} L{_polar(cx, cy, r, a0)} '
            f'A{r:.1f} {r:.1f} 0 0 1 {_polar(cx, cy, r, a1)} '
            f'L{_polar(cx, cy, inner, a1)} A{inner} {inner} 0 0 0 {_polar(cx, cy, inner, a0)} Z" '
            f'fill="{hour_color(h)}"/>'
        )
    for h in (0, 6, 12, 18):
        x, y = _polar(cx, cy, outer + 11, -90 + h * 15).split()
        parts.append(
            f'<text x="{x}" y="{float(y) + 4:.1f}" font-size="10" text-anchor="middle" '
            f'fill="{MUTED}">{h:02d}</text>'
        )

    lx = 262
    for i, (key, label) in enumerate(BUCKET_LABELS):
        y = 82 + i * 26
        parts.append(f'<rect x="{lx}" y="{y - 10}" width="12" height="12" rx="2" fill="{BUCKET_COLORS[key]}"/>')
        parts.append(f'<text x="{lx + 20}" y="{y}" font-size="12" fill="{TEXT}">{label}</text>')
    peak_label = f"최다 {stats.peak_hour:02d}시" if stats.peak_hour is not None else "최다 -"
    parts.append(f'<text x="{lx}" y="{82 + 4 * 26 + 8}" font-size="14" font-weight="600" fill="{TEXT}">{peak_label}</text>')
    return _frame("커밋 시간대", "".join(parts), updated)


def render_stats_card(stats: Stats, updated: date) -> str:
    rows = [
        ("총 커밋", f"{stats.total:,}", TEXT),
        ("심야 커밋 (00–06시)", f"{stats.night_ratio * 100:.1f}%", BUCKET_COLORS["night"]),
        ("최다 요일", f"{WEEKDAYS_KO[stats.peak_weekday]}요일" if stats.peak_weekday is not None else "-", TEXT),
        ("최다 시간", f"{stats.peak_hour:02d}시" if stats.peak_hour is not None else "-", TEXT),
        ("공개 레포", f"{stats.public_repos}", TEXT),
    ]
    parts = []
    for i, (label, value, color) in enumerate(rows):
        y = 74 + i * 32
        parts.append(f'<text x="20" y="{y}" font-size="13" fill="{MUTED}">{label}</text>')
        parts.append(
            f'<text x="{W - 20}" y="{y}" font-size="16" font-weight="600" text-anchor="end" '
            f'fill="{color}">{value}</text>'
        )
        if i < len(rows) - 1:
            parts.append(f'<line x1="20" y1="{y + 13}" x2="{W - 20}" y2="{y + 13}" stroke="{BORDER}"/>')
    return _frame("커밋 통계", "".join(parts), updated)


STATUSES = ("Done", "Failed", "Running", "Build")


def _cell(text: str) -> str:
    one_line = " ".join(text.split())  # 줄바꿈이 표 행을 끊지 않게
    return one_line.replace("|", "\\|")


def render_projects_table(projects: list[dict]) -> str:
    lines = ["| Project | Status | Note |", "|---|---|---|"]
    for p in projects:
        if p["status"] not in STATUSES:
            raise ValueError(f"{p['name']}: status must be one of {STATUSES}, got {p['status']!r}")
        name = f"[{_cell(p['name'])}]({p['url']})" if p.get("url") else _cell(p["name"])
        lines.append(f"| {name} | {p['status']} | {_cell(p['note'])} |")
    return "\n".join(lines)


def replace_section(readme: str, name: str, content: str) -> str:
    start, end = f"<!-- START:{name} -->", f"<!-- END:{name} -->"
    i, j = readme.find(start), readme.find(end)
    if i == -1 or j == -1 or j < i:
        raise ValueError(f"README에 {start} … {end} 마커가 없습니다")
    return readme[: i + len(start)] + "\n" + content + "\n" + readme[j:]
