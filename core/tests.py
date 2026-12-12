from django.test import TestCase
from django.urls import reverse

from .models import CarouselSlide, Page


class CoreTests(TestCase):
    def test_home_shows_carousel_from_database(self):
        r = self.client.get(reverse("core:home"))
        self.assertContains(r, "data-carousel")
        for slide in CarouselSlide.objects.live():
            self.assertContains(r, slide.title)
        CarouselSlide.objects.create(title="Brand new slide", is_published=False)
        self.assertNotContains(self.client.get(reverse("core:home")), "Brand new slide")

    def test_search(self):
        r = self.client.get(reverse("core:search"), {"q": "fees"})
        self.assertContains(r, "Requirements, fees and photo rules")
        r = self.client.get(reverse("core:search"), {"q": "privacy"})
        self.assertContains(r, "Privacy notice")

    def test_home_has_gov_header(self):
        r = self.client.get(reverse("core:home"))
        self.assertContains(r, "emblem.svg")
        self.assertContains(r, "Renew Your Zimbabwean Passport")
        self.assertContains(r, 'role="search"')

    def test_dynamic_pages(self):
        r = self.client.get(reverse("core:page", args=["privacy"]))
        self.assertContains(r, "Privacy notice")
        Page.objects.filter(slug="privacy").update(is_published=False)
        self.assertEqual(self.client.get(reverse("core:page", args=["privacy"])).status_code, 404)

    def test_security_headers(self):
        r = self.client.get(reverse("core:home"))
        self.assertIn("script-src 'self'", r["Content-Security-Policy"])
        self.assertEqual(r["X-Frame-Options"], "DENY")
        self.assertEqual(r["X-Content-Type-Options"], "nosniff")


class CookieConsentTests(TestCase):
    def test_banner_shown_until_choice_made(self):
        self.assertContains(self.client.get("/"), "data-cookie-banner")
        r = self.client.post(reverse("core:cookie_consent"), {"choice": "reject", "next": "/"})
        self.assertRedirects(r, "/")
        self.assertEqual(r.cookies["zg_cookie_consent"].value, "1:")
        self.assertTrue(r.cookies["zg_cookie_consent"]["httponly"])
        self.assertNotContains(self.client.get("/"), "data-cookie-banner")

    def test_theme_cookie_only_with_preferences_consent(self):
        r = self.client.post(reverse("core:set_theme"), {"theme": "dark"})
        self.assertNotIn("zg_theme", r.cookies)
        self.client.post(reverse("core:cookie_consent"), {"choice": "accept"})
        r = self.client.post(reverse("core:set_theme"), {"theme": "dark"})
        self.assertEqual(r.cookies["zg_theme"].value, "dark")
        self.assertContains(self.client.get("/"), 'data-theme="dark"')

    def test_cookie_settings_form(self):
        self.client.post(reverse("core:cookies"), {"preferences": "on"})
        self.assertEqual(self.client.cookies["zg_cookie_consent"].value, "1:preferences")
        r = self.client.get(reverse("core:cookies"))
        self.assertContains(r, 'name="preferences" checked')

    def test_consent_redirect_is_not_open(self):
        r = self.client.post(reverse("core:cookie_consent"), {"choice": "accept", "next": "https://evil.example/"})
        self.assertRedirects(r, "/", fetch_redirect_response=False)
