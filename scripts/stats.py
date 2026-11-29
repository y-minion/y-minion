"""커밋 날짜 목록을 한국 시간 기준 통계로 집계한다."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

KST = ZoneInfo("Asia/Seoul")
NIGHT_HOURS = range(0, 6)


@dataclass(frozen=True)
class Stats:
    total: int
    by_hour: list[int]  # 길이 24, KST 시 기준
    by_weekday: list[int]  # 길이 7, 월=0 … 일=6
    night_ratio: float  # 0~1, total==0이면 0.0
    peak_hour: int | None  # 동률이면 더 이른 시각
    peak_weekday: int | None  # 동률이면 더 이른 요일
    public_repos: int


def _peak(counts: list[int]) -> int | None:
    if not any(counts):
        return None
    return counts.index(max(counts))


def compute_stats(dates: list[str], public_repos: int) -> Stats:
    by_hour = [0] * 24
    by_weekday = [0] * 7
    for d in dates:
        local = datetime.fromisoformat(d.replace("Z", "+00:00")).astimezone(KST)
        by_hour[local.hour] += 1
        by_weekday[local.weekday()] += 1

    total = len(dates)
    night = sum(by_hour[h] for h in NIGHT_HOURS)
    return Stats(
        total=total,
        by_hour=by_hour,
        by_weekday=by_weekday,
        night_ratio=night / total if total else 0.0,
        peak_hour=_peak(by_hour),
        peak_weekday=_peak(by_weekday),
        public_repos=public_repos,
    )
