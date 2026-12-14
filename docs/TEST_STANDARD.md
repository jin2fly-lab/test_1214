# TEST_STANDARD — Fixture · Factory · Parameterized Testing 공통 설계 기준

작성일 2026-12-14 · 상태: **설계 기준(문서)**. 이 문서를 승인하기 전에는 테스트·소스를 바꾸지 않는다.
상위 규칙: `CLAUDE.md` §5(테스트 표준)·§6(ID). 기능 목록: `docs/FEATURE_CHECKLIST.md`. 기존 코드: `bakerydemo/bakerydemo/tests/`.

---

## 1. 전제: 기술 스택과 기존 구조 (확인됨)

| 항목 | 값 | 설계에 주는 영향 |
|---|---|---|
| 테스트 러너 | Django 4.0 `manage.py test`, `unittest` 기반 | pytest 문법(`fixture` 데코레이터, `parametrize`)을 쓰지 않는다. 같은 개념을 아래 대응표로 구현한다 |
| 테스트 DB | SQLite 임시 DB(자동 생성·폐기), `bakerydemodb`와 분리 | 화면용 DB에 의존하지 않는다 |
| 격리 | `django.test.TestCase`가 테스트마다 트랜잭션 롤백. `setUpTestData`에서 만든 객체는 4.0에서 테스트마다 **복사본**으로 제공됨 | 클래스 공통 데이터는 `setUpTestData`, 테스트별 변경은 `setUp` |
| 메일 | 테스트 러너가 자동으로 메모리 백엔드로 교체 | 메일 검증은 `django.core.mail.outbox` |
| 순서·병렬 도구 | `--reverse` · `--shuffle [SEED]` · `--parallel` 지원 | 독립성 검증에 사용. 단 **이 PC에서 `--parallel 2`는 5분 안에 끝나지 않았다**(Windows 생성 방식 추정, 미확인). 병렬은 표준 검증에서 제외한다 |
| Wagtail 2.16 | 페이지 전용 베이스 `wagtail.tests.utils.WagtailPageTests`, 폼 데이터 도우미 `wagtail.tests.utils.form_data`, 이미지 도우미 `wagtail.images.tests.utils.get_test_image_file` | 상위 버전에서는 클래스 이름·경로가 바뀐다 → **임포트는 `tests/base.py` 한 곳에서만** 한다 |
| 기존 도구 | `ids.py`(`@covers`) · `base.py`(`SiteTestCase`) · `factories.py` · `asserts.py` | 이 문서는 새로 만드는 것이 아니라 **이 네 파일을 확장**하는 기준이다 |

**현재 상태 점검(실행 확인)**: 기존 24개 테스트는 `--reverse`와 `--shuffle 12345`에서도 모두 통과했다(= 현재 테스트 간 순서 의존 없음).

### pytest 개념 ↔ 이 프로젝트 구현
| 개념 | 이 프로젝트에서의 구현 |
|---|---|
| fixture(환경 준비·정리) | `tests/base.py`의 베이스 클래스(`setUpTestData`·`setUp`·`addCleanup`)와 `tests/fixtures.py`의 컨텍스트 매니저 |
| factory(데이터 생성) | `tests/factories.py`의 `make_*` 함수 |
| parametrize | `tests/cases.py`의 `Case` 데이터 + `run_cases` 도우미(내부는 `subTest`) |

---

## 2. Fixture 기준 (환경 설정 · 초기화 · 정리 · 독립성)

### 2.1 계층
| 계층 | 위치 | 책임 | 규칙 |
|---|---|---|---|
| 클래스 공통 | `SiteTestCase.setUpTestData` | DS-1(홈이 사이트 루트인 빈 사이트) | **읽기 전용**으로만 쓴다. 테스트 안에서 `cls.home` 등을 수정하지 않는다 |
| 테스트별 | `setUp` | 그 테스트가 바꿔도 되는 데이터(목록 페이지, 글 등) | `setUp`에서 만든 것은 롤백으로 자동 정리된다 |
| 외부 자원 | `addCleanup` | 임시 폴더, 모의(mock), 설정 변경 | 만든 곳에서 **반드시 정리 등록**한다. `tearDown` 직접 구현 금지 |
| 시간 | `tests/fixtures.py` `frozen_now(dt)` | `locations.models.datetime`을 모의해 현재 시각을 고정 | 모듈 경로 문자열을 테스트에 직접 쓰지 않는다(경로가 바뀌면 한 곳만 고친다) |
| 미디어 | `tests/fixtures.py` `temp_media()` | 임시 `MEDIA_ROOT` + 정리 | 이미지·문서를 쓰는 테스트만 사용. 저장소의 `media/`에 쓰지 않는다 |
| 사용자 | `tests/fixtures.py` `login_as(kind)` | `anonymous` · `superuser` · `staff` | 계정은 테스트가 만든다. 샘플 DB 계정에 의존하지 않는다 |

### 2.2 독립성 · 재현성 규칙
1. 테스트는 다른 테스트가 만든 데이터·실행 순서에 의존하지 않는다. 검증: `--reverse`와 `--shuffle <고정 시드>`가 모두 통과해야 한다.
2. **실제 시계·난수·네트워크·화면용 DB·`manage.py` 명령(`load_initial_data` 등)을 쓰지 않는다.** 시간은 `frozen_now`, 외부 호출은 모의로 막는다.
3. 이름·slug의 유일성은 **팩토리의 순번**이 맡는다(아래 3.3). 같은 입력이면 같은 결과가 나와야 한다(재현성).
4. 클래스 변수에 가변 객체(리스트·딕셔너리)를 두지 않는다. `setUpClass`를 직접 쓰지 않고 `setUpTestData`를 쓴다.
5. 트리 구조 주의(treebeard): 부모 객체로 `add_child`를 이어서 호출하면 메모리 속 자식 수가 낡을 수 있다. **팩토리는 부모를 DB에서 다시 읽어서** 쓴다(`refresh_from_db`).
6. 모든 테스트는 단독 실행(`manage.py test <라벨>`)과 전체 실행에서 같은 결과여야 한다.

### 2.3 환경 설정 한 곳
`tests/base.py`가 다음을 담당한다: `ALLOWED_HOSTS` 재정의(현재 있음), Wagtail 테스트 베이스 임포트 단일 지점, `setUp`에서 팩토리 순번 초기화, 공통 `assert_*` 연결. 테스트 파일은 이 베이스만 상속한다.

---

## 3. Factory 기준 (도메인별 생성 · 기본값 · 재정의 · 의존 · 중복 방지)

### 3.1 형태
- 함수 이름 `make_<모델>(**overrides)`, **저장된 객체를 반환**한다. 기본값은 파일 위쪽의 `DEFAULTS_<모델>` 딕셔너리 한 곳에 둔다.
- 값 재정의는 **키워드 인자만** 받는다(위치 인자 금지). 예: `make_bread(index, title="Bagel", origin=country)`.
- 도메인별 파일 구조는 현재 `factories.py` 한 파일을 유지하되, 함수가 30개를 넘으면 `factories/<도메인>.py`로 나눈다(임포트는 `factories/__init__.py`가 모아서 외부 경로 불변).

### 3.2 기본값과 의존
| 규칙 | 설명 | 예 |
|---|---|---|
| 필수 필드 기본값 제공 | 검증을 통과하는 **최소 유효 데이터**가 기본이다 | `HomePage`는 `hero_text`·`hero_cta`가 없으면 검증 오류 → 기본값에 넣는다 |
| 의존 객체 자동 생성 | 부모·참조는 인자로 받되 **없으면 가장 단순한 것을 자동 생성**한다 | `make_bread(index=None)` → 빵 목록이 없으면 `ensure_bread_index()` |
| 공개 상태 | 기본 `live=True`. 비공개는 `live=False`로 명시 | 상태 케이스(`STATE`)용 |
| 유효성 | 팩토리는 모델 검증(`full_clean`)을 **우회하지 않는다**. 잘못된 데이터가 필요한 케이스는 입력 값을 직접 넘겨 검증 오류를 기대한다 | `lat_long="abc"` → `ValidationError` |
| 반환 | 관계 객체를 함께 만들면 **주 객체 하나**를 반환하고, 나머지는 주 객체에서 접근한다 | `make_location(hours=[…])` → 위치 반환 |

### 3.3 중복 방지
1. **싱글턴은 멱등**: 사이트 루트·푸터 문구·기본 컬렉션처럼 하나만 있어야 하는 것은 `ensure_*`(없으면 만들고 있으면 돌려줌)로 만든다. `make_site()`처럼 여러 번 부르면 상태가 바뀌는 함수는 `ensure_site()`로 바꾼다.
2. **유일 값은 순번으로**: 제목·slug·이름이 필요하고 호출자가 주지 않으면 `"<모델> <순번>"` 형태로 생성한다. 순번은 `tests/factories.py`의 하나의 카운터이며 `base.py`의 `setUp`에서 0으로 되돌린다(재현성).
3. **같은 일을 하는 팩토리를 만들지 않는다.** 새 필드 조합이 필요하면 새 함수가 아니라 기존 `make_*`에 인자로 넘긴다. 반복되는 조합은 `make_<모델>_with_<무엇>` 같은 **얇은 래퍼**로 기존 함수를 호출만 한다.
4. 테스트 파일에서 `Model.objects.create(…)` · `Model(…)` · `add_child(…)`를 직접 쓰지 않는다(팩토리만 쓴다).

### 3.4 도메인별 팩토리 목록 (`docs/FEATURE_CHECKLIST.md`의 DS와 1:1)
| DS | 함수 | 상태 |
|---|---|---|
| DS-1 | `ensure_site` (현 `make_site`) | 이름·멱등성 변경 필요 |
| DS-2 | `make_person` | 있음 |
| DS-3 | `ensure_blog_index` · `make_blog_post(tags, authors, published, live)` | 있음(`live`·`authors` 인자 추가 필요) |
| DS-4 | `ensure_bread_index` · `make_bread(origin, bread_type, ingredients, live)` · `make_country` · `make_bread_type` · `make_ingredient` | 일부만 있음 |
| DS-5 | `ensure_location_index` · `make_location(hours, live)` · `add_hours` | 있음(`hours` 일괄 인자 추가 필요) |
| DS-6 | `make_form_page(fields)` | 필드 목록 인자 추가 필요 |
| DS-7 | `make_collection` · `make_image(collection)` · `make_gallery_page(collection)` | 이미지·컬렉션 없음 |
| DS-8 | `make_user(kind)` (`fixtures.login_as`가 사용) | 없음 |
| DS-9 | `ensure_footer_text(body)` | 없음 |
| DS-10 | `make_stream_body(*blocks)` (블록 JSON 생성) | 없음 |

---

## 4. Parameterized Testing 기준

### 4.1 적용 조건
**하나의 테스트 메서드는 하나의 실행(When) 흐름과 하나의 검증(Then) 흐름만** 가진다. 입력과 기대 값만 다르면 한 메서드에 케이스를 늘리고, 실행·검증 흐름이 다르면 **다른 메서드**(다른 테스트 ID)로 나눈다.

### 4.2 케이스 데이터 구조 (`tests/cases.py`, 신설 제안)
```python
from dataclasses import dataclass
from enum import Enum

class Kind(Enum):            # 기능 체크리스트의 커버리지 분류와 1:1
    NORMAL = "정상"
    BELOW = "직전"           # 경계 직전
    AT = "경계"
    ABOVE = "직후"           # 경계 직후
    INVALID = "비정상"
    MISSING = "누락"
    PERMISSION = "권한"
    STATE = "상태"

@dataclass(frozen=True)
class Case:
    kind: Kind
    label: str               # 한 테스트 안에서 유일한 짧은 이름
    given: dict              # 입력·사전 데이터(팩토리 인자)
    expected: object         # 기대 결과
    note: str = ""           # 선정 근거 또는 의심 항목 번호(예: "S-01")
```
- **ID 체계 유지**: 케이스 행에는 새 ID를 만들지 않는다. 테스트 ID(`T-…`)는 **메서드 단위**이고, 행은 `kind + label`로 식별한다(실패 메시지에 자동 표시).
- 의심 동작(`note="S-01"`)은 기대 값에 **현재 동작을 고정**하고 의도 값을 `note`에 적는 형태를 기본으로 한다(승인 전 기본값, 결정 사항 §7.5-2).

### 4.3 실행 도우미 (`tests/cases.py`)
```python
def run_cases(test, cases, when, then):
    """모든 케이스에 같은 흐름을 적용한다. 실패는 케이스별로 따로 보고된다."""
    for c in cases:
        with test.subTest(kind=c.kind.value, label=c.label):
            actual = when(c.given)      # When
            then(actual, c.expected)    # Then
```
- 테스트 본문은 **Given(케이스 표) → When(`when` 함수) → Then(`then` 함수)** 세 부분으로 읽힌다.
- `when`·`then`이 두 줄을 넘어가면 `tests/asserts.py` 공통 검증으로 올린다.

### 4.4 케이스 표 작성 규칙
1. 케이스는 테스트 메서드 **바로 위 상수**(예: `LOCATION_OPEN_CASES = […]`)로 두고, 기능 체크리스트의 커버리지 행과 같은 순서로 쓴다.
2. 기대 값은 **업무 규칙으로 계산**한 값이다. 지금 화면 값을 베끼지 않는다(`CLAUDE.md` §2.3).
3. 경계는 `BELOW`·`AT`·`ABOVE` 세 행을 한 묶음으로 둔다(예: 09:00 기준 08:59 / 09:00 / 09:01).
4. 한 테스트의 `label`은 중복 금지. 케이스가 12개를 넘으면 도메인 의미가 다른 묶음으로 메서드를 나눈다.
5. 케이스 확장 = **표에 행 추가**. 테스트 본문은 바꾸지 않는다.

---

## 5. 재사용 우선 원칙 (신규·확장 절차)

새 테스트를 쓰기 전에 아래 순서로 검토하고 결과를 보고에 한 줄로 적는다.
1. `docs/FEATURE_CHECKLIST.md`에서 기능 ID와 커버리지 행을 찾는다.
2. 이미 있는 팩토리·`asserts`·`fixtures`·`cases`로 가능한지 확인한다(검색 키워드는 모델 이름과 `make_`·`assert_`).
3. 부족하면 **기존 함수에 인자를 추가**한다. 새 함수는 이름과 용도가 겹치지 않을 때만 만든다.
4. 공통 모듈을 바꿨으면 그것을 쓰는 기존 테스트 전체를 다시 돌린다(`CLAUDE.md` §5.5의 선별 실행 → 마지막에 전체).
5. 같은 일을 하는 도우미가 테스트 파일 안에 생기면 공통 모듈로 옮긴다.

---

## 6. 리뷰 · 하네스 검증 대상

### 6.1 하네스(자동) 규칙 — `tools/check_tests.py`로 구현할 항목(제안)
| 규칙 | 검사 | 방법 |
|---|---|---|
| H-01 | 모든 테스트 메서드에 `@covers`(기능 ID·테스트 ID) | **이미 `check_ids.py`가 검사** |
| H-02 | 테스트 파일에서 `Model.objects.create(` · `add_child(` · `.save()` 직접 호출 금지 | 정적 검색, `factories.py` 제외 |
| H-03 | 테스트 파일 안의 `def make_` · `def _make_` · `def assert_` 정의 금지(공통 모듈에만 허용) | 정적 검색 |
| H-04 | 공통 모듈 간 같은 이름 함수 중복 정의 금지 | 정적 검색(함수 이름 목록) |
| H-05 | `subTest(` 직접 사용 금지, `run_cases` 사용(`cases.py` 제외) | 정적 검색 |
| H-06 | `mock.patch("….datetime")` 직접 사용 금지 → `frozen_now` | 정적 검색 |
| H-07 | 테스트 파일에서 `datetime.now(` · `timezone.now(` · `random` · `time.sleep` · `requests`/`urllib` 사용 금지 | 정적 검색 |
| H-08 | `load_initial_data` · `bakerydemodb` · `call_command(` 사용 금지(예외는 임시 DB 전용 표시가 있는 파일) | 정적 검색 |
| H-09 | `setUpClass` 직접 정의 금지, `setUpTestData`로 만든 `cls.*` 객체의 속성 대입 금지 | 정적 검색(AST) |
| H-10 | `Case`의 `kind` 값 유효성, 한 테스트 안의 `label` 중복 금지 | 케이스 상수 정적 분석 또는 `run_cases` 실행 시 검사 |
| H-11 | 순서 독립성: `--reverse`와 `--shuffle <고정 시드>` 통과 | 실행(전체 회귀 때) |
| H-12 | 재현성: 같은 명령 2회 실행 결과(통과 수) 동일 | 실행 |
| H-13 | Given–When–Then 구분이 보이는 주석 또는 `run_cases` 사용 | 정적 검색(경고) |

실패하면 하네스가 종료 코드 1로 알리고 위반 파일·줄을 출력한다. 실행 순서: `check_ids.py` → `check_tests.py` → `manage.py test`.

### 6.2 리뷰(사람·리뷰 스킬) 체크리스트
- [ ] 기존 팩토리·검증·`Case`를 먼저 찾았는가? (§5 절차 기록이 있는가)
- [ ] 새 도우미가 기존 것과 이름·용도가 겹치지 않는가?
- [ ] 케이스 표만 늘렸는가, 본문 흐름을 바꿨다면 테스트 ID를 나눴는가?
- [ ] 기대 값이 업무 규칙으로 계산된 값인가(화면 값 복사 아님)?
- [ ] 의심 동작을 `note`로 표시하고 현재/의도 값을 구분했는가?
- [ ] 외부 자원(시간·미디어·메일·네트워크)을 `fixtures`로만 다뤘는가?
- [ ] 단독 실행과 `--reverse`가 모두 통과하는가?

---

## 7. 현 구조 → 목표 구조 갭 (구축 단계에서 처리)

| 항목 | 현재 | 목표 | 규모 |
|---|---|---|---|
| 케이스 구조 | 테스트마다 인라인 튜플 + `subTest` | `cases.py`의 `Case`·`run_cases` | 신설 1파일, 기존 4개 테스트 이전 |
| 시간 고정 | `test_locations.py`가 모듈 경로 문자열 상수로 직접 모의 | `fixtures.frozen_now` | 신설 + 1곳 이전 |
| 미디어·사용자 | 없음 | `fixtures.temp_media`·`login_as` | 신설(이미지·관리자 기능용) |
| 팩토리 멱등·순번 | `make_site`가 여러 번 호출 시 상태 변경, 이름 중복 가능 | `ensure_*` + 순번(`setUp`에서 초기화) | 기존 함수 수정 |
| 팩토리 인자 | `live`·`authors`·`hours`·`fields` 등 부족 | §3.4 표 | 기존 함수 수정 |
| 부모 갱신 | 호출 측이 알아서 | 팩토리가 `refresh_from_db` | 기존 함수 수정 |
| 하네스 | `check_ids.py`만 | `check_tests.py` 추가(H-02~H-13) | 신설 |
| Wagtail 베이스 임포트 | 직접 임포트 없음 | `base.py` 한 곳 | 필요할 때 |

**구축 순서(제안)**: ① `cases.py`·`fixtures.py` 신설 → ② 팩토리 정비 → ③ 기존 24개 테스트를 새 구조로 이전하며 24개 모두 통과 확인 → ④ `check_tests.py` → ⑤ 체크리스트의 🆕 기능 테스트 확장.

## 8. 결정 필요 사항
1. 의심 동작(⚠️S) 테스트 기본값: **현재 동작 고정 + 의도 값을 `note`에 기록**(권장) vs 의도 값 기준(실패하는 테스트가 생김)
2. `--parallel`을 표준에서 제외하는 것에 동의하는지(이 PC에서 5분 내 종료되지 않음)
3. `tools/check_tests.py`(H-02~H-13) 구현을 다음 단계로 진행할지
