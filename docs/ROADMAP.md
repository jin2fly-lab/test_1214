# ROADMAP — Wagtail · Django · Python 현대화 로드맵

작성일 2026-12-14 · 성격: **설계 문서**. 이 문서를 쓰는 동안 앱 코드, 테스트, 의존성, 설정은 바꾸지 않았다.
저장 위치: 요청의 `~~~`가 비어 있어 `docs/`에 두었다(CLAUDE.md §2.2에 행 추가). 단계별 실행·검증·리뷰 결과는 **부록 A·B에 누적**한다(단일 파일).
표기: ✅ 이번에 직접 실행·확인 / 🔎 공식 문서를 하위 조사로 읽은 것(착수 전 해당 URL로 다시 확인) / ⚠️ 확인하지 못함(추측) / 🅓 사용자 결정 필요(§3)

---

## 0. 두괄식 요약

### 최상위 목적
**기존 기능을 하나도 잃지 않고** 지원이 끝난 스택(Python 3.10 · Django 4.0 · Wagtail 2.16)을 지원되는 LTS 스택으로 올린다. 테스트 없이 올리지 않는다(CLAUDE.md §1).

### 목표 스택 (🅓 D-1 확정 전 권장안)
| 항목 | 현재 ✅ | 목표(권장) | 근거 |
|---|---|---|---|
| Python | 3.10.22 | **3.12** | 3.10은 2026-10-01 지원 종료 🔎 |
| Django | 4.0.10 | **5.2 LTS** | 4.0은 2023-04 종료, 4.2 LTS도 2026-04 보안 지원 종료 🔎. 5.2 LTS는 2028-04까지 🔎 |
| Wagtail | 2.16.3 | **7.0 LTS** | 7.0은 Django 4.2·5.1·5.2, Python 3.9–3.13 지원 🔎 |

### 완료 조건 (모두 충족해야 완료)
| # | 구분 | 조건 | 측정 방법 |
|---|---|---|---|
| Q1 | 정량 | 목표 스택으로 서버가 뜨고 `/` · `/sitemap.xml` · `/api/v2/pages/` 가 200, `/admin/` 은 로그인으로 리다이렉트 | 실제 GET (부록 A 기록) |
| Q2 | 정량 | `check_ids.py` · `check_map.py` 통과, **누락 보고 0** (신규 매핑 포함) | 명령 출력 |
| Q3 | 정량 | 전체 회귀 통과. 기존 24개 테스트의 **기대 값 변경 0건** | `select_tests.py --final --run` 출력 + 테스트 파일 diff |
| Q4 | 정량 | `manage.py check` 이슈 0, `makemigrations --check --dry-run` 변경 없음, 우리 코드가 일으키는 DeprecationWarning 0건 | 명령 출력 (`-W always`) |
| Q5 | 정량 | 기능 73개 중 업그레이드 영향 기능(§6의 P1)은 모두 테스트가 1개 이상 있다 | `check_map.py`의 「테스트 없는 기능」 |
| Q6 | 정성 | ⚠️S 의심 동작 16건의 상태가 단계 전후로 같다(고정한 것은 그대로, 바꾼 것은 결정 기록이 있다) | 비교표 (부록 B) |
| Q7 | 정성 | 단계마다 `review-diff`의 「필수 수정」이 0건이고 부록 B에 누적 기록이 있다 | 부록 B |
| Q8 | 정성 | 어느 단계에서든 직전 단계 태그로 되돌릴 수 있다 | §5.6 롤백 확인 |

---

## 1. 현재 문제 · 근본 원인 · 영향 · 제약 (실제 코드와 실행 결과 근거)

### 1.1 문제
- 지원이 끝난 스택이다(위 표). 보안 패치를 받을 수 없다.
- 2022년에는 자동화 테스트가 없었다. 지금은 **기능 73개 중 23개 등록, 테스트 24개**뿐이다(예정 50개는 테스트 없음).

### 1.2 근본 원인 — 한 번에 올릴 수 없는 이유
공식 문서가 Wagtail 업그레이드를 **한 feature release씩**, Django·Python은 **Wagtail과 별도 단계로** 하라고 안내한다 🔎([Wagtail upgrading](https://docs.wagtail.org/en/stable/releases/upgrading.html)). 호환표가 서로 엇갈린다 🔎:

| Wagtail | 지원 Django | 지원 Python |
|---|---|---|
| 2.16 | 3.2, 4.0 | 3.7–3.10 |
| 3.0 | 3.2, 4.0 | 3.7–3.10 |
| 4.0 / **4.1 LTS** | 3.2, 4.0, 4.1 | 3.7–3.10 / 3.7–3.11 |
| 5.0 | 3.2, 4.1, 4.2 (**4.0 제외**) | 3.7–3.11 |
| **5.2 LTS** | 3.2, 4.1, 4.2 (5.0은 패치에서 추가) | 3.8–3.12 |
| 6.0 | 4.2, 5.0 | 3.8–3.12 |
| **6.3 LTS** | 4.2, 5.0, 5.1 (5.2는 패치에서 추가) | 3.9–3.13 |
| **7.0 LTS** | 4.2, 5.1, 5.2 | 3.9–3.13 |

→ Django 4.0에서 4.2로 가려면 Wagtail이 먼저 4.x를 지나야 하고, Python 3.12는 Django ≥ 4.2.8이 필요하다 🔎. 그래서 **Wagtail → Django → Python → Wagtail → Django** 순으로 번갈아 올라가는 경로가 나온다(§4).

### 1.3 우리 코드에 닿는 항목 (✅ 코드 검색 결과)
| 항목 | 실측 | 닿는 공식 변경 🔎 |
|---|---|---|
| `wagtail.core` 임포트 | 앱 코드 10개 파일 + `tests/factories.py` + **마이그레이션 8개** + `settings/base.py`의 `'wagtail.core'` + `urls.py` | 3.0에서 `wagtail.models` 등으로 이동, **5.0에서 옛 경로 제거**. 공식 `wagtail updatemodulepaths`가 변환 |
| 특수 패널 | `ImageChooserPanel` 16 · `StreamFieldPanel` 11 · `PageChooserPanel` 5 · `SnippetChooserPanel` 2 (임포트 줄 포함 출현 횟수) | 3.0에서 `FieldPanel`로 대체(옛 클래스 5.0 제거) |
| `wagtail.admin.edit_handlers` | `base/models.py` 외 | 3.0에서 `wagtail.admin.panels`로 이동, 5.0 제거 |
| `StreamField` | 7곳(`base`·`blog`·`breads`·`locations`) | 3.0에서 `use_json_field=True` 추가 + **데이터 마이그레이션**, 5.0에서 필수, 6.0에서 불필요 |
| `wagtail.contrib.modeladmin` | `base/wagtail_hooks.py` (F-ADMIN-005) | **6.0에서 제거**(외부 패키지 `wagtail-modeladmin`) |
| `wagtail.search.models.Query` | `search/views.py` (F-SEARCH-007) | 5.0에서 `wagtail.contrib.search_promotions.models.Query`로 이동 |
| `RoutablePageMixin`, `AbstractEmailForm`, API v2, 사이트맵 | 각 1곳 | 이번 조사에서는 해당 항목 없음 ⚠️(릴리스 노트 전체 확인 전) |
| `USE_L10N = True` | `settings/base.py:152`, 테스트 실행 시 `RemovedInDjango50Warning` ✅ | Django 5.0에서 제거 |
| `wagtailfontawesome` 1.1.4 | `pkg_resources`를 쓴다 ✅(경고 출력). `setuptools==81`이 있어야 뜬다(`setup/lock-2022.txt` 주석) | 새 Wagtail에서의 호환은 ⚠️ 미확인 |
| `django-debug-toolbar<4`, `django-taggit 2.1.0`, `django-dotenv` | `requirements/base.txt` | Wagtail 4.0은 taggit 3.0+ 필요 🔎. 나머지 호환 ⚠️ 미확인 |
| **마이그레이션 상태 불일치** | `makemigrations --check`가 `blog/0004_alter_blogpagetag_tag`를 만들려 한다 ✅ | 지금 이미 모델과 마이그레이션이 어긋나 있다. 기존 문제이며 이번 일이 만든 것이 아니다 |
| venv에 `pip` 없음 | `No module named pip` ✅ | 설치는 `.tools`의 `uv`를 써야 한다 🅓 D-7 |

### 1.4 기술적 제약
- 테스트는 Django `TestCase`와 `manage.py test`(`--parallel`은 이 PC에서 멈춤)이다. 전체 24개가 약 3~4초라 **전체 회귀가 싸다**(✅).
- 전역 파일(`settings/*`, `urls.py`, `requirements/*`, 마이그레이션)을 바꾸면 `select_tests.py`는 **전체 실행**으로 넘어간다(`docs/feature_map.json`의 global). 즉 이 로드맵의 대부분 하위 단계는 전체 회귀가 기본이고, 선별 실행은 단계 안의 **잔작업**(코드·템플릿 수정 반복)에서 쓴다.
- **규칙 충돌 1건**: CLAUDE.md §4는 「마이그레이션 파일은 직접 수정하지 않는다」인데, 5.0 이후 옛 마이그레이션의 `wagtail.core` 임포트가 깨진다 → **🅓 D-2**.
- OneDrive 한글 경로, 4코어, 병렬 금지(CLAUDE.md §0).

---

## 2. 참조 공식 문서 (단계에서 기준으로 삼는 URL)

| 약칭 | URL | 쓰는 곳 |
|---|---|---|
| W-UP | https://docs.wagtail.org/en/stable/releases/upgrading.html | 호환표, 업그레이드 절차 |
| W-N.N | `https://docs.wagtail.org/en/stable/releases/<버전>.html` (3.0, 4.0, 4.1, 5.0, 5.1, 5.2, 6.0, 6.1, 6.2, 6.3, 7.0) | 각 하위 단계의 「Upgrade considerations」 |
| W-TEST | https://docs.wagtail.org/en/stable/advanced_topics/testing.html | 테스트 도우미(`WagtailPageTestCase` 등) |
| D-UP | https://docs.djangoproject.com/en/stable/howto/upgrade-version/ | 경고를 켠 채 테스트 → 폐기 항목 정리 → 한 단계씩 |
| D-REL | `https://docs.djangoproject.com/en/<버전>/releases/<버전>/` | Django 단계별 변경 |
| D-DL | https://www.djangoproject.com/download/ | 지원 종료일 |
| PY-V | https://devguide.python.org/versions/ | Python 지원 종료일 |
| CC-HOOK | https://code.claude.com/docs/en/hooks | (선택) 하네스를 훅으로 강제 |

`docs/reports/2026-12-14-workflow-references.md`의 결론(MCP 없이 공식 문서 URL 매핑 우선)을 따른다. MCP 설치는 이 문서의 범위가 아니다.

---

## 3. 시작 전에 정해야 할 결정 🅓

CLAUDE.md §4에 따라 추측하지 않고 묻는다. **권장안**을 첫 줄에 둔다. D-1~D-6은 S1 착수 전 필수, 나머지는 해당 단계 착수 전에 정한다.

| # | 결정 | 권장안 | 대안 | 막히는 단계 |
|---|---|---|---|---|
| D-1 | 최종 목표 버전 | Python 3.12 · Django 5.2 LTS · Wagtail 7.0 LTS | 6.3 LTS에서 멈춤(Django는 4.2라 보안 지원 종료 상태) / 7.4 LTS(🔎 호환표만 확인, 노트 미확인) | S1 |
| D-2 | 옛 마이그레이션 8개의 `wagtail.core` 임포트 경로 수정(§4 예외) | **허용**. 공식 `wagtail updatemodulepaths`가 만든 기계적 치환만, 결정 기록 `docs/decisions/0001-…md` | 불허: 5.0에서 마이그레이션이 깨져 진행 불가 ⚠️(실제 확인은 S2에서) | S2 |
| D-3 | modeladmin 제거(6.0) 대응 | `wagtail-modeladmin` 패키지 추가(새 의존성, F-ADMIN-005 보존이 목적) | 스니펫 뷰셋으로 재작성(변경 범위 큼) | S4 |
| D-4 | 테스트 인프라 호환 변경 허용(§5 · 스킬 쓰기 범위 예외): `tests/factories.py` 임포트 경로 등 | **허용**. 임포트·베이스 클래스 이름만, 기대 값과 단언은 불변. 모든 변경을 부록 A에 기록 | 불허: 임포트가 깨지면 테스트가 실행되지 않음 | S2 |
| D-5 | ⚠️S 의심 동작 16건 | **현재 동작 고정 + 의도 값을 `note`에 기록**. 업그레이드 단계에서 고치지 않는다 | 의도 값으로 수정(별도 작업으로 분리) | S1 |
| D-6 | 신규 DOMAIN 4종(NAV · BLOCK · ERROR · DATA) 승인 | 승인 | 기존 DOMAIN에 편입 | S1 |
| D-7 | 설치 도구: venv에 pip가 없어 `.tools/bootstrap/Scripts/uv.exe` 사용. 캐시는 `.tools` 밖(스크래치패드)으로 | 승인 | `ensurepip`로 pip 추가 | S2 |
| D-8 | `blog/0004` 마이그레이션 불일치 처리 시점 | S2의 Wagtail 4.0(taggit 3.x) 단계에서 새 마이그레이션으로 정리 | 지금 바로 생성 | S2 |
| D-9 | 외부 패키지(`wagtailfontawesome`, `django-debug-toolbar`, `django-dotenv`) 비호환 시 교체·제거 | 비호환이 확인될 때마다 단계 안에서 보고하고 결정 | — | S2~S5 |
| D-10 | 앞서 push된 `bakerydemo/.git_nested_bak/`(255개) 정리 | 추적 해제 커밋만(히스토리 유지) | force push로 히스토리에서 제거(별도 승인) | S1 |
| D-11 | Git 운영 | 단계마다 브랜치 `modernize/sN-<이름>`, 하위 단계 끝마다 사용자가 태그 `modernize-sNx`(커밋·태그는 요청할 때만) | — | S1 |

---

## 4. 로드맵 개요 (5단계 · 하위 단계는 각자 검증)

```
S1 안전망 보강 ─ 버전 변경 없음
   │  (테스트 없는 업그레이드 영향 기능에 테스트를 먼저 만든다)
S2 Wagtail 2.16 → 3.0 → 4.0 → 4.1 LTS ─ 그다음 Django 4.0 → 4.1     [Python 3.10]
S3 Wagtail 4.1 → 5.0 → 5.1 → 5.2 LTS ─ 그다음 Django 4.1 → 4.2 LTS  [Python 3.10]
S4 Python 3.10 → 3.12 ─ 그다음 Wagtail 5.2 → 6.0 → 6.1 → 6.2 → 6.3 LTS   [Django 4.2]
S5 Django 4.2 → 5.2 LTS ─ 그다음 Wagtail 6.3 → 7.0 LTS ─ 최종 종합 검증
```

| 단계 | 한 줄 목적 | 변경 위험 | 되돌리기 | 선행 |
|---|---|---|---|---|
| S1 | 업그레이드가 건드리는 기능의 테스트를 먼저 만든다 | 낮음(테스트·문서만) | 쉬움 | D-1, D-5, D-6, D-10, D-11 |
| S2 | 옛 경로·패널·StreamField JSON 이행 — 가장 많은 코드가 바뀜 | **높음**(마이그레이션 포함) | DB 백업 필요 | S1 게이트 |
| S3 | 옛 API 제거(5.0)에 대응, Django 4.2 LTS 진입 | 중간 | 쉬움 | S2 게이트, D-2 |
| S4 | Python 교체 + modeladmin 제거(6.0)에 대응 | 중간~높음(새 venv, 새 의존성) | venv를 따로 둬 쉬움 | S3 게이트, D-3 |
| S5 | Django 5.x 폐기 항목 정리 후 LTS 진입, 최종 종합 검증 | 중간 | 쉬움 | S4 게이트 |

순서의 근거: ① 안전망이 먼저다(CLAUDE.md §1). ② Wagtail 호환표상 Django 4.2는 Wagtail 5.0 이상에서만, Python 3.12는 Wagtail 5.2 이상에서만 가능하다(§1.2). ③ Django·Python은 Wagtail과 별도 하위 단계로 올려, 실패했을 때 원인이 하나로 좁혀지게 한다 🔎.

---

## 5. 모든 하위 단계에 공통으로 적용하는 실행 절차

### 5.1 한 하위 단계의 루프 (예: S2의 「Wagtail 2.16 → 3.0」)

```
 ① 사전 분석  ──▶ ② 사전 검증(초록 확인) ──▶ ③ 수정(작업 1~3개씩) ──▶ ④ 사후 검증
      ▲                                                               │ 실패 ▼
      │                                                      ⑤ 원인 추적 · 수정 · 재검증
      │                                                               │ 통과
 ⑨ 다음 하위 단계 ◀── ⑧ 게이트 판정 ◀── ⑦ 부록 기록 ◀── ⑥ 코드 리뷰(review-diff)
```

| 칸 | 하는 일 | 쓰는 것 |
|---|---|---|
| ① 사전 분석 | 대상 버전의 공식 노트(W-N.N / D-REL)를 읽고, 우리 코드 검색 결과와 대조해 **바꿀 파일 · 건드리지 않을 파일 · 영향 기능 · 먼저 돌릴 테스트**를 정한다. 코드는 고치지 않는다 | 스킬 `analyze-impact`, `select_tests.py --files <바꿀 파일…>` |
| ② 사전 검증 | 고치기 **전** 상태가 초록인지 확인한다. 아니면 고치지 않고 보고한다 | `check_ids` → `check_map` → `select_tests --final --run` |
| ③ 수정 | 승인된 파일만 고친다. 작업 1~3개로 나누고 하나 끝날 때마다 선별 실행. 변경은 기능·주제 단위로 나눈다 | 스킬 `fix-issue` |
| ④ 사후 검증 | 아래 5.2의 명령을 순서대로 | §5.2 |
| ⑤ 원인 추적 | 실패하면 §5.3 절차 | §5.3 |
| ⑥ 코드 리뷰 | 기준 커밋(직전 단계 태그)부터의 diff를 이 대화를 모르는 눈으로 5축 리뷰 | 스킬 `review-diff` |
| ⑦ 기록 | 부록 A(실행·검증)와 부록 B(리뷰 누적)에 기록한다 | 이 문서 |
| ⑧ 게이트 | §5.5 조건을 모두 만족해야 다음으로 간다 | 이 문서 |

### 5.2 사후 검증 명령 (저장소 루트, 한 줄에 하나씩, 이 순서)

```powershell
bakerydemo\.venv\Scripts\python.exe tools\check_ids.py
bakerydemo\.venv\Scripts\python.exe tools\check_map.py
bakerydemo\.venv\Scripts\python.exe tools\select_tests.py            # 변경 분석(diff 기반 영향 기능·선별 테스트·누락 보고)
bakerydemo\.venv\Scripts\python.exe tools\select_tests.py --run      # 선별 실행
bakerydemo\.venv\Scripts\python.exe tools\select_tests.py --final --run   # 전체 회귀
```

`bakerydemo/`에서 추가로(스택이 바뀌는 단계의 필수 확인):

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -W always manage.py test bakerydemo.tests      # 경고 수집(RemovedInDjango…Warning 등)
.\.venv\Scripts\python.exe manage.py test bakerydemo.tests --reverse      # 순서 독립성
```

서버 확인(내가 띄운 프로세스만 종료): 새 스택으로 `runserver 8040`을 다시 띄우고 `/`, `/sitemap.xml`, `/api/v2/pages/`는 200, `/admin/`은 로그인으로 리다이렉트인지 GET으로 본다. 기존에 떠 있는 8040 서버(작업 `bgi4v3uom`)는 옛 코드를 메모리에 올린 상태이므로 **재시작이 필요**하다.

### 5.3 테스트 실패 시 (CLAUDE.md §2.1 · §4 준수)

1. **분류한다**:
   | 종류 | 뜻 | 처리 |
   |---|---|---|
   | A 인프라 호환 | 테스트가 쓰는 임포트·베이스 클래스가 새 버전에서 바뀜 | D-4 범위의 이름·경로만 고친다. 단언·기대 값은 건드리지 않는다 |
   | B 앱 비호환 | 우리 코드가 제거·변경된 API를 씀 | 앱 코드를 고친다(공식 노트의 대체 API) |
   | C 의도된 동작 변경 | 공식 노트에 적힌 동작 변경(예: 8.1의 리다이렉트 자동 생성 조건) | **기대 값을 바꾸지 않는다.** 공식 설정으로 이전 동작을 복원하거나, 불가하면 멈추고 사용자 결정(결정 기록 `docs/decisions/NNNN-…md`) |
   | D 환경 | 패키지 설치·경로·DB | 환경을 고친다 |
2. **재현 명령을 정한다**(실패한 테스트 하나). 그 한 줄을 이미 돌려 출력을 가진 뒤에 원인을 가설로 세운다(`analyze-impact` 철학).
3. **고치고 재검증**한다: 실패 테스트 → 같은 기능의 선별 → 전체 회귀.
4. **두 번 시도해도 안 되면 멈추고 보고**한다(어느 테스트 · 출력 · 시도한 것 · 가설).
5. **금지**: 통과시키려고 기능 명세·기대 결과·테스트 데이터를 바꾸는 것, 테스트를 건너뛰거나 삭제하는 것, 단언을 느슨하게 하는 것. 테스트가 틀려 보이면 고치지 말고 사람에게 묻는다.

### 5.4 하위 단계 전후 영향 범위 분석

- **전**: 바꿀 파일 후보로 `select_tests.py --files …`를 실행해 영향 기능과 「미검증 영향」을 확인한다. 미검증 영향이 있으면 고치기 전에 테스트를 먼저 만든다(S1에서 대부분 해소).
- **후**: 작업 중에는 `select_tests.py`(작업 트리 vs HEAD), 하위 단계 끝에는 `select_tests.py --base <직전 태그> --run`으로 누적 diff를 분석한다.
- 이 로드맵에서는 `requirements/*`, `settings/*`, 마이그레이션이 바뀌므로 **영향 범위를 확정할 수 없는 변경 → 전체 회귀**가 규칙이다(CLAUDE.md §9.4). 선별 결과는 보조 정보로 기록한다.
- 새 `import`·`include`·`{% load %}`로 생기는 기능 간 연결은 도구가 못 잡는다. 리뷰의 매핑 축에서 직접 본다(§9.6).

### 5.5 게이트 (다음 하위 단계로 가는 조건 — 하나라도 어기면 진입 금지)

| # | 조건 | 확인 |
|---|---|---|
| G1 | `check_ids` · `check_map` 통과, **누락 보고 0**(남은 누락은 사유와 함께 사용자 승인) | 출력 |
| G2 | 전체 회귀 통과(기존 24개 + 이미 만든 신규 테스트) — **실패 0, 미실행 0** | `Ran N tests … OK` |
| G3 | 테스트 기대 값 변경 0건 | 테스트 파일 diff(D-4 예외는 임포트·이름만) |
| G4 | `manage.py check` 이슈 0, `makemigrations --check` 변경 없음(의도한 새 마이그레이션 제외) | 출력 |
| G5 | 서버 GET 확인 통과(스택이 바뀐 단계) | 부록 A |
| G6 | `review-diff` 「필수 수정」 0건, 부록 B에 누적 기록 | 부록 B |
| G7 | 사용자 승인(단계 끝 = 사용자 확인 후 다음 단계) | 부록 A 게이트 행 |

### 5.6 안전장치 · 롤백
- **DB**: `bakerydemo/bakerydemodb`(git 무시)는 `migrate`가 바꾼다. 하위 단계 시작 전에 `bakerydemodb.bak-<단계>`로 복사한다(`.gitignore`에 `bakerydemodb*` 패턴 추가가 필요한지 S1에서 확인 ⚠️). 시험은 **복사본**에 먼저 `migrate`해 본다. 테스트 DB는 매번 빈 DB에서 마이그레이션 체인을 처음부터 돌리므로 마이그레이션 체인 검증에 쓴다.
- **환경**: 의존성은 `requirements/base.txt`의 핀을 단계마다 갱신하고, 설치 목록의 핵심 버전을 부록 A에 적는다. 최초 기준은 `setup/lock-2022.txt`다. Python을 바꾸는 S4는 **새 venv**(`bakerydemo/.venv312`, `.gitignore`의 `.venv*/`에 해당)를 만들어 옛 venv를 되돌림 경로로 남긴다. 3.12 인터프리터는 `.tools/python/cpython-3.12.16-…`에 있다 ✅.
- **Git**: 단계 브랜치와 하위 단계 태그(D-11). 기본 브랜치에서는 작업하지 않는다(CLAUDE.md §4). 커밋·push는 요청할 때만.
- **금지**: `git reset --hard`, force push는 승인 없이 하지 않는다(CLAUDE.md §4).

---

## 6. 반드시 보존할 기능 (체크리스트 분석 결과)

출처: `docs/FEATURE_CHECKLIST.md`, `docs/traceability.md`, `docs/feature_map.json`.

### 6.1 이미 테스트가 있는 기능 23개 — 모든 단계의 보존 기준 (✅ 24개 테스트)
| 도메인 | 기능 ID → 테스트 ID |
|---|---|
| HOME·PAGE·GALLERY·FORM·PEOPLE | F-HOME-001 → T-HOME-001-FUNC-001 · F-PAGE-001 → T-PAGE-001-FUNC-001 · F-GALLERY-001 → T-GALLERY-001-FUNC-001 · F-FORM-001 → T-FORM-001-FUNC-001 · F-FORM-002 → T-FORM-002-FUNC-001 · F-PEOPLE-001 → T-PEOPLE-001-FUNC-001 |
| BLOG | F-BLOG-001 → T-BLOG-001-FUNC-001 · F-BLOG-002 → T-BLOG-002-FUNC-001 · F-BLOG-003 → T-BLOG-003-FUNC-001/002 · F-BLOG-004 → T-BLOG-004-FUNC-001 |
| BREAD | F-BREAD-001 → T-BREAD-001-FUNC-001 · F-BREAD-002 → T-BREAD-002-FUNC-001 · F-BREAD-003 → T-BREAD-003-FUNC-001 · F-BREAD-004 → T-BREAD-004-FUNC-001 |
| LOCATION | F-LOCATION-001 → T-LOCATION-001-FUNC-001 · F-LOCATION-002 → T-LOCATION-002-FUNC-001 · F-LOCATION-003 → T-LOCATION-003-FUNC-001 |
| SEARCH·API·SITEMAP·ADMIN | F-SEARCH-001/002/003 → T-SEARCH-001/002/003-FUNC-001 · F-API-001 → T-API-001-FUNC-001 · F-SITEMAP-001 → T-SITEMAP-001-FUNC-001 · F-ADMIN-001 → T-ADMIN-001-SEC-001 |

### 6.2 업그레이드 영향이 큰데 테스트가 없는 예정 기능 — **P1** (S1에서 등록·테스트)
| 묶음 | 기능 ID | 업그레이드와의 연결 |
|---|---|---|
| 편집자 화면 | F-ADMIN-002 · 003 · 004 · 005 · 006 | 패널 이동·교체, modeladmin 제거(6.0), 페이지 생성 계층(`assertCanCreateAt`), 공개 상태 전환 |
| 검색 | F-SEARCH-004 · 005 · 006 · 007 · 008 | `Query` 이동(5.0), `partial_match` 제거(6.0) |
| API·사이트맵 | F-API-002 · 003 · 004 · 005 · F-SITEMAP-002 | API v2·사이트맵 동작 변경(8.1 노트 포함) |
| 스트림 블록 | F-BLOCK-001 ~ 005 | `StreamField` JSON 이행, 블록 템플릿 시그니처 변경(5.2 · 7.0) |
| 내비게이션 | F-NAV-001 ~ 005 | 템플릿 태그 `wagtailcore_tags`, 메뉴 쿼리 |
| 오류 처리 | F-ERROR-001 ~ 003 | URL 설정·핸들러 |
| 초기 데이터 | F-DATA-001 (파괴적 명령: 임시 DB 필수, 별도 승인) | `Query`·모델 필드 이행 후 적재 가능 여부 |

나머지 🆕 기능(P2)은 단계 진행 중 영향 분석에서 필요해지면 추가한다. 도구의 「미검증 영향」이 신호다.

### 6.3 ⚠️S 의심 동작(16건)의 취급 (🅓 D-5 권장안)
현재 동작을 고정하고 의도 값은 `note`에 적는다. 업그레이드 도중 **고치지 않는다**. 대표: S-01 `is_open` 화·목 False(F-LOCATION-002), S-03 빵 1쪽에도 이동 UI(F-BREAD-002), S-09 사이트맵 주소가 Site 레코드의 `:8000`(F-SITEMAP-001). 단계 전후에 상태가 같은지 부록 B에 비교표로 남긴다.

---

## 7. 단계별 상세

각 단계의 공통 형식: **목적 · 선행 조건 · 해결 대상 · 변경 범위(변경 / 변경하지 않음) · 작업 방법 · 예상 결과 · 완료 조건 · 참조(기능 ID · 코드 · 테스트 ID · 하네스) · 위험**.
모든 하위 단계는 §5.1 루프와 §5.5 게이트를 따른다. 아래에는 **그 하위 단계만의 내용**을 적는다.

---

### S1. 안전망 보강 (버전 변경 없음)

| 항목 | 내용 |
|---|---|
| 목적 | 업그레이드가 건드리는 기능에 테스트가 없어서 회귀를 못 잡는 상태를 없앤다 |
| 선행 조건 | 결정 D-1 · D-5 · D-6 · D-10 · D-11 |
| 해결 대상 | 예정 기능 중 P1(§6.2) 약 33개에 테스트 없음, 마이그레이션 상태 불일치 기록, 폐기 경고 기준선 없음 |
| 변경 범위 | **변경**: `bakerydemo/bakerydemo/tests/`, `docs/features.md`, `docs/traceability.md`, `docs/feature_map.json`, `docs/FEATURE_MAP.md`(생성), `docs/glossary.md`(D-6) / **변경하지 않음**: 앱 코드, `requirements/`, 설정, 마이그레이션 |
| 사용 스킬 | `feature-tests`(기능 묶음 단위) → `review-diff` |

**작업 방법**
1. D-6 승인 후 `glossary.md`에 NAV · BLOCK · ERROR · DATA를 추가하고, P1 기능을 `features.md`에 등록한다(ID는 `FEATURE_CHECKLIST.md`에서 이미 부여됨 — 승인 후 확정).
2. **기준선 기록**(변경 없이 측정): `manage.py check`, `makemigrations --check --dry-run`(`blog/0004` 불일치), `-W always` 경고 목록(`USE_L10N`, `pkg_resources`), `.env` 없음 경고 → 부록 A S1 기록에 붙인다.
3. 묶음 순서(작게 세로로): ADMIN → SEARCH → BLOCK → NAV → API·SITEMAP → ERROR. 묶음마다 `feature-tests`를 돌린다(표 먼저 보여주기 → 규칙으로 정답 계산 → 테스트 → 매핑 → 검사 → 비교표).
4. ⚠️S 동작은 현재 값을 고정하고 `note`에 의도 값을 적는다(D-5).
5. F-DATA-001은 임시 DB를 쓰는 별도 승인 후에만 만든다.
6. 매핑 갱신(CLAUDE.md §9): `@covers`, `traceability.md`, `feature_map.json`, `check_map.py --render`.

**예상 결과**: 기능 73개 중 P1 전부에 테스트가 생기고, 전체 회귀 개수가 24개에서 늘어난다(정확한 수는 S1 보고에서 확정). 앱 코드 diff는 0.

**완료 조건**: ① P1 기능마다 테스트 ≥ 1 ② `check_ids` · `check_map` 통과, 누락 0 ③ `select_tests --final --run` 통과, `--reverse`도 통과 ④ 테스트 디렉터리 밖의 앱 코드 diff 0 ⑤ 기준선 기록 완료 ⑥ `review-diff` 필수 수정 0 ⑦ 사용자 승인.

**참조**: 기능 ID § 6.2, 코드는 `docs/feature_map.json`의 각 기능 `direct`, 테스트 규칙 `docs/TEST_STANDARD.md`, 하네스 §5.2.

**위험**: 테스트가 현재 버그까지 고정할 수 있다(→ D-5의 `note`로 구분). 외부 호출(F-BLOCK-005 임베드)과 메일(F-FORM-004)은 모의 없이 만들 수 없다 → 범위를 사용자에게 확인한다.

---

### S2. Wagtail 2.16 → 4.1 LTS, 이어서 Django 4.0 → 4.1 (Python 3.10 유지)

| 항목 | 내용 |
|---|---|
| 목적 | 옛 모듈 경로·패널·StreamField 저장 방식을 새 방식으로 이행하고 4.1 LTS까지 올린다 |
| 선행 조건 | S1 게이트 통과, D-2 · D-4 · D-7 · D-8 · D-9, DB 백업 |
| 해결 대상 | §1.3의 `wagtail.core`·패널·`StreamField`·`Query`(5.0 대비)·taggit·마이그레이션 불일치 |
| 변경 범위 | **변경**: `base/` `blog/` `breads/` `locations/` `search/` `api.py` `urls.py`의 임포트·패널, `settings/base.py`의 `'wagtail.core'` → `'wagtail'`, `requirements/base.txt` 핀, 새 마이그레이션(JSON 이행, `blog/0004` 정리), 옛 마이그레이션 8개의 임포트 경로(D-2), `tests/factories.py` 임포트(D-4) / **변경하지 않음**: 테스트 단언·기대 값, 템플릿 출력 형태, 데이터(샘플 DB는 복사본에서만 이행 시험), `tools/`, `.claude/` |

**하위 단계**

| 하위 | 대상 | 핵심 작업 (공식 근거) | 닿는 기능 → 검증 테스트 |
|---|---|---|---|
| S2a | Wagtail 2.16 → 3.0 (Django 4.0) | W-3.0: `wagtail updatemodulepaths`로 경로 변환 🔎. `ImageChooserPanel`·`StreamFieldPanel`·`PageChooserPanel`·`SnippetChooserPanel` → `FieldPanel`. `StreamField(..., use_json_field=True)` 7곳 + `makemigrations`·`migrate` 🔎(데이터 이행: 복사 DB로 먼저) | 전부(전체 회귀). 특히 편집 모델 필드: F-BLOG-001~004, F-BREAD-001~004, F-LOCATION-001~003, F-HOME-001, F-PAGE-001, F-GALLERY-001, F-FORM-001/002 |
| S2b | 3.0 → 4.0 (Django 4.0) | W-4.0: taggit 3.0+ 필요(Django 4.1 대비) 🔎. `PageRevision` → `Revision` 등 이름 변경 중 **우리 코드에 해당하는 것만** 검색으로 확인(`get_latest_revision_as_page` 등) ⚠️ 해당 여부 미확인. D-8: `blog/0004` 정리 | F-BLOG-003(태그), F-BLOG-001/002 → T-BLOG-001/002/003-FUNC |
| S2c | 4.0 → 4.1 LTS (Django 4.0) | W-4.1: 업그레이드 후 `manage.py rebuild_references_index` 🔎. 테스트 베이스 `WagtailPageTestCase` 권장(우리는 `django.test.TestCase`라 영향 없음 ✅) | F-ADMIN-* (P1), 전체 |
| S2d | Django 4.0 → 4.1 (Wagtail 4.1) | D-UP: `-W always`로 폐기 경고 먼저 정리, D-REL 4.1 노트 | 전체. 경고 목록이 기준선과 같은지 |

**작업 방법** 각 하위 단계: §5.1 루프 → 게이트 → 태그(D-11). S2a가 가장 크므로 작업을 ① 경로 변환 ② 패널 교체 ③ JSON 이행(마이그레이션)으로 나누고 각각 끝날 때 전체 회귀를 돈다.

**예상 결과**: Wagtail 4.1.x · Django 4.1.x · Python 3.10. 화면·API·검색 동작은 전과 같다. 새 마이그레이션이 생긴다.

**완료 조건**: ① G1~G7(각 하위 단계) ② `import wagtail.core` 계열 앱 코드 사용 0 (`grep`으로 확인) ③ `StreamField` 7곳 모두 JSON 이행 완료, 복사 DB로 `migrate` 성공 ④ `rebuild_references_index` 실행 기록 ⑤ 서버 GET 통과 ⑥ 기준선 대비 새 경고 0(우리 코드 기인).

**참조**: 기능 → §6.1 전체와 F-ADMIN-004~006, 코드 → `feature_map.json`의 `global`(설정·마이그레이션·requirements) + 각 기능 `direct`, 하네스 → §5.2 전체.

**위험**: 데이터 이행 실패(→ 복사 DB 선시험 + 백업), 마이그레이션 수정 규칙(D-2), 외부 패키지 비호환(D-9: `wagtailfontawesome`가 먼저 터질 가능성 ⚠️). 새 마이그레이션 번호가 `feature_map.json`의 `**/migrations/*.py` global에 들어 있어 매핑 누락은 생기지 않는다 ✅(`check_map`로 확인).

---

### S3. Wagtail 4.1 → 5.2 LTS, 이어서 Django 4.1 → 4.2 LTS (Python 3.10)

| 항목 | 내용 |
|---|---|
| 목적 | 5.0에서 제거되는 옛 API에 모두 대응하고 Django 4.2 LTS에 진입한다 |
| 선행 조건 | S2 게이트 통과(특히 S2에서 옛 경로·옛 패널이 모두 사라졌을 것) |
| 해결 대상 | 5.0의 제거 항목, `Query` 이동, `use_json_field` 필수, 4.2 호환 |
| 변경 범위 | **변경**: `search/views.py`(`Query` 임포트), `settings/base.py`(`wagtail.contrib.search_promotions` 마이그레이션 확인), `requirements/base.txt`, 필요 시 템플릿의 변경된 블록 시그니처 / **변경하지 않음**: 테스트 기대 값, 데이터 |

| 하위 | 대상 | 핵심 작업 | 닿는 기능 → 검증 테스트 |
|---|---|---|---|
| S3a | 4.1 → 5.0 (Django 4.1) | W-5.0: Django 4.0 지원 제거(이미 4.1) 🔎, **옛 모듈 경로·`edit_handlers`·특수 패널 제거** 🔎, `wagtailsearch.Query` → `wagtail.contrib.search_promotions.models.Query` 🔎 | F-SEARCH-002/003/007 → T-SEARCH-001/002/003-FUNC-001 + S1의 SEARCH-007 테스트 |
| S3b | 5.0 → 5.1 | W-5.1 노트를 읽고 해당 항목만(**이번 조사에서 5.1 노트는 읽지 않음** ⚠️) | 전체 |
| S3c | 5.1 → 5.2 LTS | W-5.2: `Block.get_template` 시그니처 변경, `page_perms` 인자, `ModelViewSet` URL 변경 🔎 → 우리 `base/blocks.py` · 템플릿 확인 | F-BLOCK-001~005(S1), F-ADMIN-004 |
| S3d | Django 4.1 → 4.2 LTS | D-UP + D-REL 4.2. `django.utils.encoding` 등 폐기 항목은 앞서 검색상 해당 없음 ✅ | 전체 |

**예상 결과**: Wagtail 5.2.x · Django 4.2.x. 검색 기록(`Query`) 동작이 유지된다.

**완료 조건**: G1~G7 각 하위 단계 + ① 앱 코드에서 5.0 제거 대상 사용 0 ② 검색 기록 테스트(F-SEARCH-007) 통과 ③ 서버 GET 통과.

**참조**: F-SEARCH-001~008, F-BLOCK-001~005, F-ADMIN-004~006. 코드: `search/views.py`, `base/blocks.py`, `templates/blocks/*`, `settings/base.py`.

**위험**: `Query` 데이터 테이블 이행(복사 DB 선시험), 5.1 노트 미확인 부분.

---

### S4. Python 3.10 → 3.12, 이어서 Wagtail 5.2 → 6.3 LTS (Django 4.2)

| 항목 | 내용 |
|---|---|
| 목적 | 지원 종료된 Python을 교체하고 modeladmin 제거(6.0)에 대응한다 |
| 선행 조건 | S3 게이트 통과, D-3 결정, D-7(uv 사용 승인) |
| 해결 대상 | Python 3.10 EOL(2026-10-01) 🔎, `modeladmin`(F-ADMIN-005), `use_json_field` 불필요(6.0), `wagtailfontawesome`의 `pkg_resources` |
| 변경 범위 | **변경**: 새 venv `bakerydemo/.venv312`, `requirements/base.txt`, `base/wagtail_hooks.py`(D-3 결과), `StreamField`의 `use_json_field`(선택 정리) / **변경하지 않음**: 테스트 기대 값, 앱 기능 코드 |

| 하위 | 대상 | 핵심 작업 | 닿는 기능 → 검증 |
|---|---|---|---|
| S4a | Python 3.10 → 3.12 (Wagtail 5.2, Django 4.2) | 새 venv를 `.tools`의 3.12.16으로 만들고 5.2·4.2.x(≥ 4.2.8)를 설치 🔎. 옛 venv는 되돌림 경로로 보존 | 전체(전체 회귀). 환경 변화만 있으므로 실패 시 원인은 환경으로 좁혀진다 |
| S4b | 5.2 → 6.0 | W-6.0: **modeladmin 제거 → D-3 대응**, `partial_match` 제거(우리 코드는 `search(…)`만 사용 ✅), `wagtail.tests.utils` → `wagtail.test.utils`(우리 해당 없음 ✅) | F-ADMIN-005(S1 테스트), F-SEARCH-* |
| S4c | 6.0 → 6.1 → 6.2 | 노트 **미확인**(이번 조사에서 읽지 않음) ⚠️ → 하위 단계 ①에서 읽는다 | 전체 |
| S4d | 6.2 → 6.3 LTS | W-6.3: Python 3.9+, `{% locales %}` 등 deprecated, `ImageBlock` 신규(필수 아님) 🔎 | 전체 |

**예상 결과**: Python 3.12 · Wagtail 6.3.x · Django 4.2.x. 관리자 메뉴 구성이 이전과 같다.

**완료 조건**: G1~G7 + ① 새 venv에서 전체 회귀 통과 ② 옛 venv로 되돌릴 수 있음을 확인 ③ F-ADMIN-005 테스트 통과(메뉴 구성 유지) ④ `pkg_resources` 경고 해소 또는 사유 기록.

**참조**: F-ADMIN-002~006, F-SEARCH-*, F-BLOCK-*. 코드: `base/wagtail_hooks.py`, `requirements/base.txt`.

**위험**: D-3의 새 의존성, `wagtailfontawesome` 비호환(D-9), 6.1·6.2 노트 미확인.

---

### S5. Django 4.2 → 5.2 LTS, 이어서 Wagtail 6.3 → 7.0 LTS, 최종 종합 검증

| 항목 | 내용 |
|---|---|
| 목적 | 지원되는 LTS 스택에 도달하고, 전체 기능 보존과 최초 문제 해결을 종합 검증한다 |
| 선행 조건 | S4 게이트 통과 |
| 해결 대상 | `USE_L10N`(Django 5.0 제거) ✅ 경고 확인됨, Django 5.0~5.2 폐기 항목, Wagtail 7.0 변경 |
| 변경 범위 | **변경**: `settings/base.py`(`USE_L10N` 제거), `requirements/base.txt`, Wagtail 7.0 노트가 요구하는 항목(예: `TAG_LIMIT` 등 설정 이름) / **변경하지 않음**: 테스트 기대 값 |

| 하위 | 대상 | 핵심 작업 | 검증 |
|---|---|---|---|
| S5a | Django 4.2 → 5.2 LTS (Wagtail 6.3) | D-UP: `-W always`로 `RemovedInDjango50/51/52Warning` **0건**을 먼저 만든 뒤 올린다 🔎. 5.2 지원은 6.3의 **패치 버전에서 추가**됨 🔎 → 설치되는 6.3.x가 5.2를 지원하는지 노트로 확인 | 전체 회귀 |
| S5b | Wagtail 6.3 → 7.0 LTS | W-7.0: Django 5.2 지원, draft 저장 시 검증 변경, `TAG_LIMIT` 설정 이름 변경, `ModelViewSet` URL 변경 🔎 | 전체. 특히 F-ADMIN-004~006, F-FORM-002 |
| S5c | **최종 종합 검증** | §8 | §8 |

**완료 조건**: G1~G7 + 최상위 완료 조건 Q1~Q8 전부 (§8).

**위험**: 5.2를 지원하는 6.3 패치 버전 확인 필요(⚠️), 7.0 노트 중 우리 코드와의 접점은 §1.3 표 외에 더 있을 수 있음(⚠️ 노트 전체 대조 필요).

---

## 8. 최종 종합 검증 (S5c)

1. **기능 보존**: `select_tests.py --final --run` 전체 통과(실패 0 · 미실행 0), 기존 24개 테스트 기대 값 변경 0건(최초 베이스라인 `legacy-start` 대비 `tests/` diff에서 단언 변경 확인).
2. **문제 해결**: 최초 문제(지원 종료 스택)의 해결을 스택 표와 지원 종료일 표로 확인 — Python 3.12 · Django 5.2 LTS · Wagtail 7.0 LTS의 현재 지원 상태를 PY-V · D-DL · W-UP에서 다시 읽어 기록한다.
3. **경고**: `-W always`로 우리 코드 기인 경고 0, `manage.py check` 이슈 0, `makemigrations --check` 변경 없음.
4. **실행 확인**: 서버 기동 후 GET(`/`, `/sitemap.xml`, `/api/v2/pages/` 200, `/admin/` 리다이렉트). 샘플 DB 복사본에서 `migrate` 성공 확인, 관리자 로그인 이후 화면은 자동 테스트가 없으면 「미검증」으로 보고한다.
5. **⚠️S 비교표**: 16건 모두 단계 전후 상태 동일 또는 결정 기록 있음.
6. **매핑**: `check_ids` · `check_map` 통과, 누락 0, `FEATURE_MAP.md` 최신.
7. **종합 리뷰**: `review-diff`를 `legacy-start`부터의 누적 diff(또는 S1 시작 태그)로 한 번 더 실행하고 부록 B에 기록.
8. **잔여 위험·결정 목록**과 보류 항목(`.git_nested_bak`, 의존성 패키지 교체 등)을 부록 B의 종합에 적는다.

---

## 9. 읽는 사람이 바로 실행하는 순서 (요약)

1. §3의 결정 D-1 · D-5 · D-6 · D-10 · D-11에 답한다.
2. S1을 시작한다: `feature-tests`로 P1 기능 테스트 → 부록 A·B 기록 → 게이트 → 사용자 승인.
3. 이후 각 하위 단계는 §5.1 루프를 그대로 따른다: `analyze-impact` → 사전 검증 → `fix-issue` → 사후 검증(§5.2) → `review-diff` → 부록 기록 → 게이트 판정.
4. 어느 단계에서든 실패·모호함·규칙 충돌이 나오면 멈추고 보고한다(CLAUDE.md §2.1 · §4).

---

## 부록 A. 단계별 실행·검증 기록 (누적 · 아래 양식을 복사해 채운다)

### A.0 양식 (하위 단계 하나당 한 블록)

```markdown
#### [S?x] <대상 한 줄> — 날짜 YYYY-MM-DD
- 기준: 브랜치 `…` / 직전 태그 `…` / 기준 커밋 `…`
- 사전 분석: 바꿀 파일 `…` · 건드리지 않을 파일 `…` · 영향 기능 `F-…` · 미검증 영향 `F-…`
- 사전 검증(수정 전): check_ids `…` / check_map `…` / 전체 회귀 `Ran N tests … OK`
- 작업 내용(작업별 한 줄: 파일 · 무엇을 · 왜): 
- 설치 변경(핵심 패키지 before → after):
- 사후 검증 출력 요약
  | 명령 | 결과(출력 요약 줄 그대로) | 통과 / 실패 / 미실행 |
  |---|---|---|
  | check_ids | | |
  | check_map(누락 보고 포함) | | |
  | select_tests --run(고른 테스트 수) | | |
  | select_tests --final --run | | |
  | manage.py check | | |
  | makemigrations --check --dry-run | | |
  | -W always 경고 수(새 경고 목록) | | |
  | --reverse | | |
  | 서버 GET (/ · /sitemap.xml · /api/v2/pages/ · /admin/) | | |
- 실패와 원인 추적(분류 A/B/C/D · 재현 명령 · 가설 · 고친 곳 · 재검증 결과):
- Git diff 요약(`git diff --stat <기준>`): 
- 변경 사유와 공식 근거 URL:
- 매핑: 추가·삭제·이동한 매핑 `…` / 누락 보고 `…`
- 테스트 인프라 호환 변경(D-4)이 있었는가: 예 / 아니오 (예: 파일 · 바꾼 줄 · 단언 불변 확인)
- 기능 보존 여부: 보존 / 훼손 의심(기능 ID · 근거)
- 잔여 위험:
- 게이트 판정: G1 ☐ G2 ☐ G3 ☐ G4 ☐ G5 ☐ G6 ☐ G7 ☐ → 통과 / 보류
- 사용자 승인: 날짜 · 한 줄
```

### A.1 기록 (여기에 아래로 추가한다)

| 하위 단계 | 상태 | 기록 위치 |
|---|---|---|
| S1 | ✅ 완료(게이트 통과) | 아래 「[S1] 기록」 |
| S2a | ✅ 완료(Wagtail 3.0.3 · Django 4.0.10 · Py 3.10) — 전체 회귀 63개 통과, `check` 이슈 0, `makemigrations --check` 변경 없음, 복사 DB `migrate` 성공(커밋 `f3b9061`) | 아래 「[S2a] 기록」 |
| S2b ~ S2d | ⏸ 중단(사용자 지시 2026-12-14: 진행 완료분까지만 반영) | 미착수. 시간 단축 시도로 목표 스택 직행을 시작했으나 `wagtailfontawesome`의 `pkg_resources` 비호환에서 멈췄고 **미검증 상태라 stash로 보존**(`git stash list`의 「wip: 목표 스택…」) |
| S3a ~ S3d | 미착수 | |
| S4a ~ S4d | 미착수 | |
| S5a ~ S5c | 미착수 | |

#### [S1] 기록 — 안전망 보강 (2026-12-14)
- 기준: 브랜치 `modernize/s1-safety-net` / 기준 커밋 `0b1314d` / 결정 `docs/decisions/0001-modernization-decisions.md`(D-1~D-11 권장안 승인)
- 사전 분석: 바꿀 파일 `bakerydemo/bakerydemo/tests/`(신규 테스트 7개 파일 + factories·base·asserts에 덧붙임), `docs/*` / 건드리지 않은 파일: 앱 코드·`requirements/`·설정·마이그레이션 / 영향 기능: 신규 28개
- 작업 내용:
  - D-6 승인: 용어 사전에 NAV·BLOCK·ERROR·DATA 추가
  - 테스트 작성(서브에이전트 3개 병렬, `feature-tests` 철학, 쓰기 범위는 `tests/`만): ① ADMIN-002~006 · SEARCH-004~008 ② API-002~005 · SITEMAP-002 · ERROR-001~003 ③ BLOCK-001~005 · NAV-001~005
  - 메인 대화가 `features.md` 28개 등록, `traceability.md` 39행 추가, `check_map --render`
  - `.gitignore`에 `bakerydemo/bakerydemodb*` 추가, 기준선 DB 백업(`bakerydemodb.bak-baseline`, git 무시)
  - D-10: `bakerydemo/.git_nested_bak/` 255개 추적 해제를 이 브랜치 커밋에 포함(히스토리는 유지)
- 사후 검증 출력 요약
  | 명령 | 결과 | 판정 |
  |---|---|---|
  | check_ids | `ID 검증 통과: 기능 51개, 테스트 63개` | 통과 |
  | check_map | `기능 73개(등록 51, 예정 22), 테스트 63개, 파일 286개 중 매핑 누락 0개` · `매핑 검증 통과` | 통과 |
  | 전체 회귀 | `Ran 63 tests … OK` | 통과 |
  | --reverse / --shuffle 4242 | `Ran 63 tests … OK` 두 번 | 통과 |
  | review-diff 안의 `select_tests --run` | `Ran 63 tests … OK` | 통과 |
  | 서버 GET | 이 단계는 앱 코드·환경 변경이 없어 해당 없음 | 미실행(사유 있음) |
- 정답과 현재 동작이 달랐던 곳(현재 동작을 고정하고 note 기록, D-5): S-04 빵 라벨 콜론 없음 · S-05 빈 size 제목 출력 없음 · S-09 사이트맵 호스트는 Site 레코드 · S-11 이미지 블록 ` - ` · S-12 디버그 툴바 URL 등록되나 DEBUG 꺼짐 시 404 · 404 화면 `<title>`이 "404 - Page not found"가 아니라 사이트 기본 제목(`base.html`에 title 블록 없음) · ADMIN-004 생성 거부는 403이 아니라 302 `/admin/`. 의심했던 S-10(접두어 활성 오표시)은 **재현되지 않음**(`url_path`가 `/`로 끝남)
- Git diff 요약: 앱 코드 변경 0, 테스트·문서·`.gitignore` 추가, `.git_nested_bak` 255개 삭제
- 매핑: 추가 — 기능 28개 등록, 테스트 39개 traceability 행 / 삭제·이동 없음 / 누락 보고 0
- 테스트 인프라 호환 변경(D-4): 없음(이 단계는 덧붙임만)
- 미작성(범위 밖): F-DATA-001(파괴적 명령, 별도 승인), F-DATA-002 및 나머지 예정 22개(P2)
- 기능 보존: 보존(앱 코드 변경 0) / 잔여 위험: 기능 22개(P2)는 테스트 없음, `test_errors.py`가 `urls.py`를 재실행하며 `sys.modules`를 다룸(병렬 도입 시 재확인)
- 게이트: G1 ☑ G2 ☑ G3 ☑ G4 ☑(`makemigrations`/`check`는 변경 없음) G5 ☑(해당 없음) G6 ☑ G7 ☑(사용자 지시 「추천방향으로 진행」) → **통과**

#### [S2a] 기록 — Wagtail 2.16 → 3.0 (2026-12-14, 브랜치 `modernize/s2-wagtail-4.1`, 커밋 `f3b9061`)
- 변경: `requirements/base.txt`(wagtail 3.0.x) · `wagtail updatemodulepaths`(앱 코드 10개 + `tests/factories.py` 1개 + 옛 마이그레이션 8개, **경로 치환만**, D-2·D-4) · 특수 패널 4종 → `FieldPanel` · `StreamField` 7곳 `use_json_field=True` · `BASE_URL` → `WAGTAILADMIN_BASE_URL` · 새 마이그레이션 4개(base 0007, blog 0004, breads 0004, locations 0005; `blog/0004`의 태그 불일치도 함께 정리됨, D-8)
- 설치 변경: wagtail 2.16.3 → 3.0.3, django-modelcluster 5.3 → 6.3, django-permissionedforms 0.1 추가 (Django 4.0.10 · taggit 2.1.0 유지)
- 검증(출력): `check_ids` 통과(기능 51 · 테스트 63) · `check_map` 통과(누락 0) · `manage.py check` 이슈 0 · `makemigrations --check` 변경 없음 · 전체 회귀 `Ran 63 tests … OK` · 복사 DB(`migrate` 10개 적용 OK, 본문 컬럼 길이 전후 동일)
- 남은 경고: `RemovedInDjango50Warning`(USE_L10N), Pillow `ANTIALIAS`(willow 1.4.1), `pkg_resources`
- 테스트 인프라 변경(D-4): `tests/factories.py` 임포트 경로 1줄만, 단언 불변
- 리뷰: 이 하위 단계는 사용자 시간 단축 지시로 별도 `review-diff`를 돌리지 않았다(미실행). S1 리뷰만 B.1a에 있다
- 게이트: G1 ☑ G2 ☑ G3 ☑ G4 ☑ G5 미실행(서버 GET 생략) G6 미실행 G7 ☑(사용자 지시로 여기까지 반영)

#### 기준선 (현재 상태 ✅ 2026-12-14 측정, S1 시작 전)
- 스택: Python 3.10.22 · Django 4.0.10 · Wagtail 2.16.3 (`setup/lock-2022.txt`)
- 기능 73개(등록 23 · 예정 50), 테스트 24개, 앱 마이그레이션 16개, 매핑 누락 0
- `manage.py check`: 이슈 0 · `makemigrations --check`: `blog/0004_alter_blogpagetag_tag` 생성 필요(기존 불일치)
- `-W always` 경고: `RemovedInDjango50Warning`(USE_L10N), `pkg_resources` 사용 중단 경고, `.env` 없음 경고
- 전체 회귀: `Ran 24 tests … OK`

---

## 부록 B. 코드 리뷰 누적 기록 (단일 로그 · 단계마다 한 블록씩 추가)

### B.0 양식 (`review-diff`의 반환을 그대로 옮긴다 — CLAUDE.md §8, §2.1)

```markdown
#### [S?x] 리뷰 — 날짜 · 기준 `…`
- 결론 한 줄: 필수 수정 N건 / 병합 가능: 가능 · 수정 후 가능 · 불가
- 확인 결과
  | 축 | 항목 | 결과 | 근거(파일:줄 또는 명령 출력) |
  |---|---|---|---|
  | 범위 | | | |
  | 기능 보존 | | | |
  | 매핑 | (새 import·include·load가 다른 기능을 쓰는가) | | |
  | 명세 | (공식 노트 항목과의 일치) | | |
  | 표준 | | | |
- 지적
  | 구분(필수 수정 / 참고) | 파일:줄 | 내용 | 고칠 방법 | 처리(수정함 / 보류 / 사유) |
  |---|---|---|---|---|
- 판단 보류 목록:
- 직접 확인하지 못한 것(추측):
- 테스트 실행 현황: 통과 N · 실패 N · 미실행 N (미실행 사유)
- ⚠️S 비교표(전 / 후 / 동일 여부):
- 다음 단계 진입: 가능 / 불가(사유)
```

### B.1 누적 로그 (아래로 추가한다)

| 순번 | 하위 단계 | 날짜 | 필수 수정 | 참고 | 판정 |
|---|---|---|---|---|---|
| 1 | S1 | 2026-12-14 | 0 | 3 | ✅ 통과 → S2 진입 |

### B.1a 리뷰 기록

#### [S1] 리뷰 — 2026-12-14 · 기준 `HEAD(0b1314d)` (`review-diff`)
- 결론: **필수 수정 0건 / 병합 가능**
- 확인: 범위(앱 코드·requirements·설정·마이그레이션 변경 없음, `.git_nested_bak` 삭제 255개는 D-10) ✔ · 기능(`select_tests --run`: `Ran 63 tests … OK`) ✔ · 매핑(`check_ids`·`check_map` 통과, 누락 0, 새 import·include 없음) ✔ · 명세(신규 28개 기능 테스트 존재) ✔ · 표준(120자 초과 없음) ✔
- 지적(참고 3건): ① `test_errors.py:11-14` `urls.py`를 `importlib`로 재실행하고 `sys.modules`를 다룸 — 병렬 도입 때 재확인 ② `F-ERROR-003`의 direct가 `urls.py`뿐(테스트는 `settings.MIDDLEWARE`도 단언) — settings는 global이라 누락 없음 ③ 404 제목 테스트가 `base.html` 구조에 의존 — LAYOUT consumers에 이미 포함, 조치 불필요
- 판단 보류: 없음
- 리뷰가 확인하지 못한 것(추측): `FEATURE_MAP.md` 표 대조는 `check_map` 통과로 갈음, 체크리스트 기대 결과와 단언의 1:1 대조는 하지 않음(서브에이전트 보고의 비교표로 갈음)
- 다음 단계 진입: 가능

### B.2 최종 종합 (S5c 이후 작성)
- 최상위 완료 조건 Q1~Q8 충족 표 / 잔여 위험 / 보류 결정 / 후속 제안
