import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from stats import compute_stats  # noqa: E402


class TestComputeStats(unittest.TestCase):
    def test_converts_utc_to_kst(self):
        s = compute_stats(["2026-11-29T15:30:00Z"], 3)  # KST 11-30(월) 00:30
        self.assertEqual(s.by_hour[0], 1)
        self.assertEqual(s.by_weekday[0], 1)
        self.assertEqual(s.total, 1)
        self.assertEqual(s.public_repos, 3)

    def test_offset_dates(self):
        s = compute_stats(["2026-11-29T14:00:00+09:00"], 0)
        self.assertEqual(s.by_hour[14], 1)

    def test_night_ratio_and_peaks(self):
        d = [
            "2026-11-28T16:00:00Z",  # KST 11-29(일) 01시
            "2026-11-28T17:00:00Z",  # KST 11-29(일) 02시
            "2026-11-29T05:00:00Z",  # KST 11-29(일) 14시
            "2026-11-29T05:10:00Z",  # KST 11-29(일) 14시
        ]
        s = compute_stats(d, 1)
        self.assertAlmostEqual(s.night_ratio, 0.5)
        self.assertEqual(s.peak_hour, 14)
        self.assertEqual(s.peak_weekday, 6)

    def test_peak_tie_prefers_earlier(self):
        s = compute_stats(["2026-11-29T01:00:00Z", "2026-11-29T02:00:00Z"], 0)  # KST 10, 11시
        self.assertEqual(s.peak_hour, 10)

    def test_empty_input(self):
        s = compute_stats([], 5)
        self.assertEqual((s.total, s.night_ratio, s.peak_hour, s.peak_weekday), (0, 0.0, None, None))
        self.assertEqual(len(s.by_hour), 24)
        self.assertEqual(len(s.by_weekday), 7)


if __name__ == "__main__":
    unittest.main()
