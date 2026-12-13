"""Production frontend: layouts, role navigation, home pages and accessibility hooks."""

import re
from datetime import datetime
from unittest import mock

from django.contrib.staticfiles import finders
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.forms import StudentRegistrationForm
from accounts.presentation import NOTHING_TO_SHOW, Summary, first_name, greeting, personal_summary

from accounts import navigation
from accounts.models import User

from .helpers import GOOGLE_PROVIDERS, cohort, make_academics, make_advisor, make_student, make_super_admin

FOOTER = "It is not an official UOL system."  # the disclaimer on every public page (DEC-347)
HOME_LINK = '<a class="sa-back" href="/">'  # "← Home" on every auth card
UNBUILT_WORDING = ("Soon", "not available yet", "Available soon", 'aria-disabled="true"')


def hero_card(html):
    """The home's Tier 1 hero card."""
    start = html.index('<header class="sa-hero-card')  # "sa-hero-card sa-hero-card--art" with a doodle
    return html[start:html.index("</header>", start)]


def section(html, opening):
    """The markup from `opening` to the first closing </nav> after it."""
    start = html.index(opening)
    return html[start:html.index("</nav>", start)]


class PersonalSummaryTests(SimpleTestCase):
    def test_no_updates(self):
        self.assertEqual(personal_summary([]), Summary(NOTHING_TO_SHOW))
        self.assertEqual(NOTHING_TO_SHOW, "Nothing needs your attention today.")

    def test_one_update_is_described_directly(self):
        self.assertEqual(personal_summary(["Your complaint was resolved."]), Summary("Your complaint was resolved."))

    def test_several_updates_lead_with_the_first(self):
        self.assertEqual(
            personal_summary(["First.", "Second."]), Summary("First.", "You have 1 other update.")
        )
        self.assertEqual(
            personal_summary(["First.", "Second.", "Third."]), Summary("First.", "You have 2 other updates.")
        )

    def test_blank_entries_are_ignored(self):
        self.assertEqual(personal_summary(["", None]), Summary(NOTHING_TO_SHOW))


class GreetingTests(SimpleTestCase):
    def test_time_of_day(self):
        tz = timezone.get_current_timezone()
        for hour, expected in [(0, "Good morning"), (11, "Good morning"), (12, "Good afternoon"),
                               (16, "Good afternoon"), (17, "Good evening"), (23, "Good evening")]:
            with self.subTest(hour=hour):
                self.assertEqual(greeting(datetime(2026, 11, 16, hour, 30, tzinfo=tz)), expected)

    def test_first_name(self):
        class Person:
            def __init__(self, full_name):
                self.full_name = full_name

        self.assertEqual(first_name(Person("  Ali Khan ")), "Ali")
        self.assertEqual(first_name(Person("")), "")


class StaticAssetTests(SimpleTestCase):
    def test_self_hosted_assets_are_findable(self):
        for path in [
            "css/app.css",
            "css/admin-forest.css",
            "fonts/Inter-latin-variable.woff2",
            "vendor/bootstrap-5.3.3/bootstrap.min.css",
            "vendor/bootstrap-5.3.3/bootstrap.bundle.min.js",
        ]:
            with self.subTest(path=path):
                self.assertIsNotNone(finders.find(path))
        # Polish v2: Inter only. The Newsreader files are gone.
        self.assertIsNone(finders.find("fonts/Newsreader-latin-variable.woff2"))


class StudentHomeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.academics = make_academics()
        cls.student = make_student(academics=cls.academics, full_name="Ali Khan")

    def setUp(self):
        self.client.force_login(self.student)
        self.response = self.client.get(reverse("student_home"))
        self.html = self.response.content.decode()

    def test_uses_student_template_and_app_layout(self):
        self.assertTemplateUsed(self.response, "accounts/student_home.html")
        self.assertTemplateUsed(self.response, "layouts/app.html")

    def test_exact_cohort_and_greeting(self):
        self.assertContains(self.response, "Fall 2024 · Semester 4 · Section A")
        self.assertContains(self.response, ", Ali<")

    def test_zero_state_summary(self):
        self.assertContains(self.response, NOTHING_TO_SHOW)
        self.assertContains(self.response, "No updates yet")
        self.assertContains(self.response, "No open issues")

    def test_hero_actions_replace_quick_access(self):
        # Polish v2 "Student/CR home": the hero's actions replace the Quick actions card.
        hero = hero_card(self.html)
        self.assertEqual(re.findall(r'<a [^>]*href="([^"]+)"', hero),
                         [reverse("student_complaint_new"), reverse("student_voice"), reverse("student_meeting_request")])
        for label in ("New complaint", "Student Voice", "Request meeting"):
            self.assertIn(label, hero)
        self.assertNotIn('class="sa-quick"', self.html)
        for label in UNBUILT_WORDING:
            self.assertNotIn(label, hero)

    def test_bottom_navigation_lists_only_built_destinations(self):
        bottom = section(self.html, '<nav class="sa-bottomnav"')
        self.assertEqual(re.findall(r'<a href="([^"]+)"', bottom),
                         [reverse("student_home"), reverse("student_complaints"), reverse("student_voice"), reverse("student_meetings")])
        self.assertIn("Voice", bottom)
        for label in ("More", *UNBUILT_WORDING):
            self.assertNotIn(label, bottom)

    def test_active_navigation_is_marked_current(self):
        self.assertRegex(self.html, r'<a class="sa-nav-link" href="/[^"]*"[^>]*aria-current="page">.*Home</span></a>')
        self.assertEqual(self.html.count('aria-current="page"'), 3)  # sidebar, phone drawer, bottom navigation

    def test_unbuilt_destinations_are_not_rendered(self):
        for text in UNBUILT_WORDING:
            self.assertNotIn(text, self.html)
        self.assertRegex(self.html, r'<a class="sa-nav-link" href="{}"[^>]*>.*Complaints</span></a>'.format(re.escape(reverse("student_complaints"))))

    def test_phone_drawer_and_no_other_students(self):
        self.assertIn('id="sa-drawer"', self.html)
        other = make_student("87654321@student.uol.edu.pk", academics=self.academics, full_name="Zara Other")
        self.assertNotContains(self.client.get(reverse("student_home")), other.full_name)

    def test_sign_out_is_a_post_form(self):
        self.assertRegex(self.html, r'<form method="post" action="{}"'.format(re.escape(reverse("account_logout"))))


class AdvisorHomeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.academics = make_academics()
        cls.advisor = make_advisor(cohorts=[cohort(cls.academics), cohort(cls.academics, section="other_section")])
        cls.unassigned = make_advisor("advisor2@se.uol.edu.pk")

    def test_sidebar_and_assigned_cohorts(self):
        self.client.force_login(self.advisor)
        response = self.client.get(reverse("advisor_home"))
        html = response.content.decode()

        self.assertTemplateUsed(response, "accounts/advisor_home.html")
        self.assertIn('<aside class="sa-sidebar"', html)
        self.assertNotIn('sa-rail-link', html)  # the old fixed advisor rail is gone
        self.assertNotIn('class="sa-bottomnav"', html)
        self.assertIn('id="sa-drawer"', html)
        hero = hero_card(html)  # the advisor's cohorts are hero chips
        self.assertEqual(hero.count('class="sa-cohort"'), 2)
        self.assertContains(response, "Semester 4 · Section A")
        self.assertContains(response, "Semester 4 · Section B")
        self.assertRegex(html, r'class="sa-nav-link" href="{}"[^>]*aria-current="page"'.format(reverse("advisor_home")))

    def test_sidebar_shows_only_built_destinations(self):
        self.client.force_login(self.advisor)
        html = self.client.get(reverse("advisor_home")).content.decode()
        sidebar = html[html.index('<aside class="sa-sidebar"'):html.index("</aside>")]
        self.assertEqual(re.findall(r'class="sa-nav-link" href="[^"]+" data-tip="([^"]+)"', sidebar), ["Overview", "Complaints", "Section issues", "Student Voice", "Meetings", "CR/GR"])
        for text in ("Statistics", *UNBUILT_WORDING):
            self.assertNotIn(text, html)

    def test_no_assignments(self):
        self.client.force_login(self.unassigned)
        self.assertContains(self.client.get(reverse("advisor_home")), "No classes assigned yet.")


class SuperAdminHomeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = make_super_admin()

    def setUp(self):
        self.client.force_login(self.admin)
        self.response = self.client.get(reverse("super_admin_home"))
        self.html = self.response.content.decode()

    def test_grouped_sidebar_without_statistics(self):
        self.assertTemplateUsed(self.response, "accounts/super_admin_home.html")
        sidebar = self.html[self.html.index('<aside class="sa-sidebar"'):self.html.index("</aside>")]
        for heading in ("Oversight", "People", "Configuration"):
            self.assertIn(heading, sidebar)
        self.assertNotIn("Statistics", self.html)  # DEC-306

    def test_sidebar_hides_unbuilt_destinations(self):
        sidebar = self.html[self.html.index('<aside class="sa-sidebar"'):self.html.index("</aside>")]
        labels = re.findall(r'<a class="sa-nav-link" href="[^"]+"[^>]*>.*?</svg><span class="sa-nav-text">([^<]+)</span></a>', sidebar)
        self.assertEqual(labels, ["Overview", "Complaints", "Section issues", "Student Voice", "Meetings", "Students", "Staff",
                                  "CR/GR", "Academic Structure", "Academic Terms", "Complaint Categories",
                                  "Departments"])
        for text in ("Calendar", *UNBUILT_WORDING):
            self.assertNotIn(text, self.html)

    def test_manage_links_reach_portal_pages(self):
        for name in ("super_admin_students", "super_admin_staff", "super_admin_structure", "super_admin_terms"):
            self.assertIn(reverse(name), self.html)
        # Each linked page actually opens for the Super Admin.
        sidebar = self.html[self.html.index('<aside class="sa-sidebar"'):self.html.index("</aside>")]
        for url in re.findall(r'class="sa-nav-link" href="([^"]+)"', sidebar):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url.replace("&amp;", "&")).status_code, 200)

    def test_empty_overview_has_no_invented_figures(self):
        # No current academic term: the Stage 4b setup state, never all-time figures (DEC-316).
        self.assertContains(self.response, "Set the current academic term.")
        self.assertContains(self.response, reverse("super_admin_terms"))
        self.assertNotContains(self.response, 'class="sa-stat ')
        self.assertNotContains(self.response, "<svg viewBox")


class AuthLayoutTests(TestCase):
    @override_settings(SOCIALACCOUNT_PROVIDERS={"google": {"SCOPE": ["openid", "email", "profile"]}})  # no client set up
    def test_login_uses_auth_layout(self):
        response = self.client.get(reverse("account_login"))
        self.assertTemplateUsed(response, "layouts/auth.html")
        self.assertContains(response, "not configured")

    def test_registration_page_shows_sap_id_and_marks_errors(self):
        academics = make_academics()
        self.client.force_login(make_student(full_name=""))
        response = self.client.get(reverse("student_register"))
        self.assertTemplateUsed(response, "layouts/auth.html")
        self.assertContains(response, "12345678")

        response = self.client.post(reverse("student_register"), {"full_name": "", "batch": academics["batch"].pk})
        self.assertContains(response, 'aria-invalid="true"')
        self.assertContains(response, 'aria-describedby="id_full_name-error"')
        self.assertContains(response, 'id="id_full_name-error"')
        self.assertContains(response, 'id="id_semester-error"')

    def test_valid_form_has_no_error_attributes(self):
        form = StudentRegistrationForm()
        self.assertNotIn("aria-invalid", str(form["full_name"]))


class RoleNavigationScopeTests(TestCase):
    """Each role's shell lists only its own destinations. Views still enforce access (test_permissions)."""

    @classmethod
    def setUpTestData(cls):
        cls.academics = make_academics()
        cls.student = make_student(academics=cls.academics)
        cls.advisor = make_advisor(cohorts=[cohort(cls.academics)])
        cls.admin = make_super_admin()

    def page(self, user, url_name):
        self.client.force_login(user)
        return self.client.get(reverse(url_name)).content.decode()

    def test_student_shell_has_no_staff_destinations(self):
        html = self.page(self.student, "student_home")
        self.assertNotIn("/admin/", html)
        for label in ("Collective Issues", "Representatives", "Statistics", "Batch Advisors", "CR/GR Management"):
            self.assertNotIn(label, html)
        # DEC-353 renamed the staff items to "Section issues" and "CR/GR": check their links too.
        for name in ("advisor_issues", "advisor_representatives", "super_admin_issues", "super_admin_representatives"):
            self.assertNotIn(f'href="{reverse(name)}"', html)

    def test_advisor_shell_has_no_super_admin_destinations(self):
        html = self.page(self.advisor, "advisor_home")
        self.assertNotIn("/admin/", html)
        for label in ("Oversight", "Configuration", "Batch Advisors", "CR/GR Management", "Complaint Categories"):
            self.assertNotIn(label, html)
        for name in ("super_admin_issues", "super_admin_representatives"):
            self.assertNotIn(f'href="{reverse(name)}"', html)

    def test_hidden_navigation_is_not_the_only_barrier(self):
        self.client.force_login(self.student)
        for name in ("advisor_home", "super_admin_home"):
            self.assertNotEqual(self.client.get(reverse(name)).status_code, 200)
        self.assertNotEqual(self.client.get(reverse("admin:index")).status_code, 200)
        self.client.force_login(self.advisor)
        self.assertNotEqual(self.client.get(reverse("super_admin_home")).status_code, 200)
        self.assertNotEqual(self.client.get(reverse("admin:index")).status_code, 200)

    def test_anonymous_visitors_get_no_shell(self):
        for name in ("student_home", "advisor_home", "super_admin_home", "student_register"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response["Location"].startswith(reverse("account_login")))

    def test_navigation_is_a_landmark_and_icons_are_decorative(self):
        for user, name in ((self.student, "student_home"), (self.advisor, "advisor_home"), (self.admin, "super_admin_home")):
            with self.subTest(page=name):
                html = self.page(user, name)
                self.assertIn('<nav aria-label="Main navigation">', html)
                svgs = re.findall(r"<svg class=\"sa-i\"[^>]*>", html)
                self.assertTrue(svgs)
                self.assertTrue(all('aria-hidden="true"' in tag for tag in svgs), svgs)


class SignInFlowPageTests(TestCase):
    """django-allauth pages a user can reach use the portal layout, not allauth's default."""

    def assert_portal_page(self, response, text):
        self.assertTemplateUsed(response, "layouts/auth.html")
        self.assertContains(response, text, status_code=response.status_code)
        self.assertNotContains(response, "Menu:", status_code=response.status_code)

    def test_login_cancelled(self):
        self.assert_portal_page(self.client.get(reverse("socialaccount_login_cancelled")), "Sign-in didn't finish")

    def test_login_error(self):
        response = self.client.get(reverse("socialaccount_login_error"))
        self.assertEqual(response.status_code, 401)
        self.assert_portal_page(response, "Google didn't finish signing you in. Try again.")

    def test_account_inactive(self):
        self.assert_portal_page(self.client.get(reverse("account_inactive")), "This account is inactive")

    def test_sign_out_confirmation_posts_and_shows_message(self):
        self.client.force_login(make_super_admin())
        response = self.client.get(reverse("account_logout"))
        self.assert_portal_page(response, "Sign out?")
        self.assertContains(response, 'name="csrfmiddlewaretoken"')

        response = self.client.post(reverse("account_logout"), follow=True)
        self.assertRedirects(response, reverse("account_login"))
        self.assertContains(response, 'class="sa-toast sa-tone--resolved"')
        self.assertContains(response, "You’ve signed out")

    def test_other_allauth_pages_fall_back_to_the_portal_layout(self):
        from django.template import engines
        from django.test import RequestFactory
        from django.contrib.auth.models import AnonymousUser

        request = RequestFactory().get("/")
        request.user = AnonymousUser()
        page = engines["django"].from_string(
            '{% extends "account/base_entrance.html" %}{% block head_title %}Example{% endblock %}'
            "{% block content %}<p>Example body</p>{% endblock %}"
        ).render({}, request)
        self.assertIn("<title>Example · UOL Student Affairs</title>", page)
        self.assertIn('class="sa-auth-card"', page)
        self.assertIn("<p>Example body</p>", page)
        self.assertNotIn("Menu:", page)


class LandingPageTests(TestCase):
    """The public home page at "/" (signed-out visitors only, DEC-347)."""

    def test_signed_out_visitors_see_the_landing_page(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/landing.html")
        self.assertTemplateUsed(response, "layouts/public.html")
        html = response.content.decode()
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html))
        self.assertIn("Raise a concern. Follow it through to resolved.", text)  # "resolved." is marked (DEC-361)
        for text in ("How it works", "Submit", "Track",
                     "Resolved", "Complaints", "Student Voice", "Meetings", "Section issues", "Who it's for",
                     "Privacy", "About", FOOTER, "Students: use your @student.uol.edu.pk email."):
            self.assertContains(response, text)
        html = response.content.decode()
        self.assertEqual(len(re.findall(r"<h1\b", html)), 1)  # one h1
        self.assertNotIn('<aside class="sa-sidebar"', html)

    def test_sections_are_reachable_from_the_top_nav(self):
        html = self.client.get(reverse("home")).content.decode()
        for anchor in ("how", "features", "about"):
            with self.subTest(section=anchor):
                self.assertIn(f'id="{anchor}"', html)
                self.assertIn(f'href="#{anchor}"', html)
        # "Sign in" opens the secondary sign-in page and is outside the phone menu, so it stays visible.
        nav = html[html.index('<header class="sa-pnav">'):html.index("</header>")]
        menu = nav[nav.index("<details"):nav.index("</details>")]
        self.assertIn(f'href="{reverse("account_login")}"', nav)
        self.assertNotIn(reverse("account_login"), menu)

    def test_disclaimer_is_the_only_official_wording(self):
        """It says "not an official UOL system", and never "official system" in any other phrasing."""
        html = self.client.get(reverse("home")).content.decode()
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))
        self.assertIn("It is not an official UOL system.", text)
        self.assertIn("An independent BS Software Engineering student project at the University of Lahore.", text)
        for match in re.finditer(r"official", text, re.IGNORECASE):
            self.assertEqual(text[match.start() - 7:match.end() + 11], "not an official UOL system", text[match.start() - 40:match.end() + 40])
        for phrase in ("approved by", "endorsed", "official portal", "university system"):
            self.assertNotIn(phrase, text.lower())

    def test_the_page_never_says_anonymous(self):
        """DEC-324 promises supporters are never shown, not that support is anonymous: the database
        records who supported. So the page states the count and never says "anonymous" anywhere,
        in text or in markup."""
        html = self.client.get(reverse("home")).content.decode()
        self.assertNotRegex(html, re.compile(r"anonym", re.IGNORECASE))
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))
        self.assertIn("Section-issue support shows a count; supporters are never named", text)

    def test_motion_has_a_resting_state_and_works_without_javascript(self):
        html = self.client.get(reverse("home")).content.decode()
        # The phone menu is a native <details>; the FAQ answers too.
        self.assertIn('<details class="sa-pnav-menu"', html)
        self.assertGreaterEqual(html.count("<details>"), 3)
        # The hero's picture is a slideshow of the four campus scenes (DEC-366); without JavaScript the
        # first stays and the controls are hidden. The How it works track is decorative.
        self.assertIn('data-slider role="group" aria-roledescription="slideshow"', html)
        self.assertIn('<div class="sa-slide is-active" data-slide', html)
        for scene in ("climbing-wall", "campus-curved", "campus", "campus-blocks"):
            self.assertIn(f'<svg data-doodle="{scene}" class="sa-art sa-art--slide"', html)
        self.assertEqual(html.count('class="sa-slide is-active"'), 1)
        self.assertIn('data-slider-pause aria-pressed="false" aria-label="Pause slideshow"', html)
        self.assertEqual(html.count("data-slide-to="), 4)
        self.assertIn('<div class="sa-hw-track" aria-hidden="true">', html)
        # How it works: no plane; a document, a clock and a check; it plays once, from JavaScript.
        self.assertNotIn("sa-hw-plane", html)
        self.assertIn('<div class="sa-hw" data-hw>', html)
        for icon in ("#i-file", "#i-clock", "#i-check"):
            self.assertIn(f'<span class="sa-hw-node" aria-hidden="true"><svg class="sa-i" aria-hidden="true" focusable="false"><use href="{icon}"/>', html)

    def test_footer_has_the_university_contact_and_the_repository(self):
        # DEC-366 (teacher feedback, 13 Dec): the university's own contact details, as published on uol.edu.pk.
        html = self.client.get(reverse("home")).content.decode()
        self.assertIn('href="https://github.com/azeemworks925-eng/uol-student-affairs"', html)
        self.assertIn("1-Km Defence Road, Near Bhuptian Chowk, Lahore, Pakistan 54792", html)
        self.assertIn('href="tel:+9242111865865"', html)
        self.assertIn('href="mailto:info@uol.edu.pk"', html)
        self.assertIn('href="https://uol.edu.pk/"', html)
        # Section links point at the home page, so they work from the sign-in and error pages too.
        self.assertIn('href="/#how"', html)

    def test_cards_carry_their_module_pictures(self):
        html = self.client.get(reverse("home")).content.decode()
        for name in ("banner-complaints", "banner-voice", "banner-meetings", "banner-issues",
                     "banner-students", "banner-crgr", "banner-staff", "banner-departments"):
            self.assertIn(f'<svg data-doodle="{name}" class="sa-art sa-art--card"', html)

    @override_settings(SOCIALACCOUNT_PROVIDERS=GOOGLE_PROVIDERS)
    def test_sign_in_is_one_csrf_protected_post(self):
        client = self.client_class(enforce_csrf_checks=True)
        html = client.get(reverse("home")).content.decode()
        forms = re.findall(r'<form method="post" action="([^"]+)" class="sa-signin-form">(.*?)</form>', html, re.S)
        self.assertEqual(len(forms), 1)
        action, body = forms[0]
        self.assertEqual(action, reverse("google_login"))
        self.assertIn('name="csrfmiddlewaretoken"', body)
        self.assertIn("Sign in with Google", body)
        self.assertIn('class="sa-gbtn"', body)  # Google's button branding
        self.assertNotRegex(html, r'<a [^>]*href="{}'.format(re.escape(reverse("google_login"))))

    def test_signed_in_users_still_go_to_their_role_home(self):
        academics = make_academics()
        for user, page in ((make_student(academics=academics), "student_home"),
                           (make_advisor(), "advisor_home"), (make_super_admin(), "super_admin_home")):
            with self.subTest(role=user.role):
                self.client.force_login(user)
                self.assertRedirects(self.client.get(reverse("home")), reverse(page), fetch_redirect_response=False)


class PublicAuthPageTests(TestCase):
    """The split sign-in page and the compact auth card share the public header, footer and Home link."""

    def assert_public_page(self, response):
        self.assertTemplateUsed(response, "layouts/public.html")
        self.assertContains(response, FOOTER, status_code=response.status_code)
        self.assertContains(response, f'<a class="sa-wordmark" href="{reverse("home")}">', status_code=response.status_code)

    def test_sign_in_page_is_the_split_screen(self):
        response = self.client.get(reverse("account_login"))
        self.assert_public_page(response)
        # DEC-362: the app-style scene card, a plain white card, wording that fits first-timers too, and
        # the same pitch as the public home page (QA_REPORT #9, #10).
        for text in ("Sign in", "Use your UOL Google account. First time? Students register right after signing in.",
                     "Students: use your @student.uol.edu.pk email.", HOME_LINK,
                     'class="sa-split sa-split--app"', 'class="sa-signin-card"', '<div class="sa-scene">', '<div class="sa-campus">'):
            self.assertContains(response, text)
        html = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", response.content.decode()))
        self.assertIn("Raise a concern. Follow it through to resolved.", html)
        self.assertNotContains(response, "Welcome back")
        self.assertNotContains(response, "Raise it. Track it.")
        self.assertNotContains(response, 'class="sa-auth-card')

    def test_refusal_pages_offer_a_way_back(self):
        for url_name, status in (("account_inactive", 200), ("socialaccount_login_cancelled", 200),
                                 ("socialaccount_login_error", 401)):
            with self.subTest(page=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, status)
                self.assert_public_page(response)
                self.assertContains(response, 'class="sa-auth-card"', status_code=status)
                self.assertNotContains(response, "data-doodle", status_code=status)  # no doodle in the set (DEC-354)
                self.assertContains(response, HOME_LINK, status_code=status)
                self.assertContains(response, f'href="{reverse("account_login")}"', status_code=status)

    def test_sign_in_denied_page(self):
        from django.template.loader import render_to_string
        from django.test import RequestFactory

        request = RequestFactory().get("/")
        request.user = make_student()
        page = render_to_string("accounts/sign_in_denied.html",
                                {"reason": "Use your UOL Google account.", "email": "someone@gmail.com"}, request)
        self.assertIn("That account can't sign in", page)
        self.assertIn('<p class="sa-auth-chip">', page)
        self.assertIn("someone@gmail.com", page)
        self.assertIn("Use your UOL Google account.", page)
        self.assertNotIn("data-doodle", page)  # no doodle in the set (DEC-354): the card closes up
        self.assertIn(HOME_LINK, page)
        self.assertIn(FOOTER, page)


class NavigationDataTests(TestCase):
    """Unbuilt destinations stay in the navigation data and appear as soon as their url_name is set."""

    def test_unbuilt_items_stay_in_the_data(self):
        unbuilt = {role: [item.label for _, items in groups for item in items if not item.url_name]
                   for role, groups in navigation.NAVIGATION.items()}
        self.assertEqual(unbuilt[User.Role.STUDENT], [])
        self.assertEqual(unbuilt[User.Role.BATCH_ADVISOR], ["Statistics"])
        self.assertEqual(unbuilt[User.Role.SUPER_ADMIN], [])

    def test_an_item_reappears_when_its_url_name_is_set(self):
        heading, items = navigation.NAVIGATION[User.Role.STUDENT][0]
        # "student_complaints" stands in for the Meetings page once it exists.
        built = [navigation.NavItem(i.label, i.icon, "student_complaints") if i.label == "Meetings" else i for i in items]
        self.client.force_login(make_student(academics=make_academics()))
        with mock.patch.dict(navigation.NAVIGATION, {User.Role.STUDENT: [(heading, built)]}):
            html = self.client.get(reverse("student_home")).content.decode()
        self.assertIn("Meetings", html)

    def test_groups_with_nothing_built_are_left_out(self):
        groups = [("Later", [navigation.NavItem("Collective Issues", "hand")]), *navigation.NAVIGATION[User.Role.SUPER_ADMIN]]
        self.client.force_login(make_super_admin())
        with mock.patch.dict(navigation.NAVIGATION, {User.Role.SUPER_ADMIN: groups}):
            html = self.client.get(reverse("super_admin_home")).content.decode()
        self.assertNotIn("Later", html)
        self.assertIn("Oversight", html)


class AdminForestStyleTests(TestCase):
    """The Django admin wears the portal's wordmark and Forest styles; its behaviour is unchanged."""

    def setUp(self):
        self.client.force_login(make_super_admin())

    def test_admin_pages_have_wordmark_back_link_and_forest_css(self):
        for url in (reverse("admin:index"), reverse("admin:accounts_studentprofile_changelist"),
                    reverse("admin:app_list", kwargs={"app_label": "academics"}),
                    reverse("admin:academics_academicterm_changelist")):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, "admin/base_site.html")
                self.assertContains(response, 'class="sa-admin-wordmark"')
                self.assertContains(response, f'<a class="sa-admin-back" href="{reverse("home")}">Back to portal</a>')
                self.assertContains(response, "css/admin-forest.css")
                self.assertContains(response, f'action="{reverse("admin:logout")}"')
                self.assertNotContains(response, "Django administration")
