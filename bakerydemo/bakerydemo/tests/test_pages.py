"""HOME / PAGE / GALLERY / FORM / PEOPLE 도메인."""
from . import factories
from .asserts import assert_ok_with_text
from .base import SiteTestCase
from .ids import covers


class HomeAndStaticPageTests(SiteTestCase):
    @covers("F-HOME-001", test_id="T-HOME-001-FUNC-001")
    def test_home_page_renders(self):
        # Given: 홈페이지가 사이트 루트다 / When: "/" 요청 / Then: 200과 제목
        response = self.client.get("/")
        assert_ok_with_text(self, response, "Home")

    @covers("F-PAGE-001", test_id="T-PAGE-001-FUNC-001")
    def test_standard_page_renders(self):
        page = factories.make_standard_page(self.home, "About us")
        response = self.client.get(page.url)
        assert_ok_with_text(self, response, "About us")

    @covers("F-GALLERY-001", test_id="T-GALLERY-001-FUNC-001")
    def test_gallery_page_renders(self):
        page = factories.make_gallery_page(self.home, "Our gallery")
        response = self.client.get(page.url)
        assert_ok_with_text(self, response, "Our gallery")


class FormPageTests(SiteTestCase):
    @covers("F-FORM-001", test_id="T-FORM-001-FUNC-001")
    def test_form_page_shows_fields(self):
        page = factories.make_form_page(self.home)
        response = self.client.get(page.url)
        assert_ok_with_text(self, response, "Your name")

    @covers("F-FORM-002", test_id="T-FORM-002-FUNC-001")
    def test_valid_submission_shows_thank_you(self):
        page = factories.make_form_page(self.home)
        response = self.client.post(page.url, {"your_name": "Ada"})
        assert_ok_with_text(self, response, "Thanks!")


class PeopleTests(SiteTestCase):
    @covers("F-PEOPLE-001", test_id="T-PEOPLE-001-FUNC-001")
    def test_person_string_is_first_and_last_name(self):
        cases = [
            ("Ada", "Baker", "Ada Baker"),
            ("Kim", "Min Su", "Kim Min Su"),
        ]
        for first, last, expected in cases:
            with self.subTest(first=first, last=last):
                person = factories.make_person(first, last)
                self.assertEqual(str(person), expected)
