"""BLOCK 도메인: 스트림 블록(제목·이미지·인용·문단·임베드)의 렌더 결과.

StandardPage 본문(StreamField)에 블록을 넣고, 공개 URL 응답 본문으로 확인한다.
"""
import shutil
import tempfile

from django.test import override_settings

from . import factories
from .asserts import assert_ok_with_text
from .base import SiteTestCase
from .ids import covers


class BlockTestCase(SiteTestCase):
    """이미지 파일이 임시 MEDIA_ROOT에만 저장되게 한다."""

    @classmethod
    def setUpClass(cls):
        cls._block_media_dir = tempfile.mkdtemp(prefix="bakery-block-media-")
        cls.addClassCleanup(shutil.rmtree, cls._block_media_dir, True)
        cls._block_media_override = override_settings(MEDIA_ROOT=cls._block_media_dir)
        cls._block_media_override.enable()
        cls.addClassCleanup(cls._block_media_override.disable)
        super().setUpClass()

    def render_blocks(self, *blocks):
        """Given: 블록들을 본문으로 가진 페이지 / When: 공개 URL 요청."""
        self._block_seq = getattr(self, "_block_seq", 0) + 1
        page = factories.make_block_page(self.home, list(blocks), title="Block page %d" % self._block_seq)
        response = self.client.get(page.url)
        self.assertEqual(response.status_code, 200)
        return response


class HeadingBlockTests(BlockTestCase):
    @covers("F-BLOCK-001", test_id="T-BLOCK-001-FUNC-001")
    def test_heading_size_selects_tag(self):
        # ⚠️S-05: size="" 이면 제목이 통째로 사라진다(현재 동작을 고정).
        # 의도: 빈 크기에도 제목이 보이거나, 입력 단계에서 size를 필수로 막는다.
        cases = [
            # (size, 제목 텍스트, 있어야 하는 조각, 없어야 하는 조각)
            ("h2", "Alpha title", "<h2>Alpha title</h2>", ("<h3>Alpha", "<h4>Alpha")),
            ("h3", "Bravo title", "<h3>Bravo title</h3>", ("<h2>Bravo", "<h4>Bravo")),
            ("h4", "Charlie title", "<h4>Charlie title</h4>", ("<h2>Charlie", "<h3>Charlie")),
            ("", "Delta title", None, ("Delta title",)),
        ]
        for size, text, expected, forbidden in cases:
            with self.subTest(size=size):
                # Given/When
                response = self.render_blocks({"type": "heading_block", "value": {"heading_text": text, "size": size}})
                # Then
                if expected:
                    self.assertContains(response, expected, html=False)
                for fragment in forbidden:
                    self.assertNotContains(response, fragment)

    @covers("F-BLOCK-001", test_id="T-BLOCK-001-FUNC-002")
    def test_heading_text_is_escaped(self):
        # Given: 제목 텍스트에 HTML 특수문자 / When: 렌더 / Then: 이스케이프되어 출력
        response = self.render_blocks(
            {"type": "heading_block", "value": {"heading_text": "<i>x</i> & y", "size": "h2"}})
        self.assertContains(response, "<h2>&lt;i&gt;x&lt;/i&gt; &amp; y</h2>", html=False)
        self.assertNotContains(response, "<h2><i>x</i>")


class ImageBlockTests(BlockTestCase):
    @covers("F-BLOCK-002", test_id="T-BLOCK-002-FUNC-001")
    def test_image_block_caption_and_attribution(self):
        # ⚠️S-11: 캡션·출처가 비어도 " - " 가 항상 붙는다(현재 동작을 고정).
        # 의도: 값이 있는 쪽만 구분자와 함께 보이고, 둘 다 없으면 figcaption 자체를 생략한다.
        cases = [
            # (caption, attribution, 기대 figcaption 내용)
            ("Fresh loaf", "Ada", "Fresh loaf - Ada"),
            ("Fresh loaf", "", "Fresh loaf - "),
            ("", "Ada", " - Ada"),
            ("", "", " - "),
        ]
        image = factories.make_block_image()
        for caption, attribution, expected in cases:
            with self.subTest(caption=caption, attribution=attribution):
                response = self.render_blocks({"type": "image_block", "value": {
                    "image": image.pk, "caption": caption, "attribution": attribution}})
                self.assertContains(response, "<figcaption>%s</figcaption>" % expected, html=False)

    @covers("F-BLOCK-002", test_id="T-BLOCK-002-FUNC-002")
    def test_image_block_renders_resized_image(self):
        # Given: 60x40 이미지 / When: 렌더 / Then: fill-600x600 렌디션 img가 figure 안에 있다
        image = factories.make_block_image()
        response = self.render_blocks({"type": "image_block", "value": {"image": image.pk}})
        assert_ok_with_text(self, response, "<figure>", "fill-600x600")
        self.assertContains(response, "<img ", html=False)


class QuoteBlockTests(BlockTestCase):
    @covers("F-BLOCK-003", test_id="T-BLOCK-003-FUNC-001")
    def test_quote_block_with_and_without_attribution(self):
        cases = [
            # (인용문, 출처, 기대 출처 조각)
            ("Bread is life", "Mary Berry", '<p class="attribute_name">Mary Berry</p>'),
            ("Rise and shine", "", '<p class="attribute_name"></p>'),
        ]
        for text, name, expected in cases:
            with self.subTest(attribute_name=name):
                response = self.render_blocks({"type": "block_quote", "value": {"text": text, "attribute_name": name}})
                assert_ok_with_text(self, response, "<blockquote>", '<p class="text">%s</p>' % text, expected)


class ParagraphBlockTests(BlockTestCase):
    @covers("F-BLOCK-004", test_id="T-BLOCK-004-FUNC-001")
    def test_paragraph_block_renders_rich_text(self):
        # Given: 굵게·링크가 든 리치텍스트 / When: 렌더 / Then: 태그가 그대로 출력된다
        response = self.render_blocks({"type": "paragraph_block", "value":
                                       '<p>Hello <b>bold</b> <a href="https://example.com/">link</a></p>'})
        assert_ok_with_text(self, response, "<b>bold</b>", '<a href="https://example.com/">link</a>')

    @covers("F-BLOCK-004", test_id="T-BLOCK-004-FUNC-002")
    def test_paragraph_block_script_tag_current_behavior(self):
        # 🔍 확인: 스크립트 태그 입력이 렌더 단계에서 정제되는지 실제로 관찰해 고정한다.
        response = self.render_blocks({"type": "paragraph_block", "value": "<p>safe</p><script>alert(1)</script>"})
        body = response.content.decode()
        self.assertIn("<p>safe</p>", body)
        # 관찰 결과(2.16): 렌더 단계에서는 정제되지 않고 그대로 출력된다(정제는 편집기 입력 단계 몫).
        # 의도: 출력 시점에도 script 가 제거되는 것이 안전하다. 업그레이드 후 달라지면 의도된 변화인지 확인한다.
        self.assertIn("<script>alert(1)</script>", body)


class EmbedBlockTests(BlockTestCase):
    @covers("F-BLOCK-005", test_id="T-BLOCK-005-FUNC-001")
    def test_embed_block_renders_cached_embed_html(self):
        # Given: 외부 호출 없이 쓰도록 DB 임베드 캐시를 미리 채운다 / When: 렌더 / Then: 캐시된 html 출력
        url = "https://www.youtube.com/watch?v=abc123"
        html = '<iframe src="https://www.youtube.com/embed/abc123"></iframe>'
        factories.make_block_embed_cache(url, html)
        response = self.render_blocks({"type": "embed_block", "value": url})
        self.assertContains(response, html, html=False)
