"""ADMIN 도메인 확장 (F-ADMIN-002 ~ 006)."""
from bakerydemo.base.models import People, StandardPage
from bakerydemo.blog.models import BlogPage
from bakerydemo.breads.models import BreadPage

from . import factories
from .base import SiteTestCase
from .ids import covers


class DjangoAdminAccessTests(SiteTestCase):
    @covers("F-ADMIN-002", test_id="T-ADMIN-002-SEC-001")
    def test_django_admin_requires_login(self):
        # Given: 로그인하지 않은 방문자, 로그인한 슈퍼유저, 관리자 권한 없는 스태프
        # When/Then: 사용자별로 /django-admin/ 에 접근한다
        cases = [
            # (설명, 사용자 만들기, 기대 상태, 기대 Location)
            ("anonymous", None, 302, "/django-admin/login/?next=/django-admin/"),
            ("superuser", factories.make_admin_user, 200, None),
        ]
        for name, make_user, status, location in cases:
            with self.subTest(user=name):
                self.client.logout()
                if make_user:
                    self.client.force_login(make_user("dj_" + name))
                response = self.client.get("/django-admin/")
                self.assertEqual(response.status_code, status)
                if location:
                    self.assertEqual(response["Location"], location)


class AdminLoginPermissionTests(SiteTestCase):
    @covers("F-ADMIN-003", test_id="T-ADMIN-003-SEC-001")
    def test_wagtail_admin_login_and_permissions(self):
        # Given: 익명 / 슈퍼유저 / access_admin 권한 편집자 / 권한 없는 스태프
        cases = [
            # (설명, 사용자 만들기, 기대 상태, Location 에 포함될 문자열)
            ("anonymous", None, 302, "/admin/login/"),
            ("superuser", factories.make_admin_user, 200, None),
            ("editor", factories.make_editor_user, 200, None),
            ("staff_without_access", factories.make_staff_user_without_admin_access, 302, "/admin/login/"),
        ]
        for name, make_user, status, location in cases:
            with self.subTest(user=name):
                self.client.logout()
                if make_user:
                    self.client.force_login(make_user())
                # When
                response = self.client.get("/admin/")
                # Then
                self.assertEqual(response.status_code, status)
                if location:
                    self.assertIn(location, response["Location"])

    @covers("F-ADMIN-003", test_id="T-ADMIN-003-FUNC-001")
    def test_login_form_accepts_valid_and_rejects_invalid_credentials(self):
        # Given: 슈퍼유저 계정
        factories.make_admin_user("login_user")
        cases = [
            # (비밀번호, 기대 상태, 기대 Location)
            (factories.ADMIN_TEST_PASSWORD, 302, "/admin/"),
            ("wrong-password", 200, None),
        ]
        for password, status, location in cases:
            with self.subTest(password_ok=password == factories.ADMIN_TEST_PASSWORD):
                self.client.logout()
                # When: 로그인 폼 제출
                response = self.client.post("/admin/login/", {"username": "login_user", "password": password})
                # Then: 성공이면 관리자 홈으로 이동, 실패면 폼을 다시 보여 준다
                self.assertEqual(response.status_code, status)
                if location:
                    self.assertEqual(response["Location"], location)
                    self.assertEqual(self.client.get("/admin/").status_code, 200)
                else:
                    self.assertEqual(self.client.get("/admin/").status_code, 302)


class AdminPageCreationTests(SiteTestCase):
    @covers("F-ADMIN-004", test_id="T-ADMIN-004-FUNC-001")
    def test_page_creation_respects_parent_constraints(self):
        # Given: 슈퍼유저, 홈 아래 블로그 목록·빵 목록
        blog_index = factories.make_blog_index(self.home)
        bread_index = factories.make_bread_index(self.home)
        self.client.force_login(factories.make_admin_user())
        cases = [
            # (모델, 부모 페이지, 기대 상태). 허용=200, 불가=302(관리자 홈으로 이동, Wagtail 2.16 동작)
            (BlogPage, blog_index, 200),
            (BlogPage, self.home, 302),
            (BlogPage, bread_index, 302),
            (BreadPage, bread_index, 200),
            (BreadPage, self.home, 302),
            (StandardPage, self.home, 200),
        ]
        for model, parent, status in cases:
            with self.subTest(model=model.__name__, parent=parent.title):
                url = "/admin/pages/add/%s/%s/%d/" % (model._meta.app_label, model._meta.model_name, parent.id)
                # When
                response = self.client.get(url)
                # Then: 화면 결과와 모델 설정이 일치한다
                self.assertEqual(response.status_code, status)
                if status == 302:
                    self.assertEqual(response["Location"], "/admin/")
                self.assertEqual(model in parent.specific_class.allowed_subpage_models(), status == 200)


class AdminMenuTests(SiteTestCase):
    @covers("F-ADMIN-005", test_id="T-ADMIN-005-FUNC-001")
    def test_menu_groups_and_people_list(self):
        # Given: 슈퍼유저, 직함이 다른 사람 2명
        factories.make_person("Alice", "Smith", "Baker")
        factories.make_person("Bob", "Jones", "Cashier")
        self.client.force_login(factories.make_admin_user())
        # When: 관리자 홈(메뉴 포함)을 연다
        home = self.client.get("/admin/")
        # Then: 두 메뉴 그룹 이름이 있다
        for label in ("Bread Categories", "Bakery Misc"):
            with self.subTest(menu=label):
                self.assertContains(home, label)
        # When/Then: 사람 목록 — 기본·직함 필터·이름 검색
        cases = [
            # (쿼리, 보여야 할 것, 없어야 할 것)
            ("", ["Alice", "Bob"], []),
            ("?job_title=Baker", ["Alice"], ["Bob"]),
            ("?q=Jones", ["Bob"], ["Alice"]),
            ("?q=Alice", ["Alice"], ["Bob"]),
        ]
        for query, present, absent in cases:
            with self.subTest(query=query):
                response = self.client.get("/admin/base/people/" + query)
                self.assertEqual(response.status_code, 200)
                for text in present:
                    self.assertContains(response, text)
                for text in absent:
                    self.assertNotContains(response, text)
        listing = self.client.get("/admin/base/people/").content.decode()
        for column in ("First name", "Last name", "Job title", "Thumb image"):
            with self.subTest(column=column):
                self.assertIn(column, listing)
        self.assertEqual(People.objects.count(), 2)


class AdminPublishToggleTests(SiteTestCase):
    @covers("F-ADMIN-006", test_id="T-ADMIN-006-FUNC-001")
    def test_unpublish_and_republish_reflects_on_public_site(self):
        # Given: 공개된 빵 페이지와 슈퍼유저
        index = factories.make_bread_index(self.home)
        bread = factories.make_bread(index, "Toggleword loaf", slug="toggleword-loaf")
        self.client.force_login(factories.make_admin_user())
        url = "/breads/toggleword-loaf/"
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertContains(self.client.get("/search/?q=Toggleword"), "Toggleword loaf")
        # When: 관리자 화면에서 비공개로 전환
        response = self.client.post("/admin/pages/%d/unpublish/" % bread.id)
        # Then: 관리자 요청은 성공 이동, 공개 URL 404, 목록·검색에서 사라진다
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertNotContains(self.client.get("/breads/"), "Toggleword loaf")
        self.assertNotContains(self.client.get("/search/?q=Toggleword"), "Toggleword loaf")
        # When: 다시 공개
        bread.refresh_from_db()
        bread.save_revision().publish()
        # Then: 모두 복귀한다
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertContains(self.client.get("/breads/"), "Toggleword loaf")
        self.assertContains(self.client.get("/search/?q=Toggleword"), "Toggleword loaf")
