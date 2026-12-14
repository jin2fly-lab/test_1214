"""BREAD 도메인."""
from bakerydemo.breads.models import BreadPage, BreadsIndexPage

from . import factories
from .asserts import assert_ok_with_text
from .base import SiteTestCase
from .ids import covers


class BreadTests(SiteTestCase):
    def setUp(self):
        self.index = factories.make_bread_index(self.home)

    @covers("F-BREAD-001", test_id="T-BREAD-001-FUNC-001")
    def test_index_lists_only_live_breads(self):
        factories.make_bread(self.index, "Baguette")
        hidden = factories.make_bread(self.index, "Hidden loaf")
        hidden.unpublish()
        response = self.client.get(self.index.url)
        assert_ok_with_text(self, response, "Baguette")
        self.assertNotContains(response, "Hidden loaf")

    @covers("F-BREAD-002", test_id="T-BREAD-002-FUNC-001")
    def test_pagination_page_sizes(self):
        for i in range(13):
            factories.make_bread(self.index, "Loaf %02d" % i)
        cases = [
            ("", 12),
            ("?page=1", 12),
            ("?page=2", 1),
            ("?page=999", 1),   # 범위 초과는 마지막 쪽
            ("?page=abc", 12),  # 숫자가 아니면 첫 쪽
        ]
        for query, expected_count in cases:
            with self.subTest(query=query):
                response = self.client.get(self.index.url + query)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(len(response.context["breads"]), expected_count)

    @covers("F-BREAD-003", test_id="T-BREAD-003-FUNC-001")
    def test_bread_detail_renders(self):
        bread = factories.make_bread(self.index, "Ciabatta", introduction="Italian classic")
        response = self.client.get(bread.url)
        assert_ok_with_text(self, response, "Ciabatta")

    @covers("F-BREAD-004", test_id="T-BREAD-004-FUNC-001")
    def test_page_type_hierarchy(self):
        self.assertEqual(BreadPage.allowed_parent_page_models(), [BreadsIndexPage])
        self.assertEqual(BreadsIndexPage.allowed_subpage_models(), [BreadPage])
