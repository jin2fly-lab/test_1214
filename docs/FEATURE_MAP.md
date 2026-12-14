# FEATURE_MAP — 기능 · 소스코드 · 테스트 매핑 구조와 운영 기준

작성일 2026-12-14. 이 문서는 **매핑 구조도(설계)** 이고, 맨 아래 표는 `tools/check_map.py --render`가 만든다(직접 고치지 않는다).
상위 규칙: `CLAUDE.md` §9. 기능 목록: `docs/features.md`(등록) · `docs/FEATURE_CHECKLIST.md`(예정 포함).

---

## 1. 구조도

```
기능 ID (F-도메인-NNN)  ← docs/features.md(등록) · docs/FEATURE_CHECKLIST.md(예정)
   │
   ├─(기능 ↔ 코드)── docs/feature_map.json ········ 원본(사람이 편집, 기계 판독)
   │                    ├ features : 기능별 direct(직접) · indirect(간접) 코드
   │                    ├ shared   : 여러 기능이 함께 쓰는 코드 → consumers(기능 와일드카드)
   │                    ├ global   : 바뀌면 영향 범위를 확정할 수 없는 파일 → 전체 테스트
   │                    └ ignore   : 테스트 대상이 아닌 파일(사유 필수)
   │
   └─(기능 ↔ 테스트)─ 테스트 코드의 @covers(기능ID…, test_id=…) ··· 원본(코드가 곧 원본)
                        └ docs/traceability.md : 사람이 보는 표(check_ids.py 가 코드와 대조)

사람이 읽는 표: docs/FEATURE_MAP.md 의 생성 구간  ← feature_map.json + @covers 로 자동 생성
```

- **다대다**: 한 기능은 여러 코드·여러 테스트와, 한 코드(예: `base/models.py`)는 여러 기능과, 한 테스트는 여러 기능(`@covers`에 ID 여러 개)과 연결된다.
- **원본은 한 곳씩만**: 코드 ↔ 기능은 `feature_map.json`, 테스트 ↔ 기능은 `@covers`. 같은 정보를 두 군데 손으로 적지 않는다. MD 표는 파생물이다.
- 파일 단위(와일드카드 포함)로 매핑한다. 함수 이름 변경·리팩터링에 깨지지 않고, git diff(파일 단위)와 바로 맞는다.
- 저장소 기준은 **바깥 저장소(`modernize/`)** 다. 안쪽 `bakerydemo/.git`(실습 원본 이력)은 보지 않는다.

## 2. 의존성 식별 기준 (직접 · 간접 · 공유)

| 구분 | 뜻 | 예 |
|---|---|---|
| direct | 그 기능을 구성하는 코드 | 블로그 목록 = `blog/models.py` + `blog_index_page.html` |
| indirect | 그 기능이 기대는 **다른 기능의 코드** | 홈 추천 섹션(F-HOME-003)은 각 목록 모델의 `children()`을 쓴다 |
| shared | 여러 기능이 함께 쓰는 틀 | LAYOUT(헤더·푸터·메뉴), BLOCKS(스트림 블록), HEADERS(페이지 상단 조각) |
| global | 바뀌면 전부 영향 가능 | 설정, URL, 마이그레이션, 의존성 목록, 테스트 공통 도구 |

식별 방법: ① 모델·뷰·템플릿 파일과 `{% include %}`·`{% extends %}`·`{% load %}` 관계 ② `import` 관계 ③ 설정·URL 등록. 확신할 수 없는 연결은 **넓게** 잡는다(놓치는 것보다 더 돌리는 편이 안전하다).

## 3. 파일 분류 규칙 (git diff 한 파일에 적용되는 순서)

| 순서 | 분류 | 조건 | 선택되는 테스트 |
|---|---|---|---|
| 1 | global | `feature_map.json`의 `global.paths`와 맞음 | **전체** |
| 2 | test | `tests/test_*.py` | 그 파일의 테스트 |
| 3 | ignore | `ignore` 경로와 맞음 | 없음 (문서·도구가 바뀌면 `check_ids`·`check_map` 재실행 알림) |
| 4 | mapped | 어느 기능의 direct/indirect 또는 shared와 맞음 | 연결된 모든 기능의 테스트 |
| 5 | **unmapped** | 위 어디에도 없음 | **전체** + 「매핑 추가 필요」 누락 보고 |

- **영향 범위를 확정할 수 없는 경우는 전체 실행**: global 변경, unmapped 변경, 영향 기능은 있는데 고를 테스트가 없을 때.
- **최종 병합 전**에는 항상 전체 회귀(`--final`).
- 영향 기능 중 **테스트가 없는 기능**은 「미검증 영향」으로 보고한다(실행은 선택된 테스트로 진행하되 누락은 남긴다).

## 4. 도구와 명령

모두 저장소 루트(`modernize/`)에서 앱 가상환경 Python으로 실행한다. 한 줄에 하나씩.

| 하는 일 | 명령 |
|---|---|
| 변경 분석과 선별 결과 보기 | `bakerydemo\.venv\Scripts\python.exe tools\select_tests.py` |
| 선별 테스트 실행 | `bakerydemo\.venv\Scripts\python.exe tools\select_tests.py --run` |
| 기준 바꾸기 / 스테이징만 / 범위 | `--base main` · `--staged` · `--base a..b` |
| 최종 병합 전 전체 회귀 | `bakerydemo\.venv\Scripts\python.exe tools\select_tests.py --final --run` |
| 매핑 검증(누락·불일치 보고) | `bakerydemo\.venv\Scripts\python.exe tools\check_map.py` |
| MD 표 갱신 | `bakerydemo\.venv\Scripts\python.exe tools\check_map.py --render` |
| ID 검증 | `bakerydemo\.venv\Scripts\python.exe tools\check_ids.py` |

`check_map.py` 검사: M-01 ID 형식 · M-02 features.md 기능의 매핑 누락 · M-03 끊어진 참조 · M-04 직접 코드 없음 · M-05 낡은 경로 · M-06 공유 consumers 불일치 · **M-07 매핑되지 않은 새 파일** · M-08 `@covers` 불일치 · M-09 MD 표 동기화.

## 5. 수정 워크플로우에서의 위치

```
1. 수정 전  : check_ids · check_map 통과 확인, (필요하면) 현재 선별 결과 확인
2. 수정     : 코드 / 테스트 / 기능 추가·변경
3. 매핑 갱신: 아래 6번 표의 해당 행을 같은 변경에서 처리
4. 검증     : check_ids → check_map → select_tests --run (선별)
              누락 보고가 나오면 사용자에게 보고(무시하지 않는다)
5. 확장 확인: check_map --render 로 이 MD 표 갱신, 통과 확인
6. 병합 전  : select_tests --final --run (전체 회귀) + check_ids + check_map
```

## 6. 변경 종류별 매핑 갱신 의무 (누락 시 하네스가 실패하거나 보고함)

| 변경 | 같은 변경에서 해야 할 일 | 누락 시 |
|---|---|---|
| 새 기능 추가 | `features.md` 등록 → `feature_map.json`에 기능과 direct 코드 추가 → 테스트(@covers) → `traceability.md` → `--render` | M-02 / M-04 / check_ids |
| 새 소스 파일 추가 | 그 파일을 기능의 direct/indirect, shared, global, ignore 중 한 곳에 추가 | M-07, select_tests는 전체 실행 |
| 소스 파일 이동·이름 변경·삭제 | `feature_map.json`의 경로를 같이 고침 | M-05 |
| 새 테스트 추가 | `@covers(기능ID…, test_id=…)` + `traceability.md` 행 + `--render` | M-08 / check_ids / M-09 |
| 기능 삭제 | `features.md`에서 폐기 목록으로 옮기고 매핑 항목 제거(ID 재사용 금지) | M-03 / check_ids |
| 기능 ↔ 코드 연결 변화(코드가 다른 기능을 쓰기 시작함) | 해당 기능의 indirect 또는 shared consumers에 반영 | 선별 실행이 영향을 놓침(자동 검출 불가 → 리뷰 항목) |
| 예정 기능을 등록으로 승격 | 매핑은 이미 있음. 테스트를 만들고 `features.md`에 등록 | M-02 / check_ids |

**자동으로 잡히지 않는 것**: 새로운 `import`·`include`로 생긴 기능 간 연결은 도구가 알 수 없다. 코드 리뷰 체크리스트(「이 변경이 다른 기능의 코드를 새로 쓰는가?」)로 확인하고, 해당하면 위 표의 「연결 변화」 행을 처리한다.

## 7. 확장 규칙

1. 기능·테스트·코드가 늘 때마다 §6을 같은 변경에서 처리하고, 마지막에 `check_map.py --render`로 이 MD를 갱신한다.
2. 이 MD의 생성 구간은 **직접 고치지 않는다**. 틀리면 `feature_map.json`이나 `@covers`를 고치고 다시 생성한다.
3. 매핑을 바꾼 변경의 보고에는 「추가·삭제·이동한 매핑」과 「누락 보고 결과」를 반드시 적는다.
4. 하네스가 새 종류의 누락을 놓친 사례가 나오면 `check_map.py`에 검사 항목을 더하고 이 문서의 M-번호 목록을 갱신한다.
5. 신규 DOMAIN(NAV 등) 승인으로 ID가 바뀌면 `feature_map.json`·`features.md`·`FEATURE_CHECKLIST.md`를 한 번에 바꾼다(이후 ID는 고정).

## 8. 알려진 한계

- 파일 단위 매핑이라 `base/models.py`처럼 큰 파일을 고치면 그 파일을 쓰는 기능 전체가 선택된다(정밀도보다 안전을 택함).
- 템플릿 안의 `{% include %}` 같은 연결은 사람이 shared에 반영해야 한다. 현재는 LAYOUT·BLOCKS·HEADERS 세 묶음이다.
- 예정 기능 50개는 아직 테스트가 없어 선별 결과에 「미검증 영향」으로 나온다(테스트 구축 단계에서 줄어든다).
- `--parallel`은 이 PC에서 동작하지 않아 사용하지 않는다(`docs/TEST_STANDARD.md`).

---

## 9. 현재 매핑 표 (자동 생성 — 직접 고치지 않는다)

<!-- BEGIN GENERATED MAP -->
| 기능 ID | 기능 | 상태 | 직접 코드 | 간접 코드 | 공유 코드 | 테스트 |
|---|---|---|---|---|---|---|
| F-ADMIN-001 | 관리자 접근 제어 | 등록 | `urls.py` | - | - | T-ADMIN-001-SEC-001 |
| F-ADMIN-002 | 장고 관리자 접근 제어 | 등록 | `urls.py` | - | - | T-ADMIN-002-SEC-001 |
| F-ADMIN-003 | 로그인과 권한 | 등록 | `urls.py` | - | - | T-ADMIN-003-FUNC-001<br>T-ADMIN-003-SEC-001 |
| F-ADMIN-004 | 페이지 생성 계층 제약(화면) | 등록 | `base/models.py`<br>`blog/models.py`<br>`breads/models.py`<br>`locations/models.py` | - | - | T-ADMIN-004-FUNC-001 |
| F-ADMIN-005 | 관리자 메뉴 구성 | 등록 | `base/wagtail_hooks.py` | `base/models.py`<br>`breads/models.py` | - | T-ADMIN-005-FUNC-001 |
| F-ADMIN-006 | 공개 상태 전환 반영 | 등록 | `base/models.py`<br>`blog/models.py`<br>`breads/models.py`<br>`locations/models.py` | - | - | T-ADMIN-006-FUNC-001 |
| F-API-001 | 페이지 API | 등록 | `api.py` | - | - | T-API-001-FUNC-001 |
| F-API-002 | 이미지 API | 등록 | `api.py` | - | - | T-API-002-FUNC-001 |
| F-API-003 | 문서 API | 등록 | `api.py` | - | - | T-API-003-FUNC-001 |
| F-API-004 | 페이지 API 필터 | 등록 | `api.py` | - | - | T-API-004-FUNC-001<br>T-API-004-FUNC-002 |
| F-API-005 | 페이지 API 상세·없는 항목 | 등록 | `api.py` | - | - | T-API-005-FUNC-001 |
| F-BLOCK-001 | 제목 블록 | 등록 | `base/blocks.py`<br>`templates/blocks/heading_block.html` | - | BLOCKS | T-BLOCK-001-FUNC-001<br>T-BLOCK-001-FUNC-002 |
| F-BLOCK-002 | 이미지 블록 | 등록 | `base/blocks.py`<br>`templates/blocks/image_block.html` | - | BLOCKS | T-BLOCK-002-FUNC-001<br>T-BLOCK-002-FUNC-002 |
| F-BLOCK-003 | 인용 블록 | 등록 | `base/blocks.py`<br>`templates/blocks/blockquote.html` | - | BLOCKS | T-BLOCK-003-FUNC-001 |
| F-BLOCK-004 | 문단 블록 | 등록 | `base/blocks.py`<br>`templates/blocks/paragraph_block.html` | - | BLOCKS | T-BLOCK-004-FUNC-001<br>T-BLOCK-004-FUNC-002 |
| F-BLOCK-005 | 임베드 블록 | 등록 | `base/blocks.py`<br>`templates/blocks/embed_block.html` | - | BLOCKS | T-BLOCK-005-FUNC-001 |
| F-BLOG-001 | 블로그 목록 | 등록 | `blog/models.py`<br>`templates/blog/blog_index_page.html`<br>`templates/base/include/header-index.html` | - | LAYOUT, BLOCKS, HEADERS | T-BLOG-001-FUNC-001 |
| F-BLOG-002 | 블로그 상세 | 등록 | `blog/models.py`<br>`templates/blog/blog_page.html`<br>`templates/base/include/header-hero.html` | - | LAYOUT, BLOCKS, HEADERS | T-BLOG-002-FUNC-001 |
| F-BLOG-003 | 태그 아카이브 | 등록 | `blog/models.py`<br>`templates/blog/blog_index_page.html` | - | LAYOUT, BLOCKS, HEADERS | T-BLOG-003-FUNC-001<br>T-BLOG-003-FUNC-002 |
| F-BLOG-004 | 블로그 페이지 계층 제약 | 등록 | `blog/models.py` | - | LAYOUT, BLOCKS, HEADERS | T-BLOG-004-FUNC-001 |
| F-BLOG-005 | 목록의 태그 모음 | 예정 | `blog/models.py`<br>`templates/blog/blog_index_page.html` | - | LAYOUT, BLOCKS, HEADERS | **없음** |
| F-BLOG-006 | 글 상세 메타 | 예정 | `blog/models.py`<br>`templates/blog/blog_page.html` | `base/models.py` | LAYOUT, BLOCKS, HEADERS | **없음** |
| F-BLOG-007 | 글이 없는 목록 안내 | 예정 | `templates/blog/blog_index_page.html` | - | LAYOUT, BLOCKS, HEADERS | **없음** |
| F-BREAD-001 | 빵 목록 | 등록 | `breads/models.py`<br>`templates/breads/breads_index_page.html` | - | LAYOUT, BLOCKS | T-BREAD-001-FUNC-001 |
| F-BREAD-002 | 빵 목록 페이지네이션 | 등록 | `breads/models.py`<br>`templates/breads/breads_index_page.html`<br>`templates/includes/pagination.html` | - | LAYOUT, BLOCKS | T-BREAD-002-FUNC-001 |
| F-BREAD-003 | 빵 상세 | 등록 | `breads/models.py`<br>`templates/breads/bread_page.html` | - | LAYOUT, BLOCKS | T-BREAD-003-FUNC-001 |
| F-BREAD-004 | 빵 페이지 계층 제약 | 등록 | `breads/models.py` | - | LAYOUT, BLOCKS | T-BREAD-004-FUNC-001 |
| F-BREAD-005 | 빵 상세 메타 표시 | 예정 | `breads/models.py`<br>`templates/breads/bread_page.html`<br>`templates/breads/breads_index_page.html` | - | LAYOUT, BLOCKS | **없음** |
| F-BREAD-006 | 빵 목록 정렬 | 예정 | `breads/models.py` | - | LAYOUT, BLOCKS | **없음** |
| F-BREAD-007 | 목록 페이지 이동 표시 | 예정 | `templates/breads/breads_index_page.html`<br>`templates/includes/pagination.html` | - | LAYOUT, BLOCKS | **없음** |
| F-DATA-001 | 초기 데이터 적재 명령 | 예정 | `base/management/commands/load_initial_data.py`<br>`base/fixtures/**` | - | - | **없음** |
| F-DATA-002 | 환경별 설정 분기 | 예정 | `settings/production.py` | - | - | **없음** |
| F-ERROR-001 | 존재하지 않는 주소 | 등록 | `templates/404.html`<br>`templates/500.html` | - | LAYOUT | T-ERROR-001-FUNC-001<br>T-ERROR-001-FUNC-002 |
| F-ERROR-002 | 개발 전용 주소 | 등록 | `urls.py` | - | - | T-ERROR-002-FUNC-001 |
| F-ERROR-003 | 디버그 툴바 노출 | 등록 | `urls.py` | - | - | T-ERROR-003-SEC-001 |
| F-FORM-001 | 폼 페이지 표시 | 등록 | `base/models.py`<br>`templates/base/form_page.html`<br>`templates/base/include/header-hero.html` | - | LAYOUT, BLOCKS, HEADERS | T-FORM-001-FUNC-001 |
| F-FORM-002 | 폼 제출 | 등록 | `base/models.py`<br>`templates/base/form_page.html`<br>`templates/base/form_page_landing.html` | - | LAYOUT, BLOCKS, HEADERS | T-FORM-002-FUNC-001 |
| F-FORM-003 | 폼 입력 검증 | 예정 | `base/models.py`<br>`templates/base/form_page.html` | - | LAYOUT, BLOCKS, HEADERS | **없음** |
| F-FORM-004 | 제출 저장과 메일 발송 | 예정 | `base/models.py` | - | LAYOUT, BLOCKS, HEADERS | **없음** |
| F-FORM-005 | CSRF 보호 | 예정 | `templates/base/form_page.html` | - | LAYOUT, BLOCKS, HEADERS | **없음** |
| F-GALLERY-001 | 갤러리 페이지 표시 | 등록 | `base/models.py`<br>`templates/base/gallery_page.html`<br>`templates/base/include/header-hero.html` | - | LAYOUT, BLOCKS, HEADERS | T-GALLERY-001-FUNC-001 |
| F-GALLERY-002 | 컬렉션 이미지 목록 | 예정 | `base/models.py`<br>`templates/base/gallery_page.html`<br>`templates/tags/gallery.html`<br>`base/templatetags/gallery_tags.py` | - | LAYOUT, BLOCKS, HEADERS | **없음** |
| F-GALLERY-003 | 갤러리 하위 페이지 금지 | 예정 | `base/models.py` | - | LAYOUT, BLOCKS, HEADERS | **없음** |
| F-HOME-001 | 홈페이지 표시 | 등록 | `base/models.py`<br>`templates/base/home_page.html` | - | LAYOUT, BLOCKS | T-HOME-001-FUNC-001 |
| F-HOME-002 | 히어로 CTA 링크 | 예정 | `base/models.py`<br>`templates/base/home_page.html` | - | LAYOUT, BLOCKS | **없음** |
| F-HOME-003 | 추천 섹션 3종 | 예정 | `base/models.py`<br>`templates/base/home_page.html` | `blog/models.py`<br>`breads/models.py`<br>`locations/models.py` | LAYOUT, BLOCKS | **없음** |
| F-HOME-004 | 프로모션 영역 | 예정 | `base/models.py`<br>`templates/base/home_page.html` | - | LAYOUT, BLOCKS | **없음** |
| F-LOCATION-001 | 위치 상세 | 등록 | `locations/models.py`<br>`templates/locations/location_page.html` | - | LAYOUT, BLOCKS | T-LOCATION-001-FUNC-001 |
| F-LOCATION-002 | 영업 중 판정 | 등록 | `locations/models.py`<br>`locations/choices.py` | - | LAYOUT, BLOCKS | T-LOCATION-002-FUNC-001 |
| F-LOCATION-003 | 위치 목록 | 등록 | `locations/models.py`<br>`templates/locations/locations_index_page.html` | - | LAYOUT, BLOCKS | T-LOCATION-003-FUNC-001 |
| F-LOCATION-004 | 영업시간 표 표시 | 예정 | `locations/models.py`<br>`locations/choices.py`<br>`templates/locations/location_page.html` | - | LAYOUT, BLOCKS | **없음** |
| F-LOCATION-005 | 영업 중 안내 문구 | 예정 | `locations/models.py`<br>`templates/locations/location_page.html` | - | LAYOUT, BLOCKS | **없음** |
| F-LOCATION-006 | 좌표 형식 검증 | 예정 | `locations/models.py` | - | LAYOUT, BLOCKS | **없음** |
| F-LOCATION-007 | 매장 목록 정렬·지도 링크 | 예정 | `locations/models.py`<br>`templates/locations/locations_index_page.html` | - | LAYOUT, BLOCKS | **없음** |
| F-NAV-001 | 상단 메뉴 | 등록 | `base/templatetags/navigation_tags.py`<br>`templates/tags/top_menu.html`<br>`templates/includes/header.html` | - | LAYOUT | T-NAV-001-FUNC-001<br>T-NAV-001-FUNC-002<br>T-NAV-001-FUNC-003 |
| F-NAV-002 | 드롭다운 하위 메뉴 | 등록 | `base/templatetags/navigation_tags.py`<br>`templates/tags/top_menu_children.html` | - | LAYOUT | T-NAV-002-FUNC-001 |
| F-NAV-003 | 빵부스러기 | 등록 | `base/templatetags/navigation_tags.py`<br>`templates/tags/breadcrumbs.html` | - | LAYOUT | T-NAV-003-FUNC-001<br>T-NAV-003-FUNC-002 |
| F-NAV-004 | 푸터 문구 | 등록 | `base/templatetags/navigation_tags.py`<br>`templates/base/include/footer_text.html`<br>`templates/includes/footer.html`<br>`base/models.py` | - | LAYOUT | T-NAV-004-FUNC-001<br>T-NAV-004-FUNC-002 |
| F-NAV-005 | 헤더 공통 요소 | 등록 | `templates/includes/header.html`<br>`templates/base.html` | - | LAYOUT | T-NAV-005-FUNC-001 |
| F-PAGE-001 | 표준 페이지 표시 | 등록 | `base/models.py`<br>`templates/base/standard_page.html`<br>`templates/base/include/header.html` | - | LAYOUT, BLOCKS, HEADERS | T-PAGE-001-FUNC-001 |
| F-PAGE-002 | 표준 페이지 대표 이미지 | 예정 | `base/models.py`<br>`templates/base/standard_page.html`<br>`templates/base/include/header.html` | - | LAYOUT, BLOCKS, HEADERS | **없음** |
| F-PEOPLE-001 | 사람 이름 표시 | 등록 | `base/models.py` | - | - | T-PEOPLE-001-FUNC-001 |
| F-PEOPLE-002 | 사람 썸네일 | 예정 | `base/models.py`<br>`base/wagtail_hooks.py` | - | - | **없음** |
| F-SEARCH-001 | 빈 검색 | 등록 | `search/views.py`<br>`templates/search/search_results.html` | `blog/models.py`<br>`breads/models.py`<br>`locations/models.py` | LAYOUT | T-SEARCH-001-FUNC-001 |
| F-SEARCH-002 | 검색 결과 | 등록 | `search/views.py`<br>`templates/search/search_results.html` | `blog/models.py`<br>`breads/models.py`<br>`locations/models.py` | LAYOUT | T-SEARCH-002-FUNC-001 |
| F-SEARCH-003 | 검색 페이지 번호 처리 | 등록 | `search/views.py` | - | LAYOUT | T-SEARCH-003-FUNC-001 |
| F-SEARCH-004 | 헤더 검색 폼 연결 | 등록 | `templates/includes/header.html`<br>`search/views.py` | - | LAYOUT | T-SEARCH-004-FUNC-001 |
| F-SEARCH-005 | 결과 유형 라벨 | 등록 | `templates/search/search_results.html` | - | LAYOUT | T-SEARCH-005-FUNC-001 |
| F-SEARCH-006 | 비공개 제외 | 등록 | `search/views.py` | `blog/models.py`<br>`breads/models.py`<br>`locations/models.py` | LAYOUT | T-SEARCH-006-FUNC-001 |
| F-SEARCH-007 | 검색어 기록 | 등록 | `search/views.py` | - | LAYOUT | T-SEARCH-007-FUNC-001 |
| F-SEARCH-008 | 결과 쪽 나누기 | 등록 | `search/views.py` | - | LAYOUT | T-SEARCH-008-FUNC-001 |
| F-SITEMAP-001 | 사이트맵 | 등록 | `urls.py` | - | - | T-SITEMAP-001-FUNC-001 |
| F-SITEMAP-002 | 사이트맵 내용 | 등록 | `urls.py` | - | - | T-SITEMAP-002-FUNC-001<br>T-SITEMAP-002-FUNC-002 |
<!-- END GENERATED MAP -->
