"""API 도메인: 이미지·문서·페이지 필터·페이지 상세 (/api/v2/)."""
from . import factories
from .base import ApiTempMediaSiteTestCase, SiteTestCase
from .ids import covers


class ImagesApiTests(ApiTempMediaSiteTestCase):
    @covers("F-API-002", test_id="T-API-002-FUNC-001")
    def test_images_api_total_count_matches_image_count(self):
        # Given: 이미지 0, 1, 3장 상태를 차례로 만든다 (경계: 0과 1, 그 다음 값)
        titles = ["Rye", "Sourdough", "Bagel"]
        expected_counts = [0, 1, 3]
        created = 0
        for expected in expected_counts:
            while created < expected:
                factories.make_api_image(titles[created])
                created += 1
            with self.subTest(images=expected):
                # When
                response = self.client.get("/api/v2/images/")
                # Then
                self.assertEqual(response.status_code, 200)
                self.assertIn("application/json", response["Content-Type"])
                data = response.json()
                self.assertEqual(data["meta"]["total_count"], expected)
                self.assertEqual(len(data["items"]), expected)
        self.assertEqual({item["title"] for item in data["items"]}, set(titles))


class DocumentsApiTests(ApiTempMediaSiteTestCase):
    @covers("F-API-003", test_id="T-API-003-FUNC-001")
    def test_documents_api_lists_documents_or_empty(self):
        # Given: 문서 0건 → 2건
        # When / Then
        response = self.client.get("/api/v2/documents/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["items"], [])
        self.assertEqual(response.json()["meta"]["total_count"], 0)

        factories.make_api_document("Menu")
        factories.make_api_document("Recipe")
        response = self.client.get("/api/v2/documents/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["meta"]["total_count"], 2)
        self.assertEqual({item["title"] for item in data["items"]}, {"Menu", "Recipe"})


class PagesApiTests(SiteTestCase):
    def setUp(self):
        self.bread_index = factories.make_bread_index(self.home)
        self.breads = [factories.make_bread(self.bread_index, "Bread %d" % n) for n in (1, 2, 3)]
        self.draft = factories.add_child(self.bread_index, type(self.breads[0]), title="Hidden Bread", live=False)
        factories.make_standard_page(self.home, "About")

    @covers("F-API-004", test_id="T-API-004-FUNC-001")
    def test_pages_api_type_filter_and_limit(self):
        # Given: 공개 빵 3개 + 비공개 빵 1개 + 표준 페이지 1개
        # When / Then: (쿼리, 기대 항목 수) — limit 이 전체 수의 직전·같음·직후
        cases = [
            ("type=breads.BreadPage&limit=2", 2),
            ("type=breads.BreadPage&limit=3", 3),
            ("type=breads.BreadPage&limit=4", 3),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                response = self.client.get("/api/v2/pages/?" + query)
                self.assertEqual(response.status_code, 200)
                data = response.json()
                self.assertEqual(len(data["items"]), expected)
                # 비공개 빵은 전체 개수에도 들어가지 않는다
                self.assertEqual(data["meta"]["total_count"], 3)
                for item in data["items"]:
                    self.assertEqual(item["meta"]["type"], "breads.BreadPage")
                    self.assertNotEqual(item["title"], "Hidden Bread")

    @covers("F-API-004", test_id="T-API-004-FUNC-002")
    def test_pages_api_rejects_bad_query(self):
        # Given / When / Then: 잘못된 값은 400 (limit 최대 기본값 20 의 직후 21 포함)
        cases = [
            "limit=abc",
            "limit=21",
            "type=x.Y",
        ]
        for query in cases:
            with self.subTest(query=query):
                response = self.client.get("/api/v2/pages/?" + query)
                self.assertEqual(response.status_code, 400)

    @covers("F-API-005", test_id="T-API-005-FUNC-001")
    def test_pages_api_detail_and_not_found(self):
        # Given: 공개 빵 1개, 비공개 빵 1개, 존재하지 않는 id
        bread = self.breads[0]
        missing_id = self.draft.id + 1000
        # When / Then: (id, 기대 상태)
        cases = [
            (bread.id, 200),
            (self.draft.id, 404),
            (missing_id, 404),
        ]
        for page_id, status in cases:
            with self.subTest(page_id=page_id):
                response = self.client.get("/api/v2/pages/%d/" % page_id)
                self.assertEqual(response.status_code, status)
                self.assertIn("application/json", response["Content-Type"])
                if status == 200:
                    self.assertEqual(response.json()["title"], "Bread 1")
                    self.assertEqual(response.json()["id"], bread.id)
                else:
                    self.assertIn("message", response.json())
