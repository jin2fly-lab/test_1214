"""LOCATION 도메인."""
import datetime
from unittest import mock

from . import factories
from .asserts import assert_ok_with_text
from .base import SiteTestCase
from .ids import covers

LOCATIONS_DATETIME = "bakerydemo.locations.models.datetime"


class LocationTests(SiteTestCase):
    def setUp(self):
        self.index = factories.make_location_index(self.home)

    @covers("F-LOCATION-001", test_id="T-LOCATION-001-FUNC-001")
    def test_detail_renders_address_and_coordinates(self):
        loc = factories.make_location(self.index, "Downtown", "1 Main St", "37.5, 127.0")
        response = self.client.get(loc.url)
        assert_ok_with_text(self, response, "1 Main St")
        self.assertEqual(response.context["lat"], "37.5")
        self.assertEqual(response.context["long"].strip(), "127.0")

    @covers("F-LOCATION-002", test_id="T-LOCATION-002-FUNC-001")
    def test_is_open_by_time(self):
        # 2022-01-03 은 월요일이다
        loc = factories.make_location(self.index)
        factories.add_hours(loc, "MON", datetime.time(9, 0), datetime.time(17, 0))
        cases = [
            (datetime.datetime(2022, 1, 3, 12, 0), True),    # 영업 시간 안
            (datetime.datetime(2022, 1, 3, 8, 0), False),    # 영업 전
            (datetime.datetime(2022, 1, 3, 18, 0), False),   # 영업 후
            (datetime.datetime(2022, 1, 4, 12, 0), False),   # 시간표 없는 요일(화)
        ]
        for now, expected in cases:
            with self.subTest(now=now):
                with mock.patch(LOCATIONS_DATETIME) as fake:
                    fake.now.return_value = now
                    self.assertIs(loc.is_open(), expected)

    @covers("F-LOCATION-003", test_id="T-LOCATION-003-FUNC-001")
    def test_index_renders(self):
        factories.make_location(self.index, "Uptown")
        response = self.client.get(self.index.url)
        assert_ok_with_text(self, response, "Uptown")
