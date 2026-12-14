"""ERROR 도메인: 404 화면, 개발 전용 주소, 디버그 툴바 노출."""
import importlib.util
import sys
from pathlib import Path

from django.conf import settings
from django.test import override_settings
from django.urls import clear_url_caches, resolve

from . import factories
from .base import SiteTestCase
from .ids import covers

DEBUG_URLCONF = "bakerydemo._urls_debug_copy"


def load_urls_with_debug_on():
    """urls.py 를 DEBUG=True 로 다시 실행한 사본 모듈을 만들어 모듈 이름을 돌려준다.

    urls.py 는 import 시점의 settings.DEBUG 로 개발 전용 주소를 등록한다. 테스트 러너는
    DEBUG=False 로 돌므로, 원본 모듈은 건드리지 않고 사본만 DEBUG=True 로 실행한다.
    """
    path = Path(__file__).resolve().parent.parent / "urls.py"
    spec = importlib.util.spec_from_file_location(DEBUG_URLCONF, path)
    module = importlib.util.module_from_spec(spec)
    with override_settings(DEBUG=True):
        sys.modules[DEBUG_URLCONF] = module
        spec.loader.exec_module(module)
    return DEBUG_URLCONF


class NotFoundPageTests(SiteTestCase):
    @covers("F-ERROR-001", test_id="T-ERROR-001-FUNC-001")
    def test_unknown_address_renders_site_404_page(self):
        # Given: 홈 아래에 빵 목록만 있는 사이트 (DEBUG=False)
        factories.make_bread_index(self.home)
        # When / Then: 존재하지 않는 주소는 깊이와 상관없이 404 템플릿으로 응답한다
        cases = ["/nope/", "/breads/nope/", "/breads/nope/deeper/"]
        for url in cases:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 404)
                self.assertContains(response, "<h1>Page not found</h1>", status_code=404, html=True)
                self.assertContains(response, "Sorry, this page could not be found.", status_code=404)
                # note: 체크리스트·템플릿 의도는 <title> 이 "404 - Page not found" 이지만, base.html 에 그 이름의
                # {% block title %} 가 없어 현재 제목은 사이트 기본 제목이다. 현재 동작을 고정한다.
                self.assertRegex(response.content.decode(), r"<title>\s*Wagtail demo bakery\s*</title>")
                self.assertNotContains(response, "404 - Page not found", status_code=404)

    @covers("F-ERROR-001", test_id="T-ERROR-001-FUNC-002")
    def test_existing_address_is_not_404(self):
        # Given / When / Then: 대조군 — 존재하는 주소는 404 가 아니다
        factories.make_bread_index(self.home)
        self.assertEqual(self.client.get("/breads/").status_code, 200)


class DevOnlyAddressTests(SiteTestCase):
    @covers("F-ERROR-002", test_id="T-ERROR-002-FUNC-001")
    def test_dev_only_addresses_exist_only_when_debug_on(self):
        # Given: DEBUG=True 로 실행한 urls 사본과, 러너 기본(DEBUG=False) urls
        self.assertFalse(settings.DEBUG)
        debug_urlconf = load_urls_with_debug_on()
        self.addCleanup(sys.modules.pop, DEBUG_URLCONF, None)
        self.addCleanup(clear_url_caches)
        # When / Then: (주소, DEBUG=False 상태, DEBUG=True 상태)
        cases = [
            ("/test404/", 404, 200),
            ("/test500/", 404, 200),
            ("/favicon.ico", 404, 302),
        ]
        for url, off_status, on_status in cases:
            with self.subTest(url=url, debug=False):
                self.assertEqual(self.client.get(url).status_code, off_status)
            with self.subTest(url=url, debug=True):
                with override_settings(DEBUG=True, ROOT_URLCONF=debug_urlconf):
                    clear_url_caches()
                    response = self.client.get(url)
                    self.assertEqual(response.status_code, on_status)
                    if url == "/favicon.ico":
                        self.assertEqual(response["Location"], "/static/img/bread-favicon.ico")
                    if url == "/test404/":
                        self.assertContains(response, "Sorry, this page could not be found.")
                    if url == "/test500/":
                        self.assertContains(response, "Internal server error")


class DebugToolbarExposureTests(SiteTestCase):
    @covers("F-ERROR-003", test_id="T-ERROR-003-SEC-001")
    def test_debug_toolbar_is_registered_but_inactive_when_debug_off(self):
        # ⚠️S-12 현재 동작 고정: urls.py 가 debug_toolbar.urls 를 DEBUG 와 무관하게 항상 등록하고
        # settings 가 미들웨어를 항상 켠다. 다만 툴바 자체의 표시 조건(DEBUG)이 꺼져 있어 응답은 404 다.
        # note: 의도 값은 「운영 설정에서는 URL·앱·미들웨어가 아예 없음」. 등록 여부가 바뀌면 이 테스트가 알려 준다.
        # Given: 러너 기본 DEBUG=False
        self.assertFalse(settings.DEBUG)
        factories.make_bread_index(self.home)
        # When
        match = resolve("/__debug__/render_panel/")
        response = self.client.get("/__debug__/render_panel/")
        page = self.client.get("/breads/")
        # Then: 주소는 툴바 네임스페이스로 연결(등록됨)되지만 응답은 404, 일반 화면에 툴바가 끼어들지 않는다
        self.assertEqual(match.namespace, "djdt")
        self.assertEqual(response.status_code, 404)
        self.assertNotContains(page, "djDebug")
        self.assertIn("debug_toolbar.middleware.DebugToolbarMiddleware", settings.MIDDLEWARE)
