"""NAV 도메인: 상단 메뉴, 드롭다운, 빵부스러기, 푸터 문구, 헤더 공통 요소."""
import re

from . import factories
from .asserts import assert_ok_with_text, nav_menu_items
from .base import SiteTestCase
from .ids import covers


def add_menu_page(parent, title, **fields):
    """메뉴에 표시되는 공개 표준 페이지(StandardPage)를 만든다."""
    fields.setdefault("show_in_menus", True)
    return factories.add_child(parent, factories.StandardPage, title=title, **fields)


class TopMenuTests(SiteTestCase):
    @covers("F-NAV-001", test_id="T-NAV-001-FUNC-001")
    def test_menu_lists_only_live_in_menu_children_in_tree_order(self):
        # Given: 메뉴 표시 2개(Bravo가 먼저 만들어짐), 메뉴 표시 끈 것 1개, 비공개 1개
        add_menu_page(self.home, "Bravo")
        add_menu_page(self.home, "Alpha")
        add_menu_page(self.home, "Hidden", show_in_menus=False)
        add_menu_page(self.home, "Draft", live=False)
        # When: 홈 요청
        response = self.client.get("/")
        # Then: 공개이고 메뉴 표시인 것만, 트리 순서(만든 순서)대로
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(nav_menu_items(response)), ["bravo", "alpha"])

    @covers("F-NAV-001", test_id="T-NAV-001-FUNC-002")
    def test_current_section_is_marked_active(self):
        # Given: 메뉴 페이지 둘, 하나(Blog) 아래에 메뉴에 안 나오는 자식 글
        blog = add_menu_page(self.home, "Blog")
        add_menu_page(self.home, "About")
        post = add_menu_page(blog, "First post", show_in_menus=False)
        cases = [
            # (요청 URL, 활성이어야 하는 메뉴)
            ("/", set()),
            (blog.url, {"blog"}),
            (post.url, {"blog"}),  # 자식 페이지에서도 소속 메뉴가 활성
        ]
        for url, expected_active in cases:
            with self.subTest(url=url):
                # When / Then
                items = nav_menu_items(self.client.get(url))
                active = {name for name, flags in items.items() if "active" in flags}
                self.assertEqual(active, expected_active)

    @covers("F-NAV-001", test_id="T-NAV-001-FUNC-003")
    def test_prefix_overlapping_slugs_are_not_both_active(self):
        # ⚠️S-10 확인: 슬러그가 접두어로만 겹치는 /blog 와 /blog-archive.
        # 코드는 url_path.startswith 를 쓰지만 url_path 가 '/'로 끝나므로 오표시가 실제로는 생기지 않는다(현재 동작 고정).
        # 의도: 각 페이지에서는 자기 메뉴만 활성이다. 접두어 비교 방식이 바뀌어도 이 결과는 유지돼야 한다.
        blog = add_menu_page(self.home, "Blog")
        archive = add_menu_page(self.home, "Blog Archive")
        cases = [
            # (요청 페이지, 활성 메뉴)
            (blog, {"blog"}),
            (archive, {"blogarchive"}),
        ]
        for page, expected_active in cases:
            with self.subTest(page=page.title):
                items = nav_menu_items(self.client.get(page.url))
                active = {name for name, flags in items.items() if "active" in flags}
                self.assertEqual(active, expected_active)


class DropdownTests(SiteTestCase):
    @covers("F-NAV-002", test_id="T-NAV-002-FUNC-001")
    def test_dropdown_only_when_child_is_live_and_in_menu(self):
        # Given: 자식 조건이 다른 네 메뉴 페이지
        with_child = add_menu_page(self.home, "Parent a")
        add_menu_page(with_child, "Visible kid")
        only_hidden = add_menu_page(self.home, "Parent b")
        add_menu_page(only_hidden, "Menu off kid", show_in_menus=False)
        only_draft = add_menu_page(self.home, "Parent c")
        add_menu_page(only_draft, "Draft kid", live=False)
        add_menu_page(self.home, "Parent d")  # 자식 없음
        # When
        response = self.client.get("/")
        items = nav_menu_items(response)
        # Then: 공개+메뉴 표시 자식이 있는 경우만 has-submenu 와 드롭다운
        cases = [("parenta", True), ("parentb", False), ("parentc", False), ("parentd", False)]
        for name, expected in cases:
            with self.subTest(menu=name):
                self.assertEqual("has-submenu" in items[name], expected)
        self.assertContains(response, 'class="dropdown-menu"', count=1)
        self.assertContains(response, 'role="menuitem">Visible kid</a>')
        self.assertNotContains(response, "Menu off kid")
        self.assertNotContains(response, "Draft kid")


class BreadcrumbTests(SiteTestCase):
    @staticmethod
    def breadcrumb_items(response):
        """빵부스러기 영역의 <li> 조각 목록."""
        body = response.content.decode()
        block = body.split('class="breadcrumb-container"', 1)[1].split("</nav>", 1)[0]
        return re.findall(r"<li[^>]*>.*?</li>", block, re.DOTALL)

    @covers("F-NAV-003", test_id="T-NAV-003-FUNC-001")
    def test_breadcrumb_trail_for_deep_pages(self):
        # Given: 홈 > Breads > Anadama bread
        index = factories.make_bread_index(self.home)
        bread = factories.make_bread(index, "Anadama bread")
        cases = [
            # (페이지, 기대 경로(링크 여부), 마지막 항목 제목)
            (bread, [("Home", True), ("Breads", True), ("Anadama bread", False)]),
            (index, [("Home", True), ("Breads", False)]),  # 깊이 3 경계: 홈 다음이 곧 마지막
        ]
        for page, expected in cases:
            with self.subTest(page=page.title):
                # When
                items = self.breadcrumb_items(self.client.get(page.url))
                # Then: 제목 순서와 링크 여부(마지막 항목은 링크 아님)
                self.assertEqual(len(items), len(expected))
                for (title, linked), li in zip(expected, items):
                    self.assertIn(title, li)
                    self.assertEqual("<a " in li, linked, li)
                self.assertIn('href="/"', items[0])
                self.assertIn('class="active"', items[-1])

    @covers("F-NAV-003", test_id="T-NAV-003-FUNC-002")
    def test_no_breadcrumb_on_home(self):
        # Given: 홈(깊이 2) / When: "/" 요청 / Then: 빵부스러기 목록 없음
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, '<ol class="breadcrumb">')


class FooterTextTests(SiteTestCase):
    FOOTER_DIV = re.compile(r'<div class="copyright text-center text-muted" role="note">(.*?)</div>', re.DOTALL)

    def footer_html(self, response):
        match = self.FOOTER_DIV.search(response.content.decode())
        self.assertIsNotNone(match, "푸터 문구 영역이 없다")
        return match.group(1).strip()

    @covers("F-NAV-004", test_id="T-NAV-004-FUNC-001")
    def test_footer_text_on_every_screen(self):
        # Given: 푸터 문구 1건 / When: 홈과 다른 화면 요청 / Then: 같은 문구
        factories.make_nav_footer("<p>Open daily</p>")
        page = factories.make_standard_page(self.home, "About us")
        for url in ["/", page.url]:
            with self.subTest(url=url):
                self.assertEqual(self.footer_html(self.client.get(url)), "<p>Open daily</p>")

    @covers("F-NAV-004", test_id="T-NAV-004-FUNC-002")
    def test_footer_empty_without_text_and_first_wins(self):
        # Given/When/Then 를 케이스별로: 0건은 빈 영역, 2건이면 먼저 만든 것(pk 순)
        self.assertEqual(self.footer_html(self.client.get("/")), "")
        factories.make_nav_footer("<p>First footer</p>")
        factories.make_nav_footer("<p>Second footer</p>")
        response = self.client.get("/")
        self.assertEqual(self.footer_html(response), "<p>First footer</p>")
        self.assertNotContains(response, "Second footer")


class HeaderTests(SiteTestCase):
    @covers("F-NAV-005", test_id="T-NAV-005-FUNC-001")
    def test_header_common_elements_on_every_screen(self):
        # Given: 홈과 다른 화면 / When: 요청 / Then: 로고 링크, 검색 폼, 모바일 메뉴 버튼
        page = factories.make_standard_page(self.home, "About us")
        for url in ["/", page.url]:
            with self.subTest(url=url):
                response = self.client.get(url)
                assert_ok_with_text(
                    self, response,
                    '<a href="/" class="logo">The Wagtail Bakery</a>',
                    '<form action="/search" method="get"',
                    'name="q"',
                    'class="navbar-toggle collapsed"',
                )
