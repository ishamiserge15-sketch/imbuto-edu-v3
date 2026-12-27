from django.test import SimpleTestCase
from django.urls import reverse


class FinalIntegrationRouteTests(SimpleTestCase):
    """Ensure the main navigation destinations are registered."""

    def test_main_navigation_routes_resolve(self):
        route_names = [
            "home",
            "schools_page",
            "top_schools",
            "compare_schools",
            "sports",
            "competitions",
            "opportunities",
            "careers",
            "events_news",
            "school_login",
            "register_school",
            "school_dashboard",
            "platform_analytics",
        ]

        for route_name in route_names:
            with self.subTest(route=route_name):
                self.assertTrue(reverse(route_name))
