"""BLOG 도메인."""
import datetime

from bakerydemo.blog.models import BlogIndexPage, BlogPage

from . import factories
from .asserts import assert_ok_with_text, assert_order
from .base import SiteTestCase
from .ids import covers


class BlogTests(SiteTestCase):
    def setUp(self):
        self.index = factories.make_blog_index(self.home)

    @covers("F-BLOG-001", test_id="T-BLOG-001-FUNC-001")
    def test_index_lists_live_posts_newest_first(self):
        factories.make_blog_post(self.index, "Older post", published=datetime.date(2021, 1, 1))
        factories.make_blog_post(self.index, "Newer post", published=datetime.date(2022, 6, 1))
        draft = factories.make_blog_post(self.index, "Draft post")
        draft.unpublish()
        response = self.client.get(self.index.url)
        assert_ok_with_text(self, response, "Newer post", "Older post")
        assert_order(self, response, "Newer post", "Older post")
        self.assertNotContains(response, "Draft post")

    @covers("F-BLOG-002", test_id="T-BLOG-002-FUNC-001")
    def test_post_detail_renders(self):
        post = factories.make_blog_post(self.index, "Sourdough tips")
        response = self.client.get(post.url)
        assert_ok_with_text(self, response, "Sourdough tips")

    @covers("F-BLOG-003", test_id="T-BLOG-003-FUNC-001")
    def test_tag_archive_filters_posts(self):
        factories.make_blog_post(self.index, "Tagged post", tags=["rye"])
        factories.make_blog_post(self.index, "Other post", tags=["wheat"])
        response = self.client.get(self.index.url + "tags/rye/")
        assert_ok_with_text(self, response, "Tagged post")
        self.assertNotContains(response, "Other post")

    @covers("F-BLOG-003", test_id="T-BLOG-003-FUNC-002")
    def test_unknown_tag_redirects_to_index(self):
        response = self.client.get(self.index.url + "tags/missing/")
        self.assertRedirects(response, self.index.url, fetch_redirect_response=False)

    @covers("F-BLOG-004", test_id="T-BLOG-004-FUNC-001")
    def test_page_type_hierarchy(self):
        cases = [
            (BlogPage.allowed_parent_page_models(), [BlogIndexPage]),
            (BlogPage.allowed_subpage_models(), []),
            (BlogIndexPage.allowed_subpage_models(), [BlogPage]),
        ]
        for actual, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual([m for m in actual if m is not None and m._meta.app_label == "blog"], expected)
