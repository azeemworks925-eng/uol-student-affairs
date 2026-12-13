"""Polish v2 P2a: one definition per home stat, redundant columns hidden, and page names that
match the sidebar (docs/POLISH_V2.md "Global rules", "List pages", "Detail pages")."""

import re
from unittest import mock

from django.test import TestCase
from django.urls import reverse

from accounts.presentation import cohort_key, varies
from complaints import services as complaint_services
from complaints.models import Complaint
from complaints.tests.helpers import make_categories, submit
from complaints.tests.test_analytics import make_term

from .helpers import cohort, make_academics, make_advisor, make_student, make_super_admin

Status = Complaint.Status


def stat_values(response):
    return {s["label"]: s["value"] for s in response.context["dashboard"]["stats"]}


class PagesTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = make_academics()
        cls.categories = make_categories()
        cls.home = cohort(cls.a)
        cls.other = cohort(cls.a, section="other_section")
        cls.student = make_student(academics=cls.a, full_name="Ali Khan")
        cls.classmate = make_student("87654321@student.uol.edu.pk", academics=cls.a, cohort=cls.other, full_name="Zara Ahmed")
        cls.advisor = make_advisor(cohorts=[cls.home, cls.other], full_name="Dr. Ayesha Rahman")
        cls.single = make_advisor("single@se.uol.edu.pk", cohorts=[cls.home], full_name="Mr. Bilal Shah")
        cls.admin = make_super_admin()
        cls.term = make_term()
        cls.mine = submit(cls.student, cls.categories["academic"], title="My complaint")
        cls.theirs = submit(cls.classmate, cls.categories["other"], title="Classmate complaint")
        complaint_services.change_status(cls.advisor, cls.theirs, Status.RESOLVED, "Done.")

    def get(self, user, name, *args, **params):
        self.client.force_login(user)
        return self.client.get(reverse(name, args=args), params)


class OneDefinitionTests(PagesTestCase):
    """Same stat, same definition: "Open complaints" comes from one function on every home."""

    def test_every_home_counts_open_complaints_with_the_shared_function(self):
        homes = ((self.student, "student_home"), (self.advisor, "advisor_home"), (self.admin, "super_admin_home"))
        with mock.patch("accounts.dashboards.open_complaints", return_value=99) as shared:
            for user, name in homes:
                with self.subTest(home=name):
                    self.assertEqual(stat_values(self.get(user, name))["Open complaints"], 99)
        self.assertEqual(shared.call_count, 3)

    def test_the_real_counts_stay_scoped(self):
        self.assertEqual(stat_values(self.get(self.student, "student_home"))["Open complaints"], 1)
        self.assertEqual(stat_values(self.get(self.advisor, "advisor_home"))["Open complaints"], 1)
        self.assertEqual(stat_values(self.get(self.single, "advisor_home"))["Open complaints"], 1)
        self.assertEqual(stat_values(self.get(self.admin, "super_admin_home"))["Open complaints"], 1)


class RedundantColumnTests(PagesTestCase):
    def rows(self, response):
        html = response.content.decode()
        start = html.index('<ul class="sa-rows')
        return html[start:html.index("</ul>", start)]

    def test_varies(self):
        self.assertFalse(varies([self.mine], cohort_key))
        self.assertTrue(varies([self.mine, self.theirs], cohort_key))
        self.assertFalse(varies([], cohort_key))

    def test_the_cohort_shows_only_when_rows_differ(self):
        both = self.rows(self.get(self.advisor, "advisor_complaints", status="all"))
        self.assertIn("A · S4", both)
        self.assertIn("B · S4", both)
        one = self.rows(self.get(self.single, "advisor_complaints"))
        self.assertIn(self.mine.reference, one)
        self.assertNotIn("A · S4", one)

    def test_students_have_no_student_column(self):
        rows = self.rows(self.get(self.student, "student_complaints"))
        self.assertIn("sa-rows--no-person", rows)
        self.assertNotIn("Ali Khan", rows)


class NamingTests(PagesTestCase):
    """Each page title matches the current sidebar label; detail breadcrumbs start with it too."""

    LISTS = (
        ("student", "student_complaints", "Complaints"),
        ("student", "student_voice", "Student Voice"),
        ("student", "student_meetings", "Meetings"),
        ("advisor", "advisor_complaints", "Complaints"),
        ("advisor", "advisor_issues", "Section issues"),
        ("advisor", "advisor_voice", "Student Voice"),
        ("advisor", "advisor_meetings", "Meetings"),
        ("admin", "super_admin_complaints", "Complaints"),
        ("admin", "super_admin_issues", "Section issues"),
        ("admin", "super_admin_voice", "Student Voice"),
        ("admin", "super_admin_meetings", "Meetings"),
    )

    def test_page_titles_match_the_sidebar(self):
        for role, name, label in self.LISTS:
            with self.subTest(page=name):
                response = self.get(getattr(self, role), name)
                current = [item["label"] for item in response.context["sa_nav_items"] if item["current"]]
                self.assertEqual(current, [label])
                self.assertContains(response, f'<h1 class="sa-page-title">{label}</h1>', html=True)
                self.assertContains(response, f"<title>{label} · UOL Student Affairs</title>", html=True)

    def test_my_submissions_is_gone(self):
        for name in ("student_home", "student_complaints"):
            self.assertNotContains(self.get(self.student, name), "My submissions")
            self.assertNotContains(self.get(self.student, name), "My Submissions")

    def test_complaint_breadcrumbs_start_with_the_sidebar_label(self):
        pages = ((self.student, "student_complaint_detail"), (self.advisor, "advisor_complaint_detail"),
                 (self.admin, "super_admin_complaint_detail"))
        for user, name in pages:
            with self.subTest(page=name):
                html = self.get(user, name, self.mine.reference).content.decode()
                crumbs = html[html.index('<nav class="sa-crumbs"'):html.index("</nav>", html.index('<nav class="sa-crumbs"'))]
                self.assertEqual(re.findall(r"<a [^>]*>([^<]+)</a>", crumbs)[-1], "Complaints")
