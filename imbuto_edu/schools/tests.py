from django.test import SimpleTestCase
from django.urls import reverse


class PublicRouteTests(SimpleTestCase):
    def test_public_routes_resolve(self):
        route_names = [
            "home", "schools_page", "compare_schools", "top_schools",
            "sports", "competitions", "careers", "register_school",
            "registration_success", "school_login", "events_news",
            "opportunities",
        ]
        for route_name in route_names:
            with self.subTest(route=route_name):
                self.assertTrue(reverse(route_name))

    def test_parameterized_routes_resolve(self):
        self.assertTrue(reverse("school_detail", args=[1]))
        self.assertTrue(reverse("competition_detail", args=[1]))
        self.assertTrue(reverse("event_detail", args=[1]))
        self.assertTrue(reverse("opportunity_detail", args=[1]))
