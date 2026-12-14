"""테스트 공통 기반 클래스 (실행 환경 설정)."""
from django.test import TestCase, override_settings

from . import factories


@override_settings(ALLOWED_HOSTS=["*"])
class SiteTestCase(TestCase):
    """홈페이지가 사이트 루트로 설정된 빈 사이트를 Given으로 제공한다."""

    @classmethod
    def setUpTestData(cls):
        cls.home = factories.make_site()


class ApiTempMediaSiteTestCase(SiteTestCase):
    """업로드 파일이 실제 media 폴더를 더럽히지 않도록 MEDIA_ROOT를 임시 폴더로 바꾼다."""

    @classmethod
    def setUpClass(cls):
        import shutil
        import tempfile
        cls._api_media_dir = tempfile.mkdtemp(prefix="bakery-test-media-")
        cls.addClassCleanup(shutil.rmtree, cls._api_media_dir, True)
        cls._api_media_override = override_settings(MEDIA_ROOT=cls._api_media_dir)
        cls._api_media_override.enable()
        cls.addClassCleanup(cls._api_media_override.disable)
        super().setUpClass()
