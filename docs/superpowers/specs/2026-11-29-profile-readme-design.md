# GitHub 프로필 README 설계

- 날짜: 2026-11-29
- 대상 레포: `y-minion/y-minion` (GitHub 프로필 README 레포)

## 의도

개발자 친구들이 프로필을 열었을 때 Milo를 **"재밌고, 끝까지 만드는 사람"**으로 기억하게 하는 게 목표다.

Milo에게 "끝까지 만든다"는 건 중간에 포기하지 않고 끝까지 만들어서 **결과를 확인하는 것**이다. 결과가 실패여도 결과다. 그래서 실패한 프로젝트도 숨기지 않고 판정과 함께 보여준다.

"재밌다"는 문구에서 나오지 않는다. 형태에서 나온다.
- 매일 자동으로 갱신되는 실제 커밋 데이터
- 3D 잔디
- 프로젝트 판정 표

문구는 사실만 나열한다.

채용 담당자는 주 독자가 아니다. Milo는 지금 재직 중이고, 이직은 당장 계획이 없다.

## 목표

- 커밋 기록과 작업 시간대를 시각적으로 보여준다. (참고: velog "GitHub 깃허브 프로필 꾸미기" 글)
- 3D 잔디를 Git Block 테마로 보여준다.
- 결과가 확인됐거나 진행 중인 프로젝트를 판정과 함께 나열한다.
- 데이터 영역은 사람이 손대지 않아도 매일 갱신된다.

## 비목표

- 비공개 레포 커밋 집계. 토큰 관리 부담이 있고 회사 관련 기록이 섞일 수 있다.
- 문자(ASCII) 초상화와 이미지형 헤더. 시안을 봤지만 사진과 닮지 않아서 제외했다.
- 미완성으로 멈춘 프로젝트: `UsedFinder`, `figumall_cafe24`.
- 외부 호스팅 위젯: github-readme-stats, productive-box Gist 등.

## 반목표 (기술적으로 돌아가도 실패로 보는 것)

- 유치하거나 억지로 웃기려는 문구
- 멈춘 프로젝트에 판정이 난 것처럼 포장하는 것
- 실제와 다른 숫자. 집계 범위(공개 레포)는 화면에 명시한다.

## 검토한 접근

| 안 | 내용 | 트레이드오프 |
|---|---|---|
| **A. Python 스크립트 + GitHub Action (선택)** | 이 레포 안에서 매일 데이터를 모으고 SVG와 README를 생성한다 | 직접 짜는 코드가 가장 많다. 외부 의존이 없고, 표준 라이브러리만 쓰며, 추가 토큰이 필요 없다 |
| B. 같은 구조를 Node/TS로 | A와 동일 | 이 작업에는 의존성 설정만 늘어난다 |
| C. 외부 위젯 조합 | github-readme-stats, productive-box 등 | 코드는 적다. 커밋 시계 같은 커스텀 그림을 만들 수 없고, 흔한 프로필과 비슷해진다 |

Milo가 A를 골랐다. Python으로 이미 장기 프로젝트들을 운영하고 있어서 나중에 직접 고치기 쉽다.

레이아웃은 텍스트 로그형과 위젯형을 비교한 끝에 **대시보드형(SVG 카드 + 표)**으로 정했다. 3D 잔디 테마는 Green, Season, Night View와 비교해서 **Git Block**으로 정했다.

## Milo가 정한 것

1. **레이아웃 순서:** 헤더 → 3D 잔디 → 커밋 시계와 숫자 카드 → 프로젝트 표.
2. **헤더:** 텍스트만 쓴다. `Milo`, `Seoul`, `EVERY SECOND COUNTS`, 그리고 기존 Solved.ac 배지를 유지한다.
   ```
   [![Solved.ac Profile](http://mazassumnida.wtf/api/v2/generate_badge?boj=airmanwillnotdie)](https://solved.ac/airmanwillnotdie/)
   ```
3. **3D 잔디:** `yoshi389111/github-profile-3d-contrib` Action의 `profile-gitblock.svg`를 쓴다.
4. **프로젝트 표:** 판정은 Done / Failed / Running / Build 네 가지다. 포함 대상과 사실은 아래와 같다.

| Project | Status | Note (사실) | 링크 |
|---|---|---|---|
| savethebattery | Done | 기존 배터리 관리 앱의 유료 기능을 대체하려고 만든 macOS 앱. 직접 매일 사용 중 | https://y-minion.github.io/savethebattery/ |
| BFEHub | Done | BFE.dev 문제 풀이를 GitHub에 자동 커밋하는 크롬 확장. Chrome Web Store 배포, 소수 사용자 사용 중 | https://github.com/BFE-Hub/BFE_Hub |
| crypto_minion | Failed | 자동매매 실전 운용. 손실이 수익보다 커서 종료. 운용 중 무한 매수·매도 버그로 수수료 손실 | 레포 + crypto-minion-dashboard |
| valueStockFinder | Running | 저평가 가치주 탐색. 실제 자금 투입, 20년 이상 장기 실험 | 레포 |
| chart_pattern_radar | Running | 장기 투자용 차트 패턴 탐지. 실제 자금 투입, 20년 이상 장기 실험 | 레포 |
| income_tax_agent | Build | 소득세 신고 자동화 | 레포 |
| hangeul-key-helper | Build | macOS 한영 전환 문제 해결 과정을 자동화. 배포 전 | 레포 |

## 구조

```
y-minion/
├─ README.md                    # 생성물. 마커 사이 구간만 스크립트가 다시 씀
├─ projects.toml                # 프로젝트 표 원본 (Milo가 직접 수정)
├─ scripts/generate.py          # 커밋 수집 → SVG 2개 + README 구간 생성
├─ assets/commit-clock.svg      # 생성물
├─ assets/stats.svg             # 생성물
├─ profile-3d-contrib/          # 3D 잔디 Action 생성물
├─ .github/workflows/profile.yml
└─ .gitignore                   # .superpowers/
```

### 데이터 수집 (`scripts/generate.py`)

- Python 3.11 이상, 표준 라이브러리만 쓴다 (`urllib`, `json`, `tomllib`, `zoneinfo`).
- **대상 레포:**
  - `y-minion`이 소유한 공개 레포 중 fork가 아닌 것
  - `projects.toml`의 `extra_repos`에 적은 레포 (최소 `BFE-Hub/BFE_Hub`)
- **커밋 수집:** 각 레포의 `GET /repos/{owner}/{repo}/commits?author=y-minion`를 끝까지 페이지네이션한다.
  - 기본 브랜치 기준이고, SHA로 중복을 제거한다.
  - 빈 레포가 돌려주는 409 응답은 건너뛴다.
- **시간대:** 커밋 author date를 `Asia/Seoul`로 변환한다.
- **집계 항목:**
  - 총 커밋 수
  - 0~23시 시간대별 분포
  - 요일별 분포
  - 심야(00–06시) 비율
  - 최다 시간대, 최다 요일
  - 공개 레포 수
- **인증:** 환경 변수 `GITHUB_TOKEN`을 쓴다. Action 기본 토큰이면 충분하다.

### 렌더링

- **`assets/commit-clock.svg`:** 24칸 방사형 막대로 그린 시간대별 커밋 분포다. 00/06/12/18 눈금, 최다 시간 표기, "공개 레포 기준 · 갱신일"을 넣는다.
- **`assets/stats.svg`:** 숫자 카드다. 총 커밋, 심야 커밋 비율, 최다 요일, 최다 시간, 공개 레포 수를 보여준다.
- **색:** Git Block 잔디와 한 세트로 보이게 맞춘다. Git Block은 흰 배경에 빨강, 노랑, 파랑, 초록 장난감 블록 색(hsl 350/48/242/125)이다. 커밋 시계는 시간대 네 구간에 이 네 색을 쓴다.
- **README 반영:** 두 SVG는 상대 경로 이미지로 넣고 나란히 배치한다. 표는 `projects.toml`에서 마크다운 표로 생성한다.
- **README 구간:** `<!-- START:projects -->` ~ `<!-- END:projects -->` 같은 마커 구간만 교체한다. 헤더 등 나머지는 손으로 편집할 수 있다.

### Action (`.github/workflows/profile.yml`)

- **트리거:**
  - `schedule: cron "0 18 * * *"` (한국 시간 새벽 3시)
  - `workflow_dispatch`
  - `main`에 `projects.toml`, `scripts/**` 변경을 push할 때
- **권한:** `permissions: contents: write`
- **단계:**
  1. checkout
  2. `yoshi389111/github-profile-3d-contrib@latest` (`USERNAME: y-minion`)
  3. setup-python
  4. `python scripts/generate.py`
  5. 변경이 있을 때만 커밋하고 push한다
- **무한 루프 방지:** 봇 커밋이 다시 트리거하지 않게 한다. 생성물 경로는 push 트리거에서 제외한다.

## 검증

- 로컬에서 `GITHUB_TOKEN=$(gh auth token) python scripts/generate.py`를 실행한다.
  - SVG 두 개와 README가 생성되는지 확인한다.
  - 총 커밋 수가 `gh api`로 따로 센 값과 일치하는지 확인한다.
- 브라우저에서 SVG를 열어 GitHub 라이트와 다크 배경 위 가독성을 모두 확인한다.
- push 후 Action을 수동 실행해서 성공하는지, 프로필 페이지 렌더링이 정상인지 확인한다.

## 설계 중 내가 정한 것 (Milo 확인 필요)

- 집계 범위는 **공개 레포만**이다.
- `income_tax_agent` 설명에서 **"부업용"이라는 표현은 뺐다.** 재직 중에 공개 프로필에 부업을 적는 게 부담일 수 있어서다.
- BFEHub 링크는 소스 레포로 한다. 크롬 웹스토어 주소를 받으면 같이 넣는다.
- 프로젝트 데이터는 YAML 대신 **TOML**로 둔다. 표준 라이브러리만으로 읽을 수 있어서다.
- 갱신 시각은 매일 새벽 3시(KST)다.

## 빌더에게 맡기는 것

- SVG 세부 디자인: 크기, 폰트, 여백, 라벨 위치. 단, 위 색 규칙은 지킨다.
- README 안의 정렬 방식. 가운데 정렬 등.
