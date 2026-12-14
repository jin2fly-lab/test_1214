"""SEARCH 도메인 확장 (F-SEARCH-004 ~ 008)."""
from wagtail.search.models import Query

from bakerydemo.blog.models import BlogPage
from bakerydemo.breads.models import BreadPage
from bakerydemo.locations.models import LocationPage

from . import factories
from .asserts import search_result_labels
from .base import SiteTestCase
from .ids import covers


class SearchFormTests(SiteTestCase):
    @covers("F-SEARCH-004", test_id="T-SEARCH-004-FUNC-001")
    def test_header_form_posts_to_slashless_search_and_is_redirected(self):
        # Given: 홈 페이지(헤더에 검색 폼이 있다)
        # When: 홈을 열고, 폼 action 그대로(끝 슬래시 없음) 검색 요청을 보낸다
        home_response = self.client.get("/")
        cases = [
            # (요청 URL, 기대 이동 위치) — 쿼리 문자열이 유지되어야 한다
            ("/search?q=bread", "/search/?q=bread"),
            ("/search?q=wild+yeast&page=2", "/search/?q=wild+yeast&page=2"),
        ]
        # Then: 폼은 /search 로 GET 하고, 301 로 /search/?q=… 로 이동한다
        self.assertContains(home_response, 'action="/search"')
        self.assertContains(home_response, 'name="q"')
        for url, expected in cases:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 301)
                self.assertEqual(response["Location"], expected)


class SearchResultTests(SiteTestCase):
    @covers("F-SEARCH-005", test_id="T-SEARCH-005-FUNC-001")
    def test_result_type_labels(self):
        # Given: 같은 단어를 제목에 가진 블로그 글·매장·빵 각 1건
        blog_index = factories.make_blog_index(self.home)
        factories.make_blog_post(blog_index, "Zebra post")
        factories.make_location(factories.make_location_index(self.home), title="Zebra shop")
        factories.make_bread(factories.make_bread_index(self.home), "Zebra loaf")
        # When: 그 단어로 검색한다
        response = self.client.get("/search/?q=Zebra")
        labels = search_result_labels(response)
        # Then: 유형별 라벨이 붙는다.
        # NOTE ⚠️S-04: 의도 값은 빵도 "Bread:" (콜론 있음). 현재 템플릿은 빵에 콜론 없는 "Bread" 를 출력한다.
        #   (현재 동작을 고정한다. 템플릿의 else 분기라 글·매장 외 모든 유형이 "Bread" 로 표시된다.)
        expected = {
            "Zebra post": "Blog post:",
            "Zebra shop": "Location:",
            "Zebra loaf": "Bread",  # 의도: "Bread:"
        }
        self.assertEqual(response.status_code, 200)
        self.assertEqual(labels, expected)

    @covers("F-SEARCH-006", test_id="T-SEARCH-006-FUNC-001")
    def test_draft_pages_are_excluded(self):
        # Given: 같은 단어를 가진 공개 페이지와 비공개 페이지를 블로그·빵·매장마다 1건씩
        blog_index = factories.make_blog_index(self.home)
        bread_index = factories.make_bread_index(self.home)
        location_index = factories.make_location_index(self.home)
        factories.make_blog_post(blog_index, "Quokka public blog")
        factories.make_bread(bread_index, "Quokka public bread")
        factories.make_location(location_index, title="Quokka public shop")
        factories.make_draft(blog_index, BlogPage, title="Quokka draft blog")
        factories.make_draft(bread_index, BreadPage, title="Quokka draft bread")
        factories.make_draft(location_index, LocationPage, title="Quokka draft shop", address="2 Side St",
                             lat_long="37.5, 127.0")
        # When: 공통 단어로 검색한다
        response = self.client.get("/search/?q=Quokka")
        titles = {str(page.specific) for page in response.context["search_results"]}
        # Then: 공개 3건만 나오고 비공개는 제목도 화면에 없다
        self.assertEqual(titles, {"Quokka public blog", "Quokka public bread", "Quokka public shop"})
        for draft in ("Quokka draft blog", "Quokka draft bread", "Quokka draft shop"):
            with self.subTest(draft=draft):
                self.assertNotContains(response, draft)

    @covers("F-SEARCH-007", test_id="T-SEARCH-007-FUNC-001")
    def test_query_hits_are_recorded(self):
        # Given: 검색 기록이 없는 상태, 결과가 있는 단어와 없는 단어
        factories.make_bread(factories.make_bread_index(self.home), "Hitword loaf")
        self.assertEqual(Query.objects.count(), 0)
        # When: 같은 질의를 3회, 다른 질의(결과 없음)를 1회, 빈 질의를 2회 보낸다
        for _ in range(3):
            self.client.get("/search/?q=hitword")
        self.client.get("/search/?q=nomatchzzz")
        self.client.get("/search/")
        self.client.get("/search/?q=")
        # Then: 조회수는 질의마다 누적되고, 빈 질의는 기록되지 않는다
        self.assertEqual(Query.objects.get(query_string="hitword").hits, 3)
        self.assertEqual(Query.objects.get(query_string="nomatchzzz").hits, 1)
        self.assertEqual(Query.objects.count(), 2)

    @covers("F-SEARCH-008", test_id="T-SEARCH-008-FUNC-001")
    def test_results_are_paginated_by_ten(self):
        # Given: 같은 단어를 가진 빵이 N건인 경우(경계: 10 직전·11 직후)
        index = factories.make_bread_index(self.home)
        created = 0
        # (총 건수, 요청 page, 기대 쪽 번호, 기대 쪽 항목 수, 기대 전체 쪽 수)
        cases = [
            (10, "1", 1, 10, 1),
            (11, "1", 1, 10, 2),
            (11, "2", 2, 1, 2),
            (11, "999", 2, 1, 2),
        ]
        for total, page, number, size, pages in cases:
            with self.subTest(total=total, page=page):
                while created < total:
                    created += 1
                    factories.make_bread(index, "Pagebun %02d" % created)
                # When
                response = self.client.get("/search/?q=Pagebun&page=" + page)
                result = response.context["search_results"]
                # Then
                self.assertEqual(response.status_code, 200)
                self.assertEqual(result.number, number)
                self.assertEqual(len(result), size)
                self.assertEqual(result.paginator.num_pages, pages)
                self.assertEqual(result.paginator.count, total)
