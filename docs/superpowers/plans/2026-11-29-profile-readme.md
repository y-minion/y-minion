# GitHub 프로필 README 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `y-minion/y-minion` 프로필 README를 대시보드형으로 만든다. 구성은 헤더, 3D 잔디(Git Block), 커밋 시계와 숫자 카드, 프로젝트 판정 표이고, 매일 자동 갱신한다.

**Architecture:** Python 스크립트 하나(`scripts/generate.py`)가 처리를 연결한다.
- 데이터: GitHub REST API에서 공개 커밋을 모아 한국 시간 기준으로 집계한다.
- 출력: SVG 두 개를 그리고 README의 마커 구간만 교체한다.
- 갱신: GitHub Action이 매일 새벽 3시(KST)에 3D 잔디 Action과 이 스크립트를 실행하고, 변경이 있을 때만 커밋한다.

**Tech Stack:** Python 3.11+ 표준 라이브러리만 사용(`urllib`, `json`, `tomllib`, `zoneinfo`, `unittest`, `xml.etree`), GitHub Actions, `yoshi389111/github-profile-3d-contrib@latest`

**Spec:** `docs/superpowers/specs/2026-11-29-profile-readme-design.md`

## Global Constraints

- 외부 Python 패키지는 쓰지 않는다. 테스트는 `python3 -m unittest`로 돌린다.
- 시간대는 `Asia/Seoul`이다. 심야는 00–06시(0,1,2,3,4,5시)다.
- 집계 범위는 공개 레포만이다. 대상은 `y-minion` 소유이면서 fork가 아닌 레포와 `extra_repos`의 레포다. SVG에 "공개 레포 기준" 문구를 반드시 넣는다.
- 색은 Git Block 블록 색을 쓴다.
  - 아침(06–12) `hsl(48, 100%, 50%)`
  - 낮(12–18) `hsl(125, 52%, 50%)`
  - 저녁(18–24) `hsl(350, 100%, 50%)`
  - 심야(00–06) `hsl(242, 100%, 65%)`
  - 카드 배경 `#ffffff`, 테두리 `#d0d7de`, 본문 글자 `#1f2328`, 보조 글자 `#656d76`
- 문구는 사실만 적는다. 감탄사나 농담은 넣지 않는다.
- 판정 값은 `Done`, `Failed`, `Running`, `Build` 네 가지뿐이다.
- 3D 잔디 이미지 경로는 `profile-3d-contrib/profile-gitblock.svg`다.
- 크론은 `"0 18 * * *"`(KST 03:00)이다.

## Review Focus

- **빈 레포:** 커밋 API가 409를 돌려준다. 해당 레포만 건너뛰고 계속 진행해야 한다. 테스트는 Task 2 `test_empty_repo_409_skipped`.
- **API 오류나 rate limit(403/5xx):** 스크립트가 0이 아닌 코드로 끝나야 하고, README와 SVG는 하나도 덮어쓰지 않아야 한다. 부분 결과가 남으면 안 된다. 테스트는 Task 5 `test_api_failure_writes_nothing`.
- **커밋 0개:** 0으로 나누지 않아야 하고, peak는 `None`, 카드에는 `-`로 표시해야 한다. 테스트는 Task 1 `test_empty_input`, Task 3 `test_stats_card_handles_empty`.
- **README에 마커가 없을 때:** 조용히 덧붙이지 말고 `ValueError`로 실패해야 한다. 테스트는 Task 4 `test_missing_marker_raises`.
- **표 셀의 `|` 문자:** 표가 깨지지 않게 `\|`로 이스케이프해야 한다. 테스트는 Task 4 `test_pipe_escaped`.

---

## File Structure

```
scripts/stats.py        # 커밋 날짜 목록 → Stats (순수 함수)
scripts/collect.py      # GitHub API: 레포 목록, 커밋 수집 (http 함수 주입 가능)
scripts/render.py       # Stats → SVG 문자열 2개, projects → 마크다운 표, README 구간 교체
scripts/generate.py     # 연결 + 파일 쓰기 (main)
tests/test_stats.py, tests/test_collect.py, tests/test_render.py, tests/test_generate.py
projects.toml           # 판정 표 원본
README.md               # 헤더 + 마커 구간
.github/workflows/profile.yml
```

`scripts/`를 import할 수 있도록 테스트 파일 맨 위에서 `sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))`를 한다.

---

### Task 1: 커밋 통계 집계

**Files:**
- Create: `scripts/stats.py`
- Test: `tests/test_stats.py`

**Interfaces:**
- Produces:
  ```python
  @dataclass(frozen=True)
  class Stats:
      total: int
      by_hour: list[int]        # 길이 24, KST 시 기준
      by_weekday: list[int]     # 길이 7, 월=0 … 일=6
      night_ratio: float        # 0~1, total==0이면 0.0
      peak_hour: int | None     # 동률이면 더 이른 시각
      peak_weekday: int | None  # 동률이면 더 이른 요일
      public_repos: int
  def compute_stats(dates: list[str], public_repos: int) -> Stats
  ```
  `dates`는 ISO 8601 문자열이다(`"2026-11-29T05:30:00Z"` 또는 `"+09:00"` 오프셋 포함).

- [ ] **Step 1: 실패하는 테스트 작성**

```python
class TestComputeStats(unittest.TestCase):
    def test_converts_utc_to_kst(self):
        s = compute_stats(["2026-11-29T15:30:00Z"], 3)   # KST 11-30(월) 00:30
        self.assertEqual(s.by_hour[0], 1)
        self.assertEqual(s.by_weekday[0], 1)
        self.assertEqual(s.total, 1)
        self.assertEqual(s.public_repos, 3)

    def test_offset_dates(self):
        s = compute_stats(["2026-11-29T14:00:00+09:00"], 0)
        self.assertEqual(s.by_hour[14], 1)

    def test_night_ratio_and_peaks(self):
        d = ["2026-11-28T16:00:00Z", "2026-11-28T17:00:00Z",   # KST 01, 02시 (일)
             "2026-11-29T05:00:00Z", "2026-11-29T05:10:00Z"]   # KST 14시 x2 (일)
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
```

- [ ] **Step 2: 실패 확인**
  - Run: `python3 -m unittest tests.test_stats -v`
  - Expected: `ModuleNotFoundError: No module named 'stats'`

- [ ] **Step 3: `scripts/stats.py`에 `Stats`와 `compute_stats` 구현**
  - 파싱은 `datetime.fromisoformat(d.replace("Z", "+00:00"))`로 한다.
  - KST 변환은 `.astimezone(ZoneInfo("Asia/Seoul"))`로 한다.

- [ ] **Step 4: 통과 확인**
  - Run: `python3 -m unittest tests.test_stats -v`
  - Expected: 5 tests OK

- [ ] **Step 5: 커밋**
  ```bash
  git add scripts/stats.py tests/test_stats.py && git commit -m "feat: commit stats aggregation (KST)"
  ```

---

### Task 2: GitHub 커밋 수집

**Files:**
- Create: `scripts/collect.py`
- Test: `tests/test_collect.py`

**Interfaces:**
- Produces:
  ```python
  class ApiError(Exception): ...
  HttpGet = Callable[[str], tuple[int, dict[str, str], Any]]  # (status, headers, parsed JSON)
  def make_http_get(token: str | None) -> HttpGet            # urllib 기반
  def list_repos(user: str, http_get: HttpGet) -> list[str]  # "owner/name", fork 제외, 공개만
  def fetch_commit_dates(repos: list[str], user: str, http_get: HttpGet) -> list[str]
  ```
- 동작 규칙:
  - URL은 `https://api.github.com/users/{user}/repos?type=owner&per_page=100`와 `https://api.github.com/repos/{repo}/commits?author={user}&per_page=100`이다.
  - 페이지는 응답 헤더 `Link`의 `rel="next"` URL을 따라간다.
  - 같은 SHA는 한 번만 센다.
  - 날짜는 `commit.author.date`를 쓴다.
  - 커밋 API가 409이면 그 레포를 건너뛴다. 그 밖의 200이 아닌 응답은 `ApiError`를 던진다.
  - `make_http_get`은 `Authorization: Bearer {token}`, `Accept: application/vnd.github+json`, `User-Agent: profile-readme` 헤더를 붙인다.
  - `make_http_get`은 HTTPError를 잡아서 `(status, headers, None)`으로 돌려준다.

- [ ] **Step 1: 실패하는 테스트 작성**
  - 가짜 `http_get`은 URL을 키로 하는 dict에서 응답을 꺼낸다.

```python
def fake(routes):
    return lambda url: routes[url]

class TestCollect(unittest.TestCase):
    def test_list_repos_excludes_forks_and_follows_link(self):
        p1 = "https://api.github.com/users/u/repos?type=owner&per_page=100"
        p2 = "https://api.github.com/users/u/repos?page=2"
        routes = {
            p1: (200, {"Link": f'<{p2}>; rel="next"'},
                 [{"full_name": "u/a", "fork": False, "private": False},
                  {"full_name": "u/f", "fork": True, "private": False}]),
            p2: (200, {}, [{"full_name": "u/b", "fork": False, "private": False}]),
        }
        self.assertEqual(list_repos("u", fake(routes)), ["u/a", "u/b"])

    def test_dedupes_by_sha(self):
        c = {"sha": "x", "commit": {"author": {"date": "2026-01-01T00:00:00Z"}}}
        routes = {
            "https://api.github.com/repos/u/a/commits?author=u&per_page=100": (200, {}, [c]),
            "https://api.github.com/repos/o/b/commits?author=u&per_page=100": (200, {}, [c]),
        }
        self.assertEqual(fetch_commit_dates(["u/a", "o/b"], "u", fake(routes)), ["2026-01-01T00:00:00Z"])

    def test_empty_repo_409_skipped(self):
        routes = {"https://api.github.com/repos/u/e/commits?author=u&per_page=100": (409, {}, None)}
        self.assertEqual(fetch_commit_dates(["u/e"], "u", fake(routes)), [])

    def test_other_error_raises(self):
        routes = {"https://api.github.com/repos/u/a/commits?author=u&per_page=100": (403, {}, None)}
        with self.assertRaises(ApiError):
            fetch_commit_dates(["u/a"], "u", fake(routes))
```

- [ ] **Step 2: 실패 확인**
  - Run: `python3 -m unittest tests.test_collect -v`
  - Expected: `ModuleNotFoundError: No module named 'collect'`

- [ ] **Step 3: `scripts/collect.py` 구현 (위 Interfaces 그대로)**

- [ ] **Step 4: 통과 확인**
  - Run: `python3 -m unittest tests.test_collect -v`
  - Expected: 4 tests OK

- [ ] **Step 5: 커밋**
  ```bash
  git add scripts/collect.py tests/test_collect.py && git commit -m "feat: collect public commits via GitHub API"
  ```

---

### Task 3: SVG 렌더링 (커밋 시계, 숫자 카드)

**Files:**
- Create: `scripts/render.py`
- Test: `tests/test_render.py`

**Interfaces:**
- Consumes: `Stats` (Task 1)
- Produces:
  ```python
  WEEKDAYS_KO = ["월", "화", "수", "목", "금", "토", "일"]
  BUCKET_COLORS = {"morning": "hsl(48, 100%, 50%)", "day": "hsl(125, 52%, 50%)",
                   "evening": "hsl(350, 100%, 50%)", "night": "hsl(242, 100%, 65%)"}
  def hour_color(hour: int) -> str            # 0–5 night, 6–11 morning, 12–17 day, 18–23 evening
  def render_clock(stats: Stats, updated: date) -> str
  def render_stats_card(stats: Stats, updated: date) -> str
  ```

**SVG 공통 규칙**
- 두 SVG 모두 크기는 `width="400" height="260"`이다.
- 흰 배경 rect(`rx="8"`, 테두리 `#d0d7de`)를 넣는다.
- 폰트는 `font-family="-apple-system, 'Segoe UI', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif"`다.
- 하단에 보조 글자로 `공개 레포 기준 · {YYYY-MM-DD} 갱신`을 적는다.

**render_clock**
- 24칸 방사형 막대다. 00시가 12시 방향이고 시계 방향으로 진행한다.
- 막대 길이는 `inner + (outer - inner) * count / max`로 계산하고, 색은 `hour_color`를 쓴다.
- 00/06/12/18 눈금 라벨을 넣는다.
- 제목은 `커밋 시간대`다.
- 최다 시간 라벨은 `최다 {peak_hour:02d}시`이고, peak가 None이면 `최다 -`로 적는다.

**render_stats_card**
- 다섯 줄을 라벨/값 형식으로 적는다.
  - `총 커밋` `{total:,}`
  - `심야 커밋 (00–06시)` `{night_ratio*100:.1f}%`
  - `최다 요일` `{요일}요일`
  - `최다 시간` `{peak_hour:02d}시`
  - `공개 레포` `{public_repos}`
- 값이 None이면 `-`로 적는다.
- 심야 줄의 값은 night 색으로 칠한다.

- [ ] **Step 1: 실패하는 테스트 작성**

```python
S = Stats(total=1234, by_hour=[1]*24, by_weekday=[0,5,0,0,0,0,0], night_ratio=0.191,
          peak_hour=14, peak_weekday=1, public_repos=54)
EMPTY = Stats(0, [0]*24, [0]*7, 0.0, None, None, 0)

class TestRender(unittest.TestCase):
    def test_hour_color_buckets(self):
        self.assertEqual([hour_color(h) for h in (0, 5, 6, 12, 18, 23)],
            [BUCKET_COLORS[k] for k in ("night", "night", "morning", "day", "evening", "evening")])

    def test_clock_is_valid_svg_with_labels(self):
        svg = render_clock(S, date(2026, 11, 29))
        ET.fromstring(svg)
        for s in ("커밋 시간대", "최다 14시", "공개 레포 기준 · 2026-11-29 갱신"):
            self.assertIn(s, svg)

    def test_stats_card_values(self):
        svg = render_stats_card(S, date(2026, 11, 29))
        ET.fromstring(svg)
        for s in ("1,234", "19.1%", "화요일", "14시", "54"):
            self.assertIn(s, svg)

    def test_stats_card_handles_empty(self):
        svg = render_stats_card(EMPTY, date(2026, 11, 29))
        ET.fromstring(svg)
        self.assertIn("0.0%", svg)
        ET.fromstring(render_clock(EMPTY, date(2026, 11, 29)))  # max=0이어도 예외 없음
```

- [ ] **Step 2: 실패 확인**
  - Run: `python3 -m unittest tests.test_render -v`
  - Expected: ImportError

- [ ] **Step 3: `scripts/render.py`에 위 네 이름 구현**
  - 문자열 조립 방식으로 만든다.
  - max가 0이면 막대 길이를 `inner`로 둔다.

- [ ] **Step 4: 통과 확인**
  - Run: `python3 -m unittest tests.test_render -v`
  - Expected: 4 tests OK

- [ ] **Step 5: 육안 확인**
  - `S`로 두 SVG를 `/tmp`에 쓰고 브라우저로 연다.
  - 라이트와 다크 배경 페이지 위에서 모두 읽히는지 확인한다.

- [ ] **Step 6: 커밋**
  ```bash
  git add scripts/render.py tests/test_render.py && git commit -m "feat: render commit clock and stats SVGs"
  ```

---

### Task 4: 프로젝트 표, README 구간 교체, 콘텐츠 파일

**Files:**
- Modify: `scripts/render.py`
- Modify: `README.md` (전체 교체)
- Create: `projects.toml`
- Test: `tests/test_render.py`

**Interfaces:**
- Produces:
  ```python
  def render_projects_table(projects: list[dict]) -> str
      # dict 키: name, status, note, url. 헤더는 "| Project | Status | Note |"
      # name은 [name](url)로 링크. status 값이 4개 외이면 ValueError
  def replace_section(readme: str, name: str, content: str) -> str
      # "<!-- START:{name} -->\n" + content + "\n<!-- END:{name} -->"
      # 마커가 없으면 ValueError
  ```
- `projects.toml` 형식:
  - `extra_repos = ["BFE-Hub/BFE_Hub"]`
  - 표의 각 행은 `[[projects]]` 블록으로, `name`, `status`, `note`, `url` 키를 가진다.

- [ ] **Step 1: 실패하는 테스트 작성**

```python
class TestReadme(unittest.TestCase):
    def test_table(self):
        t = render_projects_table([{"name": "a", "status": "Done", "note": "n", "url": "https://x"}])
        self.assertEqual(t.splitlines()[0], "| Project | Status | Note |")
        self.assertIn("| [a](https://x) | Done | n |", t)

    def test_pipe_escaped(self):
        t = render_projects_table([{"name": "a", "status": "Done", "note": "x | y", "url": "u"}])
        self.assertIn("x \\| y", t)

    def test_bad_status_raises(self):
        with self.assertRaises(ValueError):
            render_projects_table([{"name": "a", "status": "Abandoned", "note": "", "url": "u"}])

    def test_replace_section_idempotent(self):
        r = "head\n<!-- START:projects -->\nold\n<!-- END:projects -->\ntail"
        once = replace_section(r, "projects", "new")
        self.assertEqual(replace_section(once, "projects", "new"), once)
        self.assertIn("head", once); self.assertIn("tail", once); self.assertNotIn("old", once)

    def test_missing_marker_raises(self):
        with self.assertRaises(ValueError):
            replace_section("no markers", "projects", "x")
```

- [ ] **Step 2: 실패 확인**
  - Run: `python3 -m unittest tests.test_render -v`
  - Expected: 새 테스트 5개가 ImportError로 실패

- [ ] **Step 3: `render_projects_table`, `replace_section` 구현**

- [ ] **Step 4: 통과 확인**
  - Run: `python3 -m unittest tests.test_render -v`
  - Expected: 9 tests OK

- [ ] **Step 5: `projects.toml` 작성**
  - 스펙의 프로젝트 표 7행을 그대로 옮긴다. note 문구는 스펙의 "Note (사실)" 열을 그대로 쓴다.
  - url 규칙:
    - savethebattery: `https://y-minion.github.io/savethebattery/`
    - BFEHub: `https://github.com/BFE-Hub/BFE_Hub`
    - 나머지: `https://github.com/y-minion/{레포명}`
  - crypto_minion의 note 끝에 대시보드 링크를 붙인다: ` · [dashboard](https://github.com/y-minion/crypto-minion-dashboard)`.
  - `income_tax_agent` note는 `소득세 신고 자동화`다. "부업"은 넣지 않는다.

- [ ] **Step 6: `README.md` 작성**
  - 이 구조로 쓴다. 생성 구간은 처음엔 비워둔다.

```markdown
<h1>Milo</h1>

Seoul · **EVERY SECOND COUNTS**

[![Solved.ac Profile](http://mazassumnida.wtf/api/v2/generate_badge?boj=airmanwillnotdie)](https://solved.ac/airmanwillnotdie/)

![3D contributions](./profile-3d-contrib/profile-gitblock.svg)

<p>
  <img src="./assets/commit-clock.svg" width="49%" alt="커밋 시간대" />
  <img src="./assets/stats.svg" width="49%" alt="커밋 통계" />
</p>

### Projects

<!-- START:projects -->
<!-- END:projects -->
```

- [ ] **Step 7: 커밋**
  ```bash
  git add scripts/render.py tests/test_render.py projects.toml README.md && git commit -m "feat: projects table, README sections and content"
  ```

---

### Task 5: generate.py 연결과 실제 데이터 실행

**Files:**
- Create: `scripts/generate.py`
- Test: `tests/test_generate.py`

**Interfaces:**
- Consumes: `compute_stats` (Task 1), `make_http_get`, `list_repos`, `fetch_commit_dates`, `ApiError` (Task 2), `render_clock`, `render_stats_card`, `render_projects_table`, `replace_section` (Task 3–4)
- Produces:
  ```python
  def run(root: Path, user: str, http_get: HttpGet, today: date) -> None
  def main() -> int  # GITHUB_TOKEN 환경 변수, user="y-minion", today=KST 오늘. ApiError면 stderr 출력 후 1
  ```
- 쓰기 순서:
  1. 모든 데이터를 수집하고 모든 출력 문자열을 메모리에서 만든다.
  2. 그다음에 `assets/commit-clock.svg`, `assets/stats.svg`, `README.md`를 쓴다.
- 이 순서여야 중간에 실패해도 파일이 하나도 바뀌지 않는다.
- `public_repos`는 `list_repos` 결과 개수다(extra 제외).

- [ ] **Step 1: 실패하는 테스트 작성**
  - 임시 디렉터리에 최소한의 `README.md`(마커 포함)와 `projects.toml`을 만든 다음 실행한다.

```python
class TestGenerate(unittest.TestCase):
    def test_writes_outputs(self):
        # fake http: users/u/repos → [u/a], u/a commits → 1개, extra o/b commits → []
        run(tmp, "u", fake_http, date(2026, 11, 29))
        self.assertTrue((tmp / "assets/commit-clock.svg").exists())
        self.assertIn("| Project | Status | Note |", (tmp / "README.md").read_text())

    def test_api_failure_writes_nothing(self):
        before = (tmp / "README.md").read_text()
        with self.assertRaises(ApiError):
            run(tmp, "u", failing_http_403, date(2026, 11, 29))
        self.assertEqual((tmp / "README.md").read_text(), before)
        self.assertFalse((tmp / "assets").exists())
```

- [ ] **Step 2: 실패 확인**
  - Run: `python3 -m unittest tests.test_generate -v`
  - Expected: ImportError

- [ ] **Step 3: `scripts/generate.py`에 `run`, `main` 구현**
  - 파일 끝에 `if __name__ == "__main__": sys.exit(main())`를 둔다.

- [ ] **Step 4: 전체 테스트 통과 확인**
  - Run: `python3 -m unittest discover -s tests -v`
  - Expected: 전부 OK

- [ ] **Step 5: 실제 데이터로 실행**
  - Run: `GITHUB_TOKEN=$(gh auth token) python3 scripts/generate.py`
  - Expected: 종료 코드 0, SVG 두 개 생성, README 표 7행

- [ ] **Step 6: 숫자 교차 검증**
  - `gh api`로 레포 몇 개의 `author=y-minion` 커밋 수를 따로 세어, 스크립트 집계와 맞는지 확인한다.
  - SVG 두 개를 브라우저로 열어 육안 확인한다.

- [ ] **Step 7: 커밋 (생성물 포함)**
  ```bash
  git add scripts/generate.py tests/test_generate.py assets README.md && git commit -m "feat: generate profile README from live data"
  ```

---

### Task 6: GitHub Action과 배포

**Files:**
- Create: `.github/workflows/profile.yml`

**Interfaces:**
- Consumes: `python3 scripts/generate.py` (Task 5), 3D 잔디 Action

**워크플로 구성**
- 트리거:
  - `schedule: - cron: "0 18 * * *"`
  - `workflow_dispatch`
  - `push`: branches `[main]`, paths `["projects.toml", "scripts/**", ".github/workflows/profile.yml"]`
- `permissions: contents: write`
- 단계:
  1. `actions/checkout@v5`
  2. `yoshi389111/github-profile-3d-contrib@latest` (env `GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}`, `USERNAME: ${{ github.repository_owner }}`)
  3. `actions/setup-python@v5` (`python-version: "3.12"`)
  4. `python -m unittest discover -s tests`
  5. `python scripts/generate.py` (env GITHUB_TOKEN)
  6. github-actions 사용자로 `git add -A .`, `git commit -m "chore: update profile data"`. 커밋이 성공했을 때만 `git push`한다.
- `GITHUB_TOKEN`으로 한 push는 워크플로를 다시 트리거하지 않는다. 그래서 루프가 생기지 않는다.

- [ ] **Step 1: 워크플로 파일 작성**

- [ ] **Step 2: 로컬 문법 확인**
  - Run: `python3 -c "import yaml" 2>/dev/null || ruby -ryaml -e 'YAML.load_file(".github/workflows/profile.yml"); puts "ok"'`
  - Expected: `ok`

- [ ] **Step 3: 커밋**
  ```bash
  git add .github/workflows/profile.yml && git commit -m "ci: daily profile update workflow"
  ```

- [ ] **Step 4: push 전 Milo 확인**
  - main에 push하면 공개 프로필이 바로 바뀐다. 그래서 push 직전에 Milo에게 확인받는다.

- [ ] **Step 5: push와 수동 실행**
  - Run: `git push && gh workflow run profile.yml && gh run watch`
  - Expected: run 성공. 이어서 `profile-3d-contrib/profile-gitblock.svg`를 포함한 봇 커밋이 생긴다.

- [ ] **Step 6: 프로필 페이지 확인**
  - `https://github.com/y-minion`에서 확인한다. 잔디, SVG 두 개, 표, Solved.ac 배지가 모두 렌더링되어야 한다.
