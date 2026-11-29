import shutil
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from collect import ApiError  # noqa: E402
from generate import run  # noqa: E402

README = "# Milo\n<!-- START:projects -->\n<!-- END:projects -->\n"
PROJECTS = """extra_repos = ["o/b"]

[[projects]]
name = "a"
status = "Done"
note = "n"
url = "https://x"
"""
API = "https://api.github.com"
COMMIT = {"sha": "1", "commit": {"author": {"date": "2026-11-29T05:00:00Z"}}}


def fake_http(url):
    routes = {
        f"{API}/users/u/repos?type=owner&per_page=100": (
            200,
            {},
            [{"full_name": "u/a", "fork": False, "private": False}],
        ),
        f"{API}/repos/u/a/commits?author=u&per_page=100": (200, {}, [COMMIT]),
        f"{API}/repos/o/b/commits?author=u&per_page=100": (200, {}, []),
    }
    return routes[url]


def failing_http_403(url):
    return 403, {}, None


class TestGenerate(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "README.md").write_text(README)
        (self.tmp / "projects.toml").write_text(PROJECTS)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_writes_outputs(self):
        run(self.tmp, "u", fake_http, date(2026, 11, 29))
        self.assertTrue((self.tmp / "assets/commit-clock.svg").exists())
        stats_svg = (self.tmp / "assets/stats.svg").read_text()
        self.assertIn("14시", stats_svg)
        readme = (self.tmp / "README.md").read_text()
        self.assertIn("| Project | Status | Note |", readme)
        self.assertTrue(readme.startswith("# Milo\n"))

    def test_api_failure_writes_nothing(self):
        before = (self.tmp / "README.md").read_text()
        with self.assertRaises(ApiError):
            run(self.tmp, "u", failing_http_403, date(2026, 11, 29))
        self.assertEqual((self.tmp / "README.md").read_text(), before)
        self.assertFalse((self.tmp / "assets").exists())


if __name__ == "__main__":
    unittest.main()
