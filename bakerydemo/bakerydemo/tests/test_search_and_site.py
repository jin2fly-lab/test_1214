"""SEARCH / API / SITEMAP / ADMIN 도메인."""
from django.test import override_settings

from . import factories
from .asserts import assert_ok_with_text
from .base import SiteTestCase
from .ids import covers


class SearchTests(SiteTestCase):
    def setUp(self):
        blog_index = factories.make_blog_index(self.home)
        factories.make_blog_post(blog_index, "Croissant history")
        bread_index = factories.make_bread_index(self.home)
        factories.make_bread(bread_index, "Croissant loaf")
        factories.make_bread(bread_index, "Plain loaf")

    @covers("F-SEARCH-001", test_id="T-SEARCH-001-FUNC-001")
    def test_empty_query_returns_no_results(self):
        cases = ["/search/", "/search/?q="]
        for url in cases:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(len(response.context["search_results"]), 0)

    @covers("F-SEARCH-002", test_id="T-SEARCH-002-FUNC-001")
    def test_query_matches_blog_and_bread(self):
        response = self.client.get("/search/?q=Croissant")
        assert_ok_with_text(self, response, "Croissant history", "Croissant loaf")
        self.assertNotContains(response, "Plain loaf")

    @covers("F-SEARCH-003", test_id="T-SEARCH-003-FUNC-001")
    def test_bad_page_number_falls_back(self):
        cases = ["abc", "0", "999"]
        for page in cases:
            with self.subTest(page=page):
                response = self.client.get("/search/?q=Croissant&page=" + page)
                self.assertEqual(response.status_code, 200)


class SiteEndpointTests(SiteTestCase):
    @covers("F-API-001", test_id="T-API-001-FUNC-001")
    def test_pages_api_returns_json(self):
        response = self.client.get("/api/v2/pages/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("application/json", response["Content-Type"])
        self.assertIn("items", response.json())

    @covers("F-SITEMAP-001", test_id="T-SITEMAP-001-FUNC-001")
    def test_sitemap_returns_xml(self):
        response = self.client.get("/sitemap.xml")
        self.assertEqual(response.status_code, 200)
        self.assertIn("xml", response["Content-Type"])

    @covers("F-ADMIN-001", test_id="T-ADMIN-001-SEC-001")
    def test_admin_requires_login(self):
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response["Location"])
