"""User-facing wording (Polish v2 P2b): every role sees "class", never "cohort".

Code keeps its names (models, fields, URLs, query parameters, CSS classes); only text a person
can read is checked: text nodes and the attributes that are read out or shown (title,
aria-label, placeholder, data-tip, alt, visible values). The demo data is seeded, then every
distinct page reachable by links is opened for each role, including empty states, filter menus
and the dialogs already in the HTML.
"""

import re
from html.parser import HTMLParser
from io import StringIO
from urllib.parse import urljoin, urlparse

from django.core.management import call_command
from django.test import TestCase, override_settings

from accounts.models import User

SHOWN_ATTRIBUTES = {"title", "aria-label", "placeholder", "data-tip", "alt", "data-label", "data-pattern-message",
                    "data-submit-label"}
SKIPPED = ("/static/", "/admin/", "/accounts/logout", "/dev/", "/meetings/")  # files, fallback admin, sign-out
COHORT = re.compile(r"cohort", re.IGNORECASE)
# Pages links don't reach on their own: no-results states and the opened forms.
EXTRA_PAGES = ["/student/complaints/?q=zzzz", "/advisor/complaints/?q=zzzz", "/super-admin/complaints/?q=zzzz",
               "/super-admin/people/students/?q=zzzz", "/super-admin/people/staff/?tab=admins",
               "/super-admin/representatives/?status=inactive", "/advisor/meetings/?view=list",
               "/student/meetings/?view=list", "/super-admin/meetings/?view=list"]


class ShownText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hidden = 0
        self.texts, self.links = [], []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag in ("script", "style"):
            self.hidden += 1
        if tag == "a" and attributes.get("href"):
            self.links.append(attributes["href"])
        for name, value in attrs:
            if value and (name in SHOWN_ATTRIBUTES or (name == "value" and attributes.get("type") in ("submit", "button"))):
                self.texts.append(value)

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.hidden:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden and data.strip():
            self.texts.append(data.strip())


def page_kind(path):
    """One page per kind: /student/complaints/CMP-2026-00004/ and …00003/ are the same page."""
    return re.sub(r"/[A-Z]{2,3}-\d{4}-\d{5}/", "/REF/", re.sub(r"/\d+/", "/N/", path))


@override_settings(DEBUG=True, DEMO_STAFF_EMAILS=[])
class NoCohortWordingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=StringIO())

    def crawl(self, user):
        self.client.force_login(user)
        queue, seen_kinds, problems = ["/", *EXTRA_PAGES], set(), []
        while queue:
            path = queue.pop(0)
            kind = page_kind(urlparse(path).path) + ("?" + urlparse(path).query if urlparse(path).query else "")
            if kind in seen_kinds:
                continue
            seen_kinds.add(kind)
            response = self.client.get(path, follow=True)
            if "text/html" not in response.get("Content-Type", ""):
                continue
            parser = ShownText()
            parser.feed(response.content.decode())
            problems += [f"{path}: {text[:100]}" for text in parser.texts if COHORT.search(text)]
            for link in parser.links:
                url = urlparse(urljoin("http://testserver" + path, link))
                if url.netloc != "testserver" or url.path.startswith(SKIPPED):
                    continue
                # Paths only (each list's filter menus are already in its HTML); the empty and
                # no-results states are covered by the extra paths below.
                queue.append(url.path)
        return seen_kinds, problems

    def test_no_role_sees_the_word_cohort(self):
        users = {
            "student": User.objects.get(email="12345678@student.uol.edu.pk"),
            "batch advisor": User.objects.get(email="demo.advisor@se.uol.edu.pk"),
            "super admin": User.objects.get(email="demo.admin@se.uol.edu.pk"),
        }
        for role, user in users.items():
            with self.subTest(role=role):
                pages, problems = self.crawl(user)
                self.assertGreater(len(pages), 15)  # the crawl really went through the portal
                self.assertEqual(problems, [])

    def test_the_class_chip_keeps_the_full_class_in_its_tooltip(self):
        from complaints.models import Complaint

        student = User.objects.get(email="12345678@student.uol.edu.pk")
        self.client.force_login(student)
        reference = Complaint.objects.filter(student=student).first().reference
        html = self.client.get(f"/student/complaints/{reference}/").content.decode()
        self.assertIn('class="sa-cohort" title="DEMO', html)  # a CSS class name, not wording


@override_settings(DEBUG=False, DEMO_STAFF_EMAILS=[], STORAGES={
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}})
class PublicPagesWordingTests(TestCase):
    """The public home page, the sign-in page, every auth card and the error pages (P3a)."""

    def shown(self, response):
        parser = ShownText()
        parser.feed(response.content.decode())
        return parser.texts

    def test_public_and_auth_pages_never_say_cohort(self):
        from django.template.loader import get_template
        from django.urls import reverse

        from accounts.tests.helpers import make_academics, make_student

        pages = {path: self.client.get(path, follow=True) for path in (
            "/", reverse("account_login"), reverse("account_inactive"), reverse("socialaccount_login_error"),
            reverse("socialaccount_login_cancelled"), "/no-such-page/")}
        student = make_student(academics=make_academics())
        self.client.force_login(student)
        self.client.get(reverse("student_home"))
        pages["sign-out"] = self.client.get(reverse("account_logout"))
        self.client.session.flush()
        pages["timed out"] = self.client.get(reverse("student_home"), follow=True)
        self.client.force_login(make_student("23456789@student.uol.edu.pk", full_name=""))
        pages["registration"] = self.client.get(reverse("home"), follow=True)
        problems = [f"{name}: {text}" for name, response in pages.items() for text in self.shown(response)
                    if COHORT.search(text)]
        from django.template.loader import render_to_string
        from django.test import RequestFactory

        request = RequestFactory().get("/")
        request.user = student
        rendered = {name: get_template(name).render() for name in ("400.html", "403.html", "403_csrf.html", "500.html")}
        rendered["denied"] = render_to_string("accounts/sign_in_denied.html", {"reason": "x", "email": "a@b.example"}, request)
        for name, html in rendered.items():
            parser = ShownText()
            parser.feed(html)
            problems += [f"{name}: {text}" for text in parser.texts if COHORT.search(text)]
        self.assertGreater(len(pages), 8)
        self.assertEqual(problems, [])
