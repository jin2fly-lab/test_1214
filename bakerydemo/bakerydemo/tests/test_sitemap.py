"""SITEMAP 도메인: 사이트맵 내용 (/sitemap.xml)."""
import xml.etree.ElementTree as ET

from bakerydemo.base.models import StandardPage
from bakerydemo.breads.models import BreadPage

from . import factories
from .base import SiteTestCase
from .ids import covers

NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


def sitemap_locs(response):
    root = ET.fromstring(response.content)
    return [el.text for el in root.findall("sm:url/sm:loc", NS)]


class SitemapContentTests(SiteTestCase):
    @covers("F-SITEMAP-002", test_id="T-SITEMAP-002-FUNC-001")
    def test_sitemap_lists_only_live_pages(self):
        # Given: 공개 빵 목록·빵, 공개 표준 페이지, 비공개 빵과 비공개 표준 페이지
        bread_index = factories.make_bread_index(self.home)
        factories.make_bread(bread_index, "Rye Loaf")
        factories.make_standard_page(self.home, "About")
        factories.make_draft(bread_index, BreadPage, title="Secret Bread")
        factories.make_draft(self.home, StandardPage, title="Secret Page")
        # When
        response = self.client.get("/sitemap.xml")
        # Then: 공개 페이지 경로만 있고 비공개는 없다
        locs = sitemap_locs(response)
        paths = {loc.split("localhost", 1)[1] for loc in locs}
        self.assertEqual(paths, {"/", "/breads/", "/breads/rye-loaf/", "/about/"})
        self.assertEqual(len(locs), 4)

    @covers("F-SITEMAP-002", test_id="T-SITEMAP-002-FUNC-002")
    def test_sitemap_host_comes_from_site_record_not_request(self):
        # Given: 사이트 레코드 호스트는 localhost 이고 요청은 다른 호스트로 보낸다
        # ⚠️S-09 현재 동작 고정: 사이트맵 주소는 요청 호스트가 아니라 Site 레코드 호스트를 쓴다.
        # note: 의도 값은 불명(요청 호스트를 따르는 것이 일반적). 의도가 확정되면 기대 값을 바꾼다.
        # When
        response = self.client.get("/sitemap.xml", HTTP_HOST="other-host.test")
        # Then
        locs = sitemap_locs(response)
        self.assertTrue(locs)
        for loc in locs:
            with self.subTest(loc=loc):
                self.assertTrue(loc.startswith("http://localhost"), loc)
                self.assertNotIn("other-host.test", loc)
