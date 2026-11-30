"""Polish v2 P2b pages: People (stat tabs, cards, Staff pills, profile history timeline), CR/GR
management (filter pills without selects, short titles, Swap kept) and Configuration (term
progress)."""

import re
from datetime import date

from django.test import TestCase
from django.urls import reverse

from academics.models import AcademicTerm
from academics.term_views import term_progress
from accounts import representation as rep
from accounts.representation import Cohort

from .helpers import cohort, make_academics, make_advisor, make_student, make_super_admin


class P2bPagesTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = make_academics()
        cls.home = cohort(cls.a)
        cls.ali = make_student(academics=cls.a, full_name="Ali Khan")
        cls.sara = make_student("87654321@student.uol.edu.pk", academics=cls.a, full_name="Sara Noor")
        cls.away = make_student("10000005@student.uol.edu.pk", academics=cls.a, cohort=cohort(cls.a, section="other_section"),
                                full_name="Omar Away")
        cls.advisor = make_advisor(cohorts=[cls.home], full_name="Dr. Ayesha Rahman")
        cls.admin = make_super_admin()
        rep.appoint_representatives(cls.admin, Cohort(*(e.pk for e in cls.home)), cr=cls.ali, gr=cls.sara)

    def setUp(self):
        self.client.force_login(self.admin)


class StudentsPageTests(P2bPagesTestCase):
    def test_stat_cards_filter_by_status_and_count_within_the_other_filters(self):
        response = self.client.get(reverse("super_admin_students"), {"section": str(self.a["section"].pk)})
        values = {s["label"]: s["value"] for s in response.context["stats"]}
        self.assertEqual(values["Total"], 2)  # the section filter applies to the stat cards
        self.assertEqual(values["CR/GR"], 2)
        self.assertContains(response, "status=rep")  # the CR/GR card is a filter tab

    def test_cards_by_default_with_pastel_avatars_and_the_cr_badge(self):
        html = self.client.get(reverse("super_admin_students")).content.decode()
        self.assertIn('data-view="cards" data-view-key="people-students"', html)
        self.assertIn('class="sa-avatar sa-tone--', html)
        self.assertIn(">CR<", html)

    def test_add_student_dialog_has_no_gender_and_a_live_email_check(self):
        html = self.client.get(reverse("super_admin_students")).content.decode()
        dialog = html[html.index('id="dialog-add-student"'):]
        self.assertNotIn("gender", dialog.lower())
        self.assertIn("data-pattern-message", dialog)
        self.assertIn("data-form", dialog)


class StaffPageTests(P2bPagesTestCase):
    def test_google_link_and_class_pills_and_the_segmented_tabs(self):
        html = self.client.get(reverse("super_admin_staff")).content.decode()
        self.assertIn(">Not linked<", html)
        self.assertIn(">A · S4<", html)  # the advisor's class pill
        self.assertIn("tab=admins", html)
        self.assertIn(">Batch Advisors<", html)
        self.assertIn(">Super Admins<", html)


class ProfileHistoryTests(P2bPagesTestCase):
    def test_changes_are_an_old_to_new_timeline(self):
        from accounts.services import update_student_details

        profile = self.ali.student_profile
        update_student_details(profile, full_name="Ali Raza Khan", batch=profile.batch, semester=profile.semester,
                               section=profile.section, actor=self.admin)
        for url in (reverse("super_admin_student_changes"), reverse("super_admin_student_detail", args=[self.ali.pk])):
            with self.subTest(url=url):
                html = self.client.get(url).content.decode()
                self.assertIn('class="sa-timeline"', html)
                self.assertRegex(html, r"<s>Ali Khan</s>.*→.*Ali Raza Khan")

    def test_empty_state(self):
        self.assertContains(self.client.get(reverse("super_admin_student_changes")), "No changes yet")


class RepresentativesPageTests(P2bPagesTestCase):
    def test_filters_are_pills_without_selects_or_apply(self):
        html = self.client.get(reverse("super_admin_representatives")).content.decode()
        main = html[html.index('<main'):]
        self.assertNotIn("<select", main)
        self.assertNotIn(">Apply<", main)
        self.assertIn('class="sa-dd sa-chip-menu', main)

    def test_cards_have_a_short_title_tiles_and_swap_is_kept(self):
        html = self.client.get(reverse("super_admin_representatives")).content.decode()
        self.assertIn(f">{self.a['section'].name} · {self.a['semester']}<", html)
        self.assertIn("Replace CR", html)
        self.assertIn("Replace GR", html)
        self.assertIn("Swap CR and GR", html)

    def test_a_class_without_representatives_has_the_dashed_appoint_slot(self):
        html = self.client.get(reverse("super_admin_representatives")).content.decode()
        self.assertIn("sa-rep-slot", html)
        self.assertIn("Appoint CR and GR", html)


class TermProgressTests(TestCase):
    def test_progress_and_label(self):
        term = AcademicTerm(name="Fall 2026", start_date=date(2026, 9, 1), end_date=date(2026, 12, 31))
        self.assertEqual(term_progress(term, date(2026, 8, 1)), (0, "Not started"))
        self.assertEqual(term_progress(term, date(2027, 1, 1)), (1, "Ended"))
        share, label = term_progress(term, date(2026, 12, 30))
        self.assertGreater(share, 0.95)
        self.assertEqual(label, "1 day left")
