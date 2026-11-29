"""커밋 데이터를 모아 SVG 두 개와 README의 Projects 구간을 다시 만든다.

사용: GITHUB_TOKEN=... python3 scripts/generate.py
"""

from __future__ import annotations

import os
import sys
import tomllib
from datetime import date, datetime
from pathlib import Path

from collect import ApiError, HttpGet, fetch_commit_dates, list_repos, make_http_get
from render import render_clock, render_projects_table, render_stats_card, replace_section
from stats import KST, compute_stats

ROOT = Path(__file__).resolve().parents[1]
USER = "y-minion"


def run(root: Path, user: str, http_get: HttpGet, today: date) -> None:
    config = tomllib.loads((root / "projects.toml").read_text(encoding="utf-8"))
    readme_path = root / "README.md"

    # 1) 수집과 렌더링은 전부 메모리에서 끝낸다. 실패하면 파일은 그대로다.
    repos = list_repos(user, http_get)
    dates = fetch_commit_dates(repos + config.get("extra_repos", []), user, http_get)
    stats = compute_stats(dates, public_repos=len(repos))
    clock_svg = render_clock(stats, today)
    stats_svg = render_stats_card(stats, today)
    readme = replace_section(
        readme_path.read_text(encoding="utf-8"),
        "projects",
        render_projects_table(config["projects"]),
    )

    # 2) 모두 성공한 뒤에만 쓴다.
    assets = root / "assets"
    assets.mkdir(exist_ok=True)
    (assets / "commit-clock.svg").write_text(clock_svg, encoding="utf-8")
    (assets / "stats.svg").write_text(stats_svg, encoding="utf-8")
    readme_path.write_text(readme, encoding="utf-8")


def main() -> int:
    try:
        run(ROOT, USER, make_http_get(os.environ.get("GITHUB_TOKEN")), datetime.now(KST).date())
    except ApiError as e:
        print(f"GitHub API 오류: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
