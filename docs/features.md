# 기능 명세 체크리스트

ID 형식은 `F-{DOMAIN}-{NNN}`이다. 한 번 부여한 ID는 바꾸거나 재사용하지 않는다.
표의 `| F-` 로 시작하는 행을 `tools/check_ids.py`가 읽는다.

| ID | 기능 | 외부 관측 동작 | 주요 소스 |
|---|---|---|---|
| F-HOME-001 | 홈페이지 표시 | `/` 가 200이고 홈페이지 제목이 보인다 | base/models.py HomePage |
| F-PAGE-001 | 표준 페이지 표시 | 표준 페이지 URL이 200이고 제목이 보인다 | base/models.py StandardPage |
| F-GALLERY-001 | 갤러리 페이지 표시 | 갤러리 페이지 URL이 200이다 | base/models.py GalleryPage |
| F-FORM-001 | 폼 페이지 표시 | 폼 페이지 GET이 200이고 필드 라벨이 보인다 | base/models.py FormPage |
| F-FORM-002 | 폼 제출 | 유효한 POST 후 감사 화면이 200이다 | base/models.py FormPage |
| F-PEOPLE-001 | 사람 이름 표시 | 문자열 표현이 "이름 성"이다 | base/models.py People |
| F-BLOG-001 | 블로그 목록 | 인덱스에 공개 글만, 발행일 내림차순으로 나온다 | blog/models.py BlogIndexPage |
| F-BLOG-002 | 블로그 상세 | 글 URL이 200이고 제목이 보인다 | blog/models.py BlogPage |
| F-BLOG-003 | 태그 아카이브 | 태그 URL은 해당 글만 보이고, 없는 태그는 인덱스로 리다이렉트된다 | blog/models.py tag_archive |
| F-BLOG-004 | 블로그 페이지 계층 제약 | BlogPage는 BlogIndexPage 아래에만, 하위 페이지 없음 | blog/models.py |
| F-BREAD-001 | 빵 목록 | 인덱스에 공개 빵만 나온다 | breads/models.py BreadsIndexPage |
| F-BREAD-002 | 빵 목록 페이지네이션 | 한 페이지에 12개, 잘못된 page 값은 안전하게 처리된다 | breads/models.py paginate |
| F-BREAD-003 | 빵 상세 | 빵 URL이 200이고 제목이 보인다 | breads/models.py BreadPage |
| F-BREAD-004 | 빵 페이지 계층 제약 | BreadPage는 BreadsIndexPage 아래에만 | breads/models.py |
| F-LOCATION-001 | 위치 상세 | 위치 URL이 200이고 주소가 보이며 위도·경도가 컨텍스트에 있다 | locations/models.py LocationPage |
| F-LOCATION-002 | 영업 중 판정 | 영업시간 안이면 True, 밖이거나 시간표가 없으면 False | locations/models.py is_open |
| F-LOCATION-003 | 위치 목록 | 인덱스 URL이 200이다 | locations/models.py LocationsIndexPage |
| F-SEARCH-001 | 빈 검색 | 검색어가 없으면 결과가 없다 | search/views.py |
| F-SEARCH-002 | 검색 결과 | 검색어와 일치하는 공개 글·빵·위치가 나온다 | search/views.py |
| F-SEARCH-003 | 검색 페이지 번호 처리 | 숫자가 아닌 page는 1쪽으로 처리된다 | search/views.py |
| F-API-001 | 페이지 API | `/api/v2/pages/` 가 JSON을 반환한다 | api.py |
| F-SITEMAP-001 | 사이트맵 | `/sitemap.xml` 이 XML을 반환한다 | urls.py |
| F-ADMIN-001 | 관리자 접근 제어 | 비로그인 `/admin/` 은 로그인 화면으로 리다이렉트된다 | urls.py |
| F-ADMIN-002 | 장고 관리자 접근 제어 | 비로그인 `/django-admin/` 은 로그인 화면으로 리다이렉트된다 | urls.py |
| F-ADMIN-003 | 로그인과 권한 | 슈퍼유저·관리자 권한 편집자는 `/admin/` 이 200, 익명·권한 없는 스태프는 로그인으로 리다이렉트된다 | urls.py |
| F-ADMIN-004 | 페이지 생성 계층 제약(화면) | 부모-자식 조합에 따라 페이지 생성 화면이 열리거나 거부된다 | models.py parent_page_types |
| F-ADMIN-005 | 관리자 메뉴 구성 | 메뉴 그룹과 사람 목록(열·필터·검색)이 구성되어 있다 | base/wagtail_hooks.py |
| F-ADMIN-006 | 공개 상태 전환 반영 | 비공개 전환 시 공개 URL이 404이고 목록·검색에서 사라지며 다시 공개하면 복귀한다 | breads/models.py |
| F-SEARCH-004 | 헤더 검색 폼 연결 | `/search` 는 `/search/?q=…` 로 301 이동하고 쿼리가 유지된다 | templates/includes/header.html |
| F-SEARCH-005 | 결과 유형 라벨 | 글 "Blog post:", 매장 "Location:", 빵 "Bread"(콜론 없음, ⚠️S-04) 라벨이 표시된다 | templates/search/search_results.html |
| F-SEARCH-006 | 비공개 제외 | 비공개 페이지는 검색 결과에 나오지 않는다 | search/views.py |
| F-SEARCH-007 | 검색어 기록 | 검색어별 조회수가 기록되고 빈 질의는 기록하지 않는다 | search/views.py Query |
| F-SEARCH-008 | 결과 쪽 나누기 | 검색 결과는 쪽당 10건으로 나뉜다 | search/views.py |
| F-API-002 | 이미지 API | `/api/v2/images/` 가 등록된 이미지 수만큼 JSON을 반환한다 | api.py |
| F-API-003 | 문서 API | `/api/v2/documents/` 가 문서가 없으면 빈 목록 JSON을 반환한다 | api.py |
| F-API-004 | 페이지 API 필터 | type·limit 필터가 동작하고 잘못된 값은 400이다 | api.py |
| F-API-005 | 페이지 API 상세·없는 항목 | 상세는 200, 비공개·없는 id는 404 JSON이다 | api.py |
| F-SITEMAP-002 | 사이트맵 내용 | 공개 페이지만 포함하고 호스트는 요청이 아니라 Site 레코드를 따른다(⚠️S-09) | urls.py |
| F-BLOCK-001 | 제목 블록 | size가 h2/h3/h4면 해당 태그, 빈 값이면 출력이 없다(⚠️S-05) | base/blocks.py |
| F-BLOCK-002 | 이미지 블록 | 이미지와 캡션·출처를 렌더하며 둘 다 없어도 ` - ` 가 붙는다(⚠️S-11) | base/blocks.py |
| F-BLOCK-003 | 인용 블록 | 인용문과 선택 출처를 표시한다 | base/blocks.py |
| F-BLOCK-004 | 문단 블록 | 리치텍스트를 그대로 렌더한다(스크립트 정제 없음) | base/blocks.py |
| F-BLOCK-005 | 임베드 블록 | 캐시된 임베드 HTML을 렌더한다(외부 호출 없이 확인) | base/blocks.py |
| F-NAV-001 | 상단 메뉴 | 공개이고 메뉴 표시인 루트 자식만 트리 순서로 표시하고 현재 구역을 활성 표시한다 | base/templatetags/navigation_tags.py |
| F-NAV-002 | 드롭다운 하위 메뉴 | 공개·메뉴 표시 자식이 있을 때만 드롭다운이 생긴다 | base/templatetags/navigation_tags.py |
| F-NAV-003 | 빵부스러기 | 깊은 페이지는 경로를 표시하고 홈에는 없다 | base/templatetags/navigation_tags.py |
| F-NAV-004 | 푸터 문구 | 첫 푸터 문구를 모든 화면에 표시하고 없으면 빈 영역이다 | base/templatetags/navigation_tags.py |
| F-NAV-005 | 헤더 공통 요소 | 로고 링크, 검색 폼, 모바일 메뉴 버튼이 모든 화면에 있다 | templates/includes/header.html |
| F-ERROR-001 | 존재하지 않는 주소 | 없는 주소는 404이고 사이트 404 화면이 나온다 | templates/404.html |
| F-ERROR-002 | 개발 전용 주소 | `/test404/` `/test500/` `/favicon.ico` 는 DEBUG일 때만 존재한다 | urls.py |
| F-ERROR-003 | 디버그 툴바 노출 | DEBUG가 꺼져도 툴바 URL은 등록되어 있으나 응답은 404이다(⚠️S-12) | urls.py |

## 폐기된 ID (재사용 금지)

없음
