from datetime import date
from decimal import Decimal

import re

from django.test import Client, TestCase
from django.urls import reverse

from .models import Facility, Lodging, Park, ParkFeature, ParkState, State


class ParkTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.wy = State.objects.create(abbrev="WY", name="Wyoming", region="Mountain West")
        cls.mt = State.objects.create(abbrev="MT", name="Montana", region="Mountain West")
        cls.az = State.objects.create(abbrev="AZ", name="Arizona", region="Southwest")
        cls.ca = State.objects.create(abbrev="CA", name="California", region="West")

        cls.yell = Park.objects.create(
            park_id="YELL", name="Yellowstone National Park", established=date(1872, 3, 1),
            entrance_fee=Decimal("35.00"), size=Decimal("2219791"),
        )
        cls.yell.states.set([cls.wy, cls.mt])
        ParkFeature.objects.create(park=cls.yell, feature_type="Water", name="Yellowstone River")
        Facility.objects.create(park=cls.yell, facility_type="Visitor Center", name="Canyon Visitor Center")

        cls.yose = Park.objects.create(
            park_id="YOSE", name="Yosemite National Park", established=date(1890, 10, 1),
            entrance_fee=Decimal("35.00"), size=Decimal("761268"),
        )
        cls.yose.states.set([cls.ca])
        ParkFeature.objects.create(park=cls.yose, feature_type="Earth", name="Half Dome")

    def park_data(self, **overrides):
        data = {
            "park_id": "TEST",
            "name": "Test Park",
            "established": "2000-01-01",
            "entrance_fee": "10",
            "size": "100",
            "states": [self.az.pk, self.ca.pk],
        }
        data.update(overrides)
        return data


class ListTests(ParkTestCase):
    def test_list_shows_parks_from_database(self):
        response = self.client.get(reverse("park_list"))
        self.assertContains(response, "Yellowstone National Park")
        self.assertContains(response, "Yosemite National Park")

    def test_search_filters_the_list(self):
        response = self.client.get(reverse("park_list"), {"q": "yose"})
        self.assertContains(response, "Yosemite National Park")
        self.assertNotContains(response, "Yellowstone National Park")


class CreateTests(ParkTestCase):
    def test_add_park_saves_park_and_its_states(self):
        response = self.client.post(reverse("park_create"), self.park_data())
        self.assertRedirects(response, reverse("park_list"))
        park = Park.objects.get(pk="TEST")
        self.assertEqual({s.abbrev for s in park.states.all()}, {"AZ", "CA"})

    def test_code_must_be_four_capital_letters(self):
        response = self.client.post(reverse("park_create"), self.park_data(park_id="ab"))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Park.objects.filter(pk="AB").exists())

    def test_at_least_one_state_is_required(self):
        response = self.client.post(reverse("park_create"), self.park_data(states=[]))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Park.objects.filter(pk="TEST").exists())

    def test_duplicate_code_is_rejected(self):
        response = self.client.post(reverse("park_create"), self.park_data(park_id="YELL"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Park.objects.get(pk="YELL").name, "Yellowstone National Park")


class UpdateTests(ParkTestCase):
    def test_update_changes_fields_and_replaces_states(self):
        response = self.client.post(
            reverse("park_update", args=["YELL"]),
            self.park_data(park_id="YELL", name="Yellowstone NP", entrance_fee="40", states=[self.az.pk]),
        )
        self.assertRedirects(response, reverse("park_list"))
        self.yell.refresh_from_db()
        self.assertEqual(self.yell.entrance_fee, Decimal("40.00"))
        self.assertEqual({s.abbrev for s in self.yell.states.all()}, {"AZ"})

    def test_primary_key_cannot_change_on_edit(self):
        self.client.post(
            reverse("park_update", args=["YELL"]),
            self.park_data(park_id="ZZZZ", name="Yellowstone", states=[self.wy.pk]),
        )
        self.assertTrue(Park.objects.filter(pk="YELL").exists())
        self.assertFalse(Park.objects.filter(pk="ZZZZ").exists())


class DeleteTests(ParkTestCase):
    def test_delete_removes_park_and_its_linked_rows(self):
        response = self.client.post(reverse("park_delete", args=["YELL"]))
        self.assertRedirects(response, reverse("park_list"))
        self.assertFalse(Park.objects.filter(pk="YELL").exists())
        self.assertFalse(ParkState.objects.filter(park_id="YELL").exists())
        self.assertFalse(ParkFeature.objects.filter(park_id="YELL").exists())
        self.assertFalse(Facility.objects.filter(park_id="YELL").exists())
        self.assertTrue(Park.objects.filter(pk="YOSE").exists())


class ReportTests(ParkTestCase):
    def report_codes(self, params=None):
        response = self.client.get(reverse("park_report"), params or {})
        self.assertEqual(response.status_code, 200)
        return [p.park_id for p in response.context["parks"]]

    def test_no_filters_shows_every_park(self):
        self.assertEqual(sorted(self.report_codes()), ["YELL", "YOSE"])

    def test_fee_and_size_ranges(self):
        codes = self.report_codes({"min_fee": "30", "max_fee": "36", "min_size": "1000000"})
        self.assertEqual(codes, ["YELL"])

    def test_state_and_feature_filters(self):
        self.assertEqual(self.report_codes({"state": "WY", "features": ["Water"]}), ["YELL"])
        self.assertEqual(self.report_codes({"features": ["Earth"]}), ["YOSE"])
        self.assertEqual(self.report_codes({"state": "AZ", "features": ["Water"]}), [])

    def test_report_before_and_after_a_change(self):
        params = {"min_fee": "30", "max_fee": "36"}
        self.assertEqual(sorted(self.report_codes(params)), ["YELL", "YOSE"])
        self.client.post(
            reverse("park_update", args=["YELL"]),
            self.park_data(park_id="YELL", name="Yellowstone National Park",
                           entrance_fee="40", states=[self.wy.pk]),
        )
        self.assertEqual(self.report_codes(params), ["YOSE"])

    def test_inverted_range_shows_an_error_and_no_results(self):
        response = self.client.get(reverse("park_report"), {"min_fee": "50", "max_fee": "10"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["show_results"])
        self.assertContains(response, "must not be less than")

    def test_feature_checkboxes_come_from_the_database(self):
        ParkFeature.objects.create(park=self.yell, feature_type="Air", name="Test air feature")
        self.assertContains(self.client.get(reverse("park_report")), 'value="Air"')

    def test_state_dropdown_comes_from_the_database(self):
        State.objects.create(abbrev="NV", name="Nevada", region="West")
        self.assertContains(self.client.get(reverse("park_report")), "Nevada")


class CsrfTests(ParkTestCase):
    """The forms must work with Django's CSRF protection switched on."""

    def test_add_park_form_accepts_its_own_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        page = client.get(reverse("park_create"))
        token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page.content.decode()).group(1)
        response = client.post(reverse("park_create"), {**self.park_data(), "csrfmiddlewaretoken": token})
        self.assertRedirects(response, reverse("park_list"))
        self.assertTrue(Park.objects.filter(pk="TEST").exists())

    def test_post_without_csrf_token_is_rejected(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post(reverse("park_create"), self.park_data())
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Park.objects.filter(pk="TEST").exists())


class DetailAndAdminTests(ParkTestCase):
    def setUp(self):
        Lodging.objects.create(park=self.yell, lodging_type="Lodge", name="Old Faithful Inn")

    def test_detail_page_shows_states_facilities_lodging_and_features(self):
        response = self.client.get(reverse("park_detail", args=["YELL"]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Wyoming")
        self.assertContains(response, "Canyon Visitor Center")
        self.assertContains(response, "Old Faithful Inn")
        self.assertContains(response, "Yellowstone River")

    def test_unknown_park_returns_404(self):
        self.assertEqual(self.client.get(reverse("park_detail", args=["ZZZZ"])).status_code, 404)

    def test_new_park_url_still_opens_the_add_form(self):
        self.assertContains(self.client.get("/parks/new/"), "Add a park")

    def test_admin_edits_facilities_lodging_and_features_inline(self):
        from django.contrib.auth.models import User
        admin_user = User.objects.create_superuser("admin", "a@example.com", "pw-for-tests")
        self.client.force_login(admin_user)
        response = self.client.get(reverse("admin:parks_park_change", args=["YELL"]))
        self.assertContains(response, "Canyon Visitor Center")
        self.assertContains(response, "Old Faithful Inn")
        self.assertContains(response, "Yellowstone River")
