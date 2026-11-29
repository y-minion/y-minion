"""GitHub REST API에서 공개 레포 목록과 커밋 날짜를 모은다."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any, Callable, Iterator

API = "https://api.github.com"

HttpGet = Callable[[str], tuple[int, dict[str, str], Any]]


class ApiError(Exception):
    pass


def make_http_get(token: str | None) -> HttpGet:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-readme",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    def http_get(url: str) -> tuple[int, dict[str, str], Any]:
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                return res.status, dict(res.headers), json.load(res)
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), None

    return http_get


def _next_link(headers: dict[str, str]) -> str | None:
    link = headers.get("Link") or headers.get("link") or ""
    m = re.search(r'<([^>]+)>;\s*rel="next"', link)
    return m.group(1) if m else None


def _pages(url: str, http_get: HttpGet, skip_status: tuple[int, ...] = ()) -> Iterator[list[Any]]:
    next_url: str | None = url
    while next_url:
        status, headers, body = http_get(next_url)
        if status in skip_status:
            return
        if status != 200:
            raise ApiError(f"GET {next_url} → HTTP {status}")
        yield body
        next_url = _next_link(headers)


def list_repos(user: str, http_get: HttpGet) -> list[str]:
    url = f"{API}/users/{user}/repos?type=owner&per_page=100"
    return [
        r["full_name"]
        for page in _pages(url, http_get)
        for r in page
        if not r["fork"] and not r["private"]
    ]


def fetch_commit_dates(repos: list[str], user: str, http_get: HttpGet) -> list[str]:
    seen: set[str] = set()
    dates: list[str] = []
    for repo in repos:
        url = f"{API}/repos/{repo}/commits?author={user}&per_page=100"
        for page in _pages(url, http_get, skip_status=(409,)):  # 409: 빈 레포
            for c in page:
                if c["sha"] in seen:
                    continue
                seen.add(c["sha"])
                dates.append(c["commit"]["author"]["date"])
    return dates
