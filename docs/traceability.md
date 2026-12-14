# 기능 ↔ 테스트 매핑 (다대다)

`tools/check_ids.py`가 이 표와 테스트 코드의 `@covers(...)` 선언이 일치하는지 검사한다.
행 형식: `| 테스트 ID | 검증 기능 ID(쉼표 구분) | 파일 |`
테스트를 추가, 변경, 삭제하면 이 표를 같은 변경에서 갱신한다.

| 테스트 ID | 검증 기능 | 파일 |
|---|---|---|
| T-ADMIN-001-SEC-001 | F-ADMIN-001 | test_search_and_site.py |
| T-API-001-FUNC-001 | F-API-001 | test_search_and_site.py |
| T-BLOG-001-FUNC-001 | F-BLOG-001 | test_blog.py |
| T-BLOG-002-FUNC-001 | F-BLOG-002 | test_blog.py |
| T-BLOG-003-FUNC-001 | F-BLOG-003 | test_blog.py |
| T-BLOG-003-FUNC-002 | F-BLOG-003 | test_blog.py |
| T-BLOG-004-FUNC-001 | F-BLOG-004 | test_blog.py |
| T-BREAD-001-FUNC-001 | F-BREAD-001 | test_breads.py |
| T-BREAD-002-FUNC-001 | F-BREAD-002 | test_breads.py |
| T-BREAD-003-FUNC-001 | F-BREAD-003 | test_breads.py |
| T-BREAD-004-FUNC-001 | F-BREAD-004 | test_breads.py |
| T-FORM-001-FUNC-001 | F-FORM-001 | test_pages.py |
| T-FORM-002-FUNC-001 | F-FORM-002 | test_pages.py |
| T-GALLERY-001-FUNC-001 | F-GALLERY-001 | test_pages.py |
| T-HOME-001-FUNC-001 | F-HOME-001 | test_pages.py |
| T-LOCATION-001-FUNC-001 | F-LOCATION-001 | test_locations.py |
| T-LOCATION-002-FUNC-001 | F-LOCATION-002 | test_locations.py |
| T-LOCATION-003-FUNC-001 | F-LOCATION-003 | test_locations.py |
| T-PAGE-001-FUNC-001 | F-PAGE-001 | test_pages.py |
| T-PEOPLE-001-FUNC-001 | F-PEOPLE-001 | test_pages.py |
| T-SEARCH-001-FUNC-001 | F-SEARCH-001 | test_search_and_site.py |
| T-SEARCH-002-FUNC-001 | F-SEARCH-002 | test_search_and_site.py |
| T-SEARCH-003-FUNC-001 | F-SEARCH-003 | test_search_and_site.py |
| T-SITEMAP-001-FUNC-001 | F-SITEMAP-001 | test_search_and_site.py |
| T-ADMIN-002-SEC-001 | F-ADMIN-002 | test_admin.py |
| T-ADMIN-003-FUNC-001 | F-ADMIN-003 | test_admin.py |
| T-ADMIN-003-SEC-001 | F-ADMIN-003 | test_admin.py |
| T-ADMIN-004-FUNC-001 | F-ADMIN-004 | test_admin.py |
| T-ADMIN-005-FUNC-001 | F-ADMIN-005 | test_admin.py |
| T-ADMIN-006-FUNC-001 | F-ADMIN-006 | test_admin.py |
| T-API-002-FUNC-001 | F-API-002 | test_api.py |
| T-API-003-FUNC-001 | F-API-003 | test_api.py |
| T-API-004-FUNC-001 | F-API-004 | test_api.py |
| T-API-004-FUNC-002 | F-API-004 | test_api.py |
| T-API-005-FUNC-001 | F-API-005 | test_api.py |
| T-BLOCK-001-FUNC-001 | F-BLOCK-001 | test_blocks.py |
| T-BLOCK-001-FUNC-002 | F-BLOCK-001 | test_blocks.py |
| T-BLOCK-002-FUNC-001 | F-BLOCK-002 | test_blocks.py |
| T-BLOCK-002-FUNC-002 | F-BLOCK-002 | test_blocks.py |
| T-BLOCK-003-FUNC-001 | F-BLOCK-003 | test_blocks.py |
| T-BLOCK-004-FUNC-001 | F-BLOCK-004 | test_blocks.py |
| T-BLOCK-004-FUNC-002 | F-BLOCK-004 | test_blocks.py |
| T-BLOCK-005-FUNC-001 | F-BLOCK-005 | test_blocks.py |
| T-ERROR-001-FUNC-001 | F-ERROR-001 | test_errors.py |
| T-ERROR-001-FUNC-002 | F-ERROR-001 | test_errors.py |
| T-ERROR-002-FUNC-001 | F-ERROR-002 | test_errors.py |
| T-ERROR-003-SEC-001 | F-ERROR-003 | test_errors.py |
| T-NAV-001-FUNC-001 | F-NAV-001 | test_nav.py |
| T-NAV-001-FUNC-002 | F-NAV-001 | test_nav.py |
| T-NAV-001-FUNC-003 | F-NAV-001 | test_nav.py |
| T-NAV-002-FUNC-001 | F-NAV-002 | test_nav.py |
| T-NAV-003-FUNC-001 | F-NAV-003 | test_nav.py |
| T-NAV-003-FUNC-002 | F-NAV-003 | test_nav.py |
| T-NAV-004-FUNC-001 | F-NAV-004 | test_nav.py |
| T-NAV-004-FUNC-002 | F-NAV-004 | test_nav.py |
| T-NAV-005-FUNC-001 | F-NAV-005 | test_nav.py |
| T-SEARCH-004-FUNC-001 | F-SEARCH-004 | test_search.py |
| T-SEARCH-005-FUNC-001 | F-SEARCH-005 | test_search.py |
| T-SEARCH-006-FUNC-001 | F-SEARCH-006 | test_search.py |
| T-SEARCH-007-FUNC-001 | F-SEARCH-007 | test_search.py |
| T-SEARCH-008-FUNC-001 | F-SEARCH-008 | test_search.py |
| T-SITEMAP-002-FUNC-001 | F-SITEMAP-002 | test_sitemap.py |
| T-SITEMAP-002-FUNC-002 | F-SITEMAP-002 | test_sitemap.py |
