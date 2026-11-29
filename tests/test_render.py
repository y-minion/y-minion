import sys
import unittest
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from render import (  # noqa: E402
    BUCKET_COLORS,
    hour_color,
    render_clock,
    render_projects_table,
    render_stats_card,
    replace_section,
)
from stats import Stats  # noqa: E402

S = Stats(
    total=1234,
    by_hour=[1] * 24,
    by_weekday=[0, 5, 0, 0, 0, 0, 0],
    night_ratio=0.191,
    peak_hour=14,
    peak_weekday=1,
    public_repos=54,
)
EMPTY = Stats(0, [0] * 24, [0] * 7, 0.0, None, None, 0)
D = date(2026, 11, 29)


class TestRender(unittest.TestCase):
    def test_hour_color_buckets(self):
        self.assertEqual(
            [hour_color(h) for h in (0, 5, 6, 12, 18, 23)],
            [BUCKET_COLORS[k] for k in ("night", "night", "morning", "day", "evening", "evening")],
        )

    def test_clock_is_valid_svg_with_labels(self):
        svg = render_clock(S, D)
        ET.fromstring(svg)
        for s in ("커밋 시간대", "최다 14시", "공개 레포 기준 · 2026-11-29 갱신"):
            self.assertIn(s, svg)

    def test_stats_card_values(self):
        svg = render_stats_card(S, D)
        ET.fromstring(svg)
        for s in ("1,234", "19.1%", "화요일", "14시", "54", "공개 레포 기준 · 2026-11-29 갱신"):
            self.assertIn(s, svg)

    def test_clock_hour_labels_clear_footer(self):
        root = ET.fromstring(render_clock(S, D))
        ns = "{http://www.w3.org/2000/svg}"
        texts = {t.text: float(t.get("y")) for t in root.iter(f"{ns}text")}
        footer_y = texts["공개 레포 기준 · 2026-11-29 갱신"]
        self.assertLess(texts["12"], footer_y - 12)

    def test_stats_card_handles_empty(self):
        svg = render_stats_card(EMPTY, D)
        ET.fromstring(svg)
        self.assertIn("0.0%", svg)
        clock = render_clock(EMPTY, D)  # max=0이어도 예외 없음
        ET.fromstring(clock)
        self.assertIn("최다 -", clock)


class TestReadme(unittest.TestCase):
    def test_table(self):
        t = render_projects_table([{"name": "a", "status": "Done", "note": "n", "url": "https://x"}])
        self.assertEqual(t.splitlines()[0], "| Project | Status | Note |")
        self.assertIn("| [a](https://x) | Done | n |", t)

    def test_no_url_renders_plain_name(self):
        t = render_projects_table([{"name": "a", "status": "Build", "note": "n"}])
        self.assertIn("| a | Build | n |", t)

    def test_pipe_escaped(self):
        t = render_projects_table([{"name": "a", "status": "Done", "note": "x | y", "url": "u"}])
        self.assertIn("x \\| y", t)

    def test_newline_in_cell_stays_on_one_row(self):
        t = render_projects_table([{"name": "a", "status": "Done", "note": "x\ny\r\nz", "url": "u"}])
        self.assertEqual(len(t.splitlines()), 3)
        self.assertIn("| x y z |", t)

    def test_bad_status_raises(self):
        with self.assertRaises(ValueError):
            render_projects_table([{"name": "a", "status": "Abandoned", "note": "", "url": "u"}])

    def test_replace_section_idempotent(self):
        r = "head\n<!-- START:projects -->\nold\n<!-- END:projects -->\ntail"
        once = replace_section(r, "projects", "new")
        self.assertEqual(replace_section(once, "projects", "new"), once)
        self.assertIn("head", once)
        self.assertIn("tail", once)
        self.assertNotIn("old", once)

    def test_missing_marker_raises(self):
        with self.assertRaises(ValueError):
            replace_section("no markers", "projects", "x")


if __name__ == "__main__":
    unittest.main()
