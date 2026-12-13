"""Visual and phone fixes (DEC-364): the staff complaint page without the Locked pill, the Super
Admin's header action, the weekly chart's straight lines and headroom, category bars that match
their share, the empty Week view, the favicon, and the layout comment that once showed as text.

The phone layout, contrast and tap-target rules are CSS; they were checked in a browser at 1366
and 390 wide (docs/DEVELOPMENT_LOG.md). Only their presence in app.css is tested here."""

import re
from datetime import timedelta

from django.conf import settings
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.dashboards import bar_rows, line_chart
from accounts.tests.helpers import cohort, make_academics, make_advisor, make_student, make_super_admin
from complaints.tests.helpers import make_categories, submit
from meetings.presentation import iso_week

LOCKED = '<use href="#i-lock"/></svg>Locked</span>'


class LockedPillTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        academics = make_academics()
        categories = make_categories()
        cls.student = make_student(academics=academics)
        cls.advisor = make_advisor(cohorts=[cohort(academics)])
        cls.admin = make_super_admin()
        cls.complaint = submit(cls.student, categories["academic"])

    def test_staff_complaint_pages_have_no_locked_pill(self):
        for user, name in ((self.advisor, "advisor_complaint_detail"), (self.admin, "super_admin_complaint_detail")):
            with self.subTest(page=name):
                self.client.force_login(user)
                response = self.client.get(reverse(name, args=[self.complaint.reference]))
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, LOCKED)

    def test_the_student_keeps_the_locked_pill(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse("student_complaint_detail", args=[self.complaint.reference]))
        self.assertContains(response, LOCKED)


class SuperAdminHeaderTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = make_super_admin()

    def test_add_batch_advisor_appears_once_and_only_on_the_staff_page(self):
        self.client.force_login(self.admin)
        staff = self.client.get(reverse("super_admin_staff")).content.decode()
        # One button opens the dialog (the dialog's own submit button is the other "Add Batch Advisor").
        self.assertEqual(len(re.findall(r"<button[^>]*data-dialog-open[^>]*>.*?Add Batch Advisor</button>", staff)), 1)
        self.assertNotIn("data-create-action", staff)
        for name in ("super_admin_home", "super_admin_students", "super_admin_complaints"):
            with self.subTest(page=name):
                html = self.client.get(reverse(name)).content.decode()
                self.assertNotIn("Add Batch Advisor", html)
                self.assertNotIn("data-create-action", html)
                self.assertNotIn('class="sa-pop sa-new"', html)

    def test_new_1_still_opens_the_add_dialog(self):
        self.client.force_login(self.admin)
        self.assertTrue(self.client.get(reverse("super_admin_staff"), {"new": "1"}).context["open_add"])


class ChartTests(SimpleTestCase):
    def test_straight_segments_between_weeks(self):
        chart = line_chart(["a", "b", "c", "d"], [1, 5, 2, 0])
        self.assertNotIn("C", chart["path"])
        self.assertNotIn("C", chart["area"])
        self.assertTrue(chart["area"].startswith(chart["path"] + " L"))

    def test_the_peak_has_at_least_15_percent_headroom(self):
        for peak in range(1, 400):
            with self.subTest(peak=peak):
                chart = line_chart(["a", "b"], [0, peak])
                top = chart["y_ticks"][0]
                self.assertGreaterEqual(top, peak * 1.15)
                self.assertEqual(top % 2, 0)
                self.assertEqual(chart["y_ticks"], [top, top // 2, 0])
        self.assertEqual(line_chart(["a", "b"], [0, 10])["y_ticks"][0], 12)

    def test_bars_match_their_share_of_the_total(self):
        rows = bar_rows([{"value": 5}, {"value": 4}, {"value": 3}, {"value": 3}], total=15)
        self.assertEqual([r["width"] for r in rows], ["33.33", "26.67", "20", "20"])
        self.assertEqual(bar_rows([{"value": 0}], total=0)[0]["width"], "0")


class EmptyWeekTests(TestCase):
    def test_an_empty_week_shows_only_the_empty_state(self):
        academics = make_academics()
        student = make_student(academics=academics)
        today = timezone.localdate()
        self.client.force_login(student)
        response = self.client.get(reverse("student_meetings_week"), {"week": iso_week(today + timedelta(days=70))})
        self.assertContains(response, "No meetings this week")
        self.assertNotContains(response, 'class="sa-week"')
        self.assertNotContains(response, "sa-week-tabs")
        self.assertContains(response, 'data-meeting-views="week"')  # the calendar bar stays


class FaviconAndShellTests(TestCase):
    def test_every_page_links_the_favicon(self):
        self.assertContains(self.client.get("/"), 'rel="icon"')  # the public home
        self.client.force_login(make_super_admin())
        self.assertContains(self.client.get(reverse("super_admin_home")), 'rel="icon"')
        self.assertIn('rel="icon"', (settings.BASE_DIR / "templates" / "500.html").read_text(encoding="utf-8"))

    def test_favicon_ico_redirects_to_the_uol_mark(self):
        response = self.client.get("/favicon.ico")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].endswith("img/favicon.svg"))
        self.assertTrue((settings.BASE_DIR / "static" / "img" / "favicon.svg").is_file())

    def test_no_template_comment_shows_as_text(self):
        self.client.force_login(make_super_admin())
        html = self.client.get(reverse("super_admin_home")).content.decode()
        self.assertNotIn("{#", html)
        self.assertNotIn("#}", html)


class StylesheetTests(SimpleTestCase):
    css = (settings.BASE_DIR / "static" / "css" / "app.css").read_text(encoding="utf-8")

    def test_muted_text_token_reaches_aa_on_grey(self):
        self.assertIn("--text-3: #5E6D66;", self.css)
        self.assertNotIn("#6B7A73", self.css)

    def test_phone_rules_are_present(self):
        for rule in (".sa-stat-row .sa-stat-icon, .sa-stat-row .sa-stat-context { display: none; }",
                     ".sa-listbar { flex-wrap: nowrap; }",
                     ".sa-pill--remove, .sa-pill--reset, .sa-cal-status .sa-pill { height: 44px;",
                     ".sa-copy::after { content: \"\"; position: absolute; inset: -8px; }",
                     "color: var(--t-ink); } /* the tile's own ink"):
            with self.subTest(rule=rule):
                self.assertIn(rule, self.css)
