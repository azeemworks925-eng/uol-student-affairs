"""Polish v2 P3a (DEC-347): the auth card family for each real trigger, and the error pages.

The landing page itself is covered in test_frontend.LandingPageTests. Every address is made up.
"""

import re
from unittest import mock

from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.template.loader import get_template
from django.test import Client, RequestFactory, TestCase, override_settings
from django.urls import reverse

from .helpers import GOOGLE_PROVIDERS, google_claims, google_sign_in, make_academics, make_student, make_super_admin

PLAIN_STATIC = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
HOME_LINK = '<a class="sa-back" href="/">'


def card(response, doodle=None):
    """The compact auth card, with its doodle (DEC-354) or, where the set has none, no art at all."""
    html = response.content.decode()
    assert 'class="sa-auth-card' in html, "not the compact card"
    assert "data-doodle-slot" not in html, "an empty doodle slot shipped"
    main = html[html.index('<main id="main"'):html.index("</main>")]
    if doodle:
        assert f'<svg data-doodle="{doodle}" class="sa-art sa-art--l"' in main, f"no {doodle} doodle"
        assert main.count("<svg data-doodle=") == 1, "more than one doodle in the card"
    else:
        assert "data-doodle=" not in main, "a doodle where the set has none"
    return html


class AuthCardTriggerTests(TestCase):
    """Each auth page, reached the way a person really reaches it."""

    @classmethod
    def setUpTestData(cls):
        cls.academics = make_academics()
        cls.student = make_student(academics=cls.academics)

    @override_settings(SOCIALACCOUNT_PROVIDERS=GOOGLE_PROVIDERS)
    def test_wrong_account(self):
        response = google_sign_in(self.client, google_claims("someone@gmail.example", hd=None))
        self.assertEqual(response.status_code, 403)
        html = card(response)
        self.assertIn("That account can't sign in", html)
        self.assertIn('<p class="sa-auth-chip">', html)
        self.assertIn("someone@gmail.example", html)
        self.assertIn("Try another account", html)
        self.assertIn(HOME_LINK, html)

    def test_sign_in_did_not_finish(self):
        for url_name, status in (("socialaccount_login_error", 401), ("socialaccount_login_cancelled", 200)):
            with self.subTest(page=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, status)
                html = card(response)
                self.assertIn("Sign-in didn't finish", html)
                self.assertIn("Google didn't finish signing you in. Try again.", html)
                self.assertIn(f'<a class="btn btn-sa-primary btn-lg" href="{reverse("account_login")}">Try again</a>', html)
                self.assertIn(HOME_LINK, html)

    def test_account_inactive(self):
        html = card(self.client.get(reverse("account_inactive")))
        self.assertIn("This account is inactive", html)
        self.assertIn(HOME_LINK, html)

    def test_session_timed_out(self):
        self.client.force_login(self.student)
        self.client.get(reverse("student_home"))
        self.client.session.flush()
        response = self.client.get(reverse("student_home"), follow=True)
        html = card(response)
        self.assertIn("Session timed out", html)
        self.assertIn("Your session timed out. Please sign in again.", html)
        self.assertNotIn('class="sa-split"', html)

    def test_signed_out(self):
        self.client.force_login(self.student)
        html = card(self.client.get(reverse("account_logout")))
        self.assertIn("Sign out?", html)
        # Signing out lands on the split sign-in page with the toast (DEC-337).
        response = self.client.post(reverse("account_logout"), follow=True)
        self.assertContains(response, 'class="sa-split sa-split--app"')
        self.assertContains(response, "You’ve signed out")

    def test_registration(self):
        self.client.force_login(make_student("23456789@student.uol.edu.pk", full_name=""))
        response = self.client.get(reverse("home"), follow=True)
        self.assertTemplateUsed(response, "accounts/register.html")
        html = card(response, "profile-card")
        self.assertIn("Complete your profile", html)
        self.assertIn("23456789", html)  # the SAP ID, taken from the email
        self.assertIn('name="gender"', html)  # P4b: a Male | Female segmented control

    def test_sign_in_page_is_not_a_card(self):
        response = self.client.get(reverse("account_login"))
        self.assertRegex(response.content.decode().replace("\n", " "), r'<div class="sa-split-panel"><div class="sa-scene">.*?<div class="sa-campus">')
        self.assertNotContains(response, "data-doodle-slot")
        self.assertNotContains(response, 'class="sa-auth-card')


@override_settings(DEBUG=False, STORAGES=PLAIN_STATIC)
class ErrorPageTests(TestCase):
    """Django's own handlers render the portal's templates with DEBUG off."""

    @classmethod
    def setUpTestData(cls):
        cls.student = make_student(academics=make_academics())

    def test_404(self):
        response = self.client.get("/no-such-page/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")
        html = card(response, "error")
        self.assertIn("Page not found", html)
        self.assertIn('<a class="btn btn-sa-primary btn-lg" href="/">Go home</a>', html)

    def test_404_for_a_forbidden_page_looks_the_same(self):
        """A page hidden from this role is the same 404 as a page that doesn't exist."""
        missing = self.client.get("/no-such-page/").content.decode()
        self.client.force_login(self.student)
        response = self.client.get(reverse("super_admin_students"))
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")
        main = lambda html: html[html.index('<main id="main"'):html.index("</main>")]  # noqa: E731
        self.assertEqual(main(response.content.decode()), main(missing))

    def test_403(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse("advisor_home"))
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, "403.html")
        html = card(response, "error")
        self.assertIn("No access", html)
        self.assertIn("Go home", html)

    def test_403_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)
        response = client.post(reverse("account_logout"))
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, "403_csrf.html")
        self.assertIn("Page expired", card(response, "error"))

    def test_400(self):
        from django.views.defaults import bad_request

        request = RequestFactory().get("/")
        request.user = AnonymousUser()
        response = bad_request(request, Exception("bad"))
        self.assertEqual(response.status_code, 400)
        self.assertIn("Something went wrong", response.content.decode())
        self.assertIn('<svg data-doodle="error" class="sa-art sa-art--l"', response.content.decode())

    def test_500(self):
        self.client.force_login(make_super_admin())
        self.client.raise_request_exception = False
        with mock.patch("accounts.views.quick_search", side_effect=RuntimeError("boom")):
            response = self.client.get(reverse("quick_search"), {"q": "x"})
        self.assertEqual(response.status_code, 500)
        self.assertTemplateUsed(response, "500.html")
        self.assertContains(response, "Something broke", status_code=500)
        self.assertContains(response, '<a class="btn" href="/">Go home</a>', status_code=500)

    def test_500_renders_with_no_context_at_all(self):
        html = get_template("500.html").render()
        self.assertIn("Something broke", html)
        self.assertIn("It is not an official UOL system.", html)
        # The error doodle, copied in as plain SVG: the same drawing as includes/doodles/error.html.
        drawing = open(settings.BASE_DIR / "templates/includes/doodles/error.html", encoding="utf-8").read()
        drawing = drawing[drawing.index("<svg"):].strip().replace("{{ size|default:'l' }}", "l")
        squash = lambda text: re.sub(r"\s+", " ", text)  # noqa: E731
        self.assertIn(squash(drawing), squash(html))
        self.assertNotIn("{%", html)
        self.assertNotIn("/static/", html)  # stands alone: works even when static files are the problem

    def test_error_templates_render_without_a_request(self):
        for name in ("400.html", "403.html", "404.html", "403_csrf.html"):
            with self.subTest(template=name):
                self.assertIn('href="/">Go home</a>', get_template(name).render({}))
