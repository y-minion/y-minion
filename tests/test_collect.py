import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from collect import ApiError, fetch_commit_dates, list_repos  # noqa: E402


def fake(routes):
    return lambda url: routes[url]


def commits_url(repo, user="u"):
    return f"https://api.github.com/repos/{repo}/commits?author={user}&per_page=100"


class TestCollect(unittest.TestCase):
    def test_list_repos_excludes_forks_and_follows_link(self):
        p1 = "https://api.github.com/users/u/repos?type=owner&per_page=100"
        p2 = "https://api.github.com/users/u/repos?page=2"
        routes = {
            p1: (
                200,
                {"Link": f'<{p2}>; rel="next", <{p2}>; rel="last"'},
                [
                    {"full_name": "u/a", "fork": False, "private": False},
                    {"full_name": "u/f", "fork": True, "private": False},
                ],
            ),
            p2: (200, {}, [{"full_name": "u/b", "fork": False, "private": False}]),
        }
        self.assertEqual(list_repos("u", fake(routes)), ["u/a", "u/b"])

    def test_list_repos_excludes_private(self):
        p1 = "https://api.github.com/users/u/repos?type=owner&per_page=100"
        routes = {p1: (200, {}, [{"full_name": "u/p", "fork": False, "private": True}])}
        self.assertEqual(list_repos("u", fake(routes)), [])

    def test_dedupes_by_sha(self):
        c = {"sha": "x", "commit": {"author": {"date": "2026-01-01T00:00:00Z"}}}
        routes = {
            commits_url("u/a"): (200, {}, [c]),
            commits_url("o/b"): (200, {}, [c]),
        }
        self.assertEqual(fetch_commit_dates(["u/a", "o/b"], "u", fake(routes)), ["2026-01-01T00:00:00Z"])

    def test_commits_follow_link(self):
        nxt = "https://api.github.com/repos/u/a/commits?page=2"
        c1 = {"sha": "1", "commit": {"author": {"date": "2026-01-01T00:00:00Z"}}}
        c2 = {"sha": "2", "commit": {"author": {"date": "2026-01-02T00:00:00Z"}}}
        routes = {
            commits_url("u/a"): (200, {"Link": f'<{nxt}>; rel="next"'}, [c1]),
            nxt: (200, {}, [c2]),
        }
        self.assertEqual(
            fetch_commit_dates(["u/a"], "u", fake(routes)),
            ["2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z"],
        )

    def test_empty_repo_409_skipped(self):
        routes = {commits_url("u/e"): (409, {}, None)}
        self.assertEqual(fetch_commit_dates(["u/e"], "u", fake(routes)), [])

    def test_other_error_raises(self):
        routes = {commits_url("u/a"): (403, {}, None)}
        with self.assertRaises(ApiError):
            fetch_commit_dates(["u/a"], "u", fake(routes))

    def test_list_repos_error_raises(self):
        p1 = "https://api.github.com/users/u/repos?type=owner&per_page=100"
        with self.assertRaises(ApiError):
            list_repos("u", fake({p1: (500, {}, None)}))


if __name__ == "__main__":
    unittest.main()
