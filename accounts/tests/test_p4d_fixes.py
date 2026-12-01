"""Polish v2 P4d (DEC-353): the owner on closing, the share of the class with the raiser counted,
current-only CR/GR badges and "Raised as", one name per feature, "Student · CR", the Student
Voice time line and the typeahead's secondary names for staff.
"""

import re
from datetime import date, timedelta
from io import StringIO
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts import dashboards
from accounts import representation as rep
from accounts.models import AdvisorAssignment, StudentProfile, User
from accounts.representation import Cohort
from complaints import services as complaint_services
from complaints.models import OWNER_KINDS, Complaint, ComplaintEvent
from complaints.presentation import elapsed_line, staff_timeline, student_timeline
from complaints.tests.helpers import make_categories, submit
from issues import services as issue_services
from issues.permissions import visible_issues
from issues.presentation import add_display, support_share
from voice import services as voice_services
from voice.models import Submission
from voice.presentation import list_display as voice_list_display

from .helpers import make_academics, make_advisor, make_student, make_super_admin

FEMALE, MALE = StudentProfile.Gender.FEMALE, StudentProfile.Gender.MALE
Status = Complaint.Status
Kind = ComplaintEvent.Kind


class P4dTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = make_academics()
        cls.here = (cls.a["batch"], cls.a["semester"], cls.a["section"])
        cls.there = (cls.a["batch"], cls.a["semester"], cls.a["other_section"])
        cls.cohort = Cohort(*(entry.pk for entry in cls.here))
        cls.admin = make_super_admin()
        cls.advisor = make_advisor(cohorts=[cls.here])
        cls.second_advisor = make_advisor("second@se.uol.edu.pk", cohorts=[cls.here], full_name="Second Advisor")
        cls.next_sap = iter(range(70140001, 70149999))

    def student(self, name, gender=FEMALE, where=None, active=True):
        user = make_student(f"{next(self.next_sap)}@student.uol.edu.pk", academics=self.a, cohort=where or self.here,
                            full_name=name, gender=gender)
        if not active:
            User.objects.filter(pk=user.pk).update(is_active=False)
        return user


# ---------------------------------------------------------------------------------------------
# 1. The owner on closing (amends DEC-310)
# ---------------------------------------------------------------------------------------------

class OwnerOnClosingTests(P4dTestCase):
    def setUp(self):
        self.categories = make_categories()
        self.owner_student = self.student("Ali Khan", MALE)
        self.complaint = submit(self.owner_student, self.categories["academic"], title="Projector in Room 204")

    def owner_events(self, complaint):
        return list(complaint.events.filter(kind__in=OWNER_KINDS).order_by("created_at", "pk"))

    def test_an_advisor_closing_an_unassigned_complaint_becomes_its_owner(self):
        for status, note in ((Status.RESOLVED, "Fixed."), (Status.REJECTED, "Not ours.")):
            with self.subTest(status=status):
                complaint = submit(self.owner_student, self.categories["academic"], title=f"Case {status}")
                complaint = complaint_services.change_status(self.advisor, complaint, status, note)
                complaint.refresh_from_db()
                self.assertEqual(complaint.responsible, self.advisor)
                events = list(complaint.events.order_by("created_at", "pk"))
                # The status change, then "Became owner on closing", in the same transaction.
                self.assertEqual([e.kind for e in events[-2:]], [Kind.STATUS_CHANGED, Kind.OWNER_ON_CLOSE])
                self.assertEqual((events[-1].actor, events[-1].responsible), (self.advisor, self.advisor))

    def test_moving_to_under_review_sets_no_owner(self):
        complaint_services.change_status(self.advisor, self.complaint, Status.UNDER_REVIEW)
        self.complaint.refresh_from_db()
        self.assertIsNone(self.complaint.responsible)
        self.assertEqual(self.owner_events(self.complaint), [])

    def test_an_existing_owner_is_never_changed(self):
        complaint_services.assign_responsible(self.admin, self.complaint, self.second_advisor)
        complaint_services.change_status(self.advisor, self.complaint, Status.RESOLVED, "Fixed.")
        self.complaint.refresh_from_db()
        self.assertEqual(self.complaint.responsible, self.second_advisor)
        self.assertEqual([e.kind for e in self.owner_events(self.complaint)], [Kind.RESPONSIBLE_CHANGED])

    def test_a_super_admin_closing_leaves_it_unassigned(self):
        for status, note in ((Status.RESOLVED, "Fixed."), (Status.REJECTED, "Not ours.")):
            with self.subTest(status=status):
                complaint = submit(self.owner_student, self.categories["academic"], title=f"Admin {status}")
                complaint_services.change_status(self.admin, complaint, status, note)
                complaint.refresh_from_db()
                self.assertIsNone(complaint.responsible)
                self.assertEqual(self.owner_events(complaint), [])

    def test_reopened_and_closed_again_keeps_the_first_owner(self):
        complaint_services.change_status(self.advisor, self.complaint, Status.RESOLVED, "Fixed.")
        complaint_services.mark_still_not_resolved(self.owner_student, self.complaint, "Still dim.")
        complaint_services.change_status(self.second_advisor, self.complaint, Status.RESOLVED, "Replaced.")
        self.complaint.refresh_from_db()
        self.assertEqual(self.complaint.responsible, self.advisor)
        self.assertEqual(len(self.owner_events(self.complaint)), 1)

    def test_the_history_row_is_for_the_super_admin_only(self):
        complaint_services.change_status(self.advisor, self.complaint, Status.RESOLVED, "Fixed.")
        line = "Test Advisor (Batch Advisor) became owner on closing"
        self.assertIn(line, [e.title for e in staff_timeline(self.complaint, include_owner_changes=True)])
        self.assertNotIn(line, [e.title for e in staff_timeline(self.complaint)])  # the advisor workspace
        self.assertNotIn("owner", " ".join(e.title for e in student_timeline(self.complaint)).lower())
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("super_admin_complaint_detail", args=[self.complaint.reference])), line)
        self.client.force_login(self.owner_student)
        page = self.client.get(reverse("student_complaint_detail", args=[self.complaint.reference]))
        self.assertNotContains(page, "became owner")

    def test_the_super_admin_activity_names_it(self):
        complaint_services.change_status(self.advisor, self.complaint, Status.RESOLVED, "Fixed.")
        activity = dashboards._activity(Complaint.objects.filter(pk=self.complaint.pk), name_students=False,
                                        url_name="super_admin_complaint_detail")
        self.assertEqual(activity[0]["what"], f"became owner of {self.complaint.reference}")
        # The advisor's activity leaves owner changes out, like its history.
        advisor = dashboards._activity(Complaint.objects.filter(pk=self.complaint.pk), name_students=True,
                                       exclude_kinds=(Kind.RESPONSIBLE_CHANGED, Kind.OWNER_ON_CLOSE),
                                       url_name="advisor_complaint_detail")
        self.assertNotIn("owner", " ".join(item["what"] for item in advisor))


@override_settings(DEBUG=True, DEMO_STAFF_EMAILS=[])
class SeedOwnerTests(TestCase):
    def seed(self):
        out = StringIO()
        call_command("seed_demo", stdout=out)
        return out.getvalue()

    def closer(self, complaint):
        return (complaint.events.filter(kind=Kind.STATUS_CHANGED, to_status=complaint.status)
                .latest("created_at", "pk").actor)

    def test_every_closed_demo_complaint_is_owned_by_the_advisor_who_closed_it(self):
        self.seed()
        closed = Complaint.objects.filter(status__in=(Status.RESOLVED, Status.REJECTED))
        self.assertGreaterEqual(closed.count(), 5)
        for complaint in closed:
            with self.subTest(reference=complaint.reference):
                self.assertEqual(complaint.responsible, self.closer(complaint))

    def test_older_data_with_the_wrong_owner_is_reassigned_once(self):
        self.seed()
        admin = User.objects.get(email="demo.admin@se.uol.edu.pk")
        ayesha = User.objects.get(email="demo.advisor@se.uol.edu.pk")
        student = User.objects.get(email="12345678@student.uol.edu.pk")
        profile = student.student_profile
        imran = make_advisor("imran@se.uol.edu.pk", full_name="Mr. Imran Javed",
                             cohorts=[(profile.batch, profile.semester, profile.section)])
        # The P4c state: owner set to the section's demo advisor, then resolved by another advisor.
        complaint = submit(student, Complaint.objects.first().category, title="Resolved by Imran")
        complaint_services.assign_responsible(admin, complaint, ayesha)
        complaint_services.change_status(imran, complaint, Status.RESOLVED, "Done.")
        self.assertEqual(Complaint.objects.get(pk=complaint.pk).responsible, ayesha)
        # A Super Admin closing is left alone (they are not owners by default).
        by_admin = submit(student, Complaint.objects.first().category, title="Rejected by the Super Admin")
        complaint_services.change_status(admin, by_admin, Status.REJECTED, "Not ours.")

        output = self.seed()
        self.assertIn(f"owner of {complaint.reference} set to the advisor who closed it", output)
        complaint.refresh_from_db()
        self.assertEqual(complaint.responsible, imran)
        last_owner = complaint.events.filter(kind=Kind.RESPONSIBLE_CHANGED).latest("created_at", "pk")
        closing = complaint.events.get(kind=Kind.STATUS_CHANGED)
        self.assertGreater(last_owner.created_at, closing.created_at)  # the history reads in order
        self.assertIsNone(Complaint.objects.get(pk=by_admin.pk).responsible)
        self.assertIn("nothing to create", self.seed())


# ---------------------------------------------------------------------------------------------
# 2. The share of the class, the raiser included (amends DEC-352)
# ---------------------------------------------------------------------------------------------

class ShareWithTheRaiserTests(P4dTestCase):
    def setUp(self):
        self.cr = self.student("Bilal Ahmad", MALE)
        self.gr = self.student("Sana Iqbal")
        for name in ("One", "Two", "Three", "Four"):
            self.student(name)
        rep.appoint_representatives(self.advisor, self.cohort, cr=self.cr, gr=self.gr)
        self.issue = issue_services.publish_issue(self.cr, title="AC is dead",
                                                  description="The air conditioner in Room 12 has stopped working.")

    def shown(self):
        [row] = add_display([visible_issues(self.advisor).get(pk=self.issue.pk)], share=True)
        return row.share

    def test_the_raiser_counts_on_both_sides(self):
        issue_services.support_issue(self.cr, self.issue)  # the raiser supports their own issue
        self.assertEqual(self.shown()["label"], "1 of 6 in the class")
        self.assertEqual((self.shown()["value"], self.shown()["max"]), (1, 6))
        issue_services.support_issue(self.gr, self.issue)
        self.assertEqual(self.shown()["label"], "2 of 6 in the class")

    def test_more_supporters_than_the_class_shows_only_the_count(self):
        self.assertEqual(support_share(7, 6), {"label": "7 supporters", "fill": None})
        self.assertEqual(support_share(6, 6)["label"], "6 of 6 in the class")

    def test_home_your_section_cards_show_the_line_and_bar(self):
        issue_services.support_issue(self.cr, self.issue)
        self.client.force_login(self.gr)
        html = self.client.get(reverse("student_home")).content.decode()
        board = html.split('id="board-title"')[1].split("</section>")[0]
        self.assertIn('<p class="sa-citem-note">1 of 6 in the class</p>', board)
        self.assertIn('aria-label="1 of 6 in the class" aria-valuemin="0" aria-valuemax="6" aria-valuenow="1"', board)
        self.assertNotIn(">Supporters<", board)
        for name in ("One", "Two", "Three", "Four"):
            self.assertNotIn(name, board)  # counts only, never names

    def test_section_issues_rows_show_the_line_not_the_pill(self):
        issue_services.support_issue(self.cr, self.issue)
        self.client.force_login(self.gr)
        html = self.client.get(reverse("student_section_issues")).content.decode()
        rows = html.split('<ul class="sa-rows"')[1].split("</ul>")[0]
        self.assertIn('<span class="sa-row-share">', rows)
        self.assertIn("1 of 6 in the class", rows)
        self.assertNotIn("1 supporter<", rows)
        self.assertIn("Open for support", rows)  # the other pill stays


# ---------------------------------------------------------------------------------------------
# 3. Role badges: current posts only; "Raised as" on the detail
# ---------------------------------------------------------------------------------------------

class RoleBadgeTests(P4dTestCase):
    def setUp(self):
        self.cr = self.student("Muhammad Azeem", MALE)
        self.gr = self.student("Sana Iqbal")
        self.next_cr = self.student("Usman Tariq", MALE)
        self.period = rep.appoint_representatives(self.advisor, self.cohort, cr=self.cr, gr=self.gr)
        self.issue = issue_services.publish_issue(self.cr, title="Projector in Room 204 needs repairing",
                                                  description="It has been too dim to read for two weeks.")

    def rows(self, user, url_name):
        self.client.force_login(user)
        html = self.client.get(reverse(url_name)).content.decode()
        return html.split('<ul class="sa-rows"')[1].split("</ul>")[0]

    def test_a_sitting_cr_keeps_the_badge(self):
        self.assertIn('<span class="sa-role sa-role--cr">CR</span>', self.rows(self.advisor, "advisor_issues"))

    def test_a_former_cr_shows_no_badge_in_lists_and_raised_as_on_the_detail(self):
        rep.replace_representatives(self.advisor, self.cohort, expected_period=self.period.pk, cr=self.next_cr)
        for user, url_name in ((self.advisor, "advisor_issues"), (self.admin, "super_admin_issues"),
                               (self.gr, "student_section_issues")):
            with self.subTest(url_name=url_name):
                rows = self.rows(user, url_name)
                self.assertIn("Muhammad Azeem", rows)
                self.assertNotIn("sa-role--cr", rows)
                self.assertNotIn("sa-role--gr", rows)
        self.client.force_login(self.advisor)
        detail = self.client.get(reverse("advisor_issue_detail", args=[self.issue.reference])).content.decode()
        details = detail.split('id="issue-card-title"')[1].split("</section>")[0]
        self.assertIn('Muhammad Azeem<small class="sa-raised-as">Raised as CR</small>', details)
        self.assertNotIn("sa-role", details)  # plain text, not a badge

    def test_the_badge_is_the_post_held_now_in_that_class(self):
        [row] = add_display([visible_issues(self.advisor).get(pk=self.issue.pk)])
        self.assertEqual((row.badge, row.raised_as_label), ("cr", "Raised as CR"))
        rep.replace_representatives(self.advisor, self.cohort, expected_period=self.period.pk, cr=self.next_cr)
        [row] = add_display([visible_issues(self.advisor).get(pk=self.issue.pk)])
        self.assertEqual((row.badge, row.raised_as_label), ("", "Raised as CR"))


# ---------------------------------------------------------------------------------------------
# 4. One name per feature
# ---------------------------------------------------------------------------------------------

OLD_NAMES = ("Collective Issues", "Collective issues", "Representatives", "CR/GR Management")


class OneNameTests(P4dTestCase):
    def setUp(self):
        self.cr = self.student("Muhammad Azeem", MALE)
        self.gr = self.student("Sana Iqbal")
        rep.appoint_representatives(self.advisor, self.cohort, cr=self.cr, gr=self.gr)

    def sidebar(self, user, url_name):
        self.client.force_login(user)
        html = self.client.get(reverse(url_name)).content.decode()
        return re.findall(r'class="sa-nav-link[^"]*" href="[^"]+" data-tip="([^"]+)"', html), html

    def test_no_template_uses_the_old_names(self):
        for path in Path(settings.BASE_DIR, "templates").rglob("*.html"):
            text = path.read_text(encoding="utf-8")
            for name in OLD_NAMES:
                with self.subTest(path=str(path), name=name):
                    self.assertNotIn(name, text)

    def test_the_rendered_sidebars_use_the_new_names(self):
        for user, url_name, expected in ((self.advisor, "advisor_home", ("Section issues", "CR/GR")),
                                         (self.admin, "super_admin_home", ("Section issues", "CR/GR")),
                                         (self.cr, "student_home", ("Section issues",))):
            with self.subTest(url_name=url_name):
                labels, html = self.sidebar(user, url_name)
                for label in expected:
                    self.assertIn(label, labels)
                for name in OLD_NAMES:
                    self.assertNotIn(name, html)

    def test_page_titles(self):
        for user, url_name, title in ((self.advisor, "advisor_issues", "Section issues"),
                                      (self.admin, "super_admin_issues", "Section issues"),
                                      (self.advisor, "advisor_representatives", "CR/GR"),
                                      (self.admin, "super_admin_representatives", "CR/GR")):
            with self.subTest(url_name=url_name):
                self.client.force_login(user)
                self.assertContains(self.client.get(reverse(url_name)), f"<title>{title} · UOL Student Affairs</title>",
                                    html=True)

    def test_the_issue_detail_crumb(self):
        issue = issue_services.publish_issue(self.cr, title="AC is dead", description="Room 12 has no cooling at all.")
        self.client.force_login(self.advisor)
        page = self.client.get(reverse("advisor_issue_detail", args=[issue.reference]))
        self.assertContains(page, f'<a href="{reverse("advisor_issues")}">Section issues</a>', html=True)


# ---------------------------------------------------------------------------------------------
# 5. Display fixes
# ---------------------------------------------------------------------------------------------

class StudentPostLabelTests(P4dTestCase):
    def setUp(self):
        self.cr = self.student("Muhammad Azeem", MALE)
        self.gr = self.student("Sana Iqbal")
        self.plain = self.student("Hina Malik")
        self.period = rep.appoint_representatives(self.advisor, self.cohort, cr=self.cr, gr=self.gr)

    def test_the_sidebar_profile_and_edit_name_show_the_post(self):
        for user, label in ((self.cr, "Student · CR"), (self.gr, "Student · GR"), (self.plain, "Student")):
            with self.subTest(label=label):
                self.client.force_login(user)
                home = self.client.get(reverse("student_home")).content.decode()
                self.assertIn(f"<small>{label}</small>", home.split('class="sa-mini-profile"')[1].split("</div>")[0])
                self.assertContains(self.client.get(reverse("account_name")), f"<dt>Role</dt><dd>{label}</dd>")

    def test_a_former_cr_is_just_student(self):
        rep.replace_representatives(self.advisor, self.cohort, expected_period=self.period.pk, cr=self.plain)
        self.client.force_login(self.cr)
        self.assertContains(self.client.get(reverse("account_name")), "<dt>Role</dt><dd>Student</dd>")

    def test_staff_keep_their_role(self):
        self.client.force_login(self.advisor)
        self.assertContains(self.client.get(reverse("account_name")), "<dt>Role</dt><dd>Batch Advisor</dd>")


class VoiceTimeLineTests(P4dTestCase):
    def setUp(self):
        self.mine = self.student("Ali Khan", MALE)

    def test_the_shared_helper(self):
        start = timezone.make_aware(timezone.datetime(2026, 11, 20, 9))
        self.assertEqual(elapsed_line(start, today=date(2026, 11, 23)), "Waiting 3 days")
        self.assertEqual(elapsed_line(start, done="Answered", done_at=start + timedelta(hours=3)), "Answered the same day")
        self.assertEqual(elapsed_line(start, done="Answered", done_at=start + timedelta(days=1)), "Answered in 1 day")
        self.assertEqual(elapsed_line(start, done="Answered", done_at=None), "")

    def test_waiting_reviewed_and_answered(self):
        waiting = voice_services.submit(self.mine, type=Submission.Type.QUESTION, text="When is the date sheet out?")
        reviewed = voice_services.submit(self.mine, type=Submission.Type.IDEA, text="A peer tutoring hour.")
        voice_services.mark_reviewed(self.advisor, reviewed)
        answered = voice_services.submit(self.mine, type=Submission.Type.QUESTION, text="Is the lab open on Friday?")
        voice_services.answer(self.advisor, answered, "Yes, until 17:00.")
        rows = {s.pk: s.time_line for s in voice_list_display(list(Submission.objects.all()))}
        self.assertEqual(rows[waiting.pk], "Waiting since today")
        self.assertEqual(rows[reviewed.pk], "Reviewed the same day")
        self.assertEqual(rows[answered.pk], "Answered the same day")

    def test_cards_have_the_line_and_no_bar(self):
        voice_services.submit(self.mine, type=Submission.Type.QUESTION, text="When is the date sheet out?")
        self.client.force_login(self.mine)
        html = self.client.get(reverse("student_voice")).content.decode()
        cards = html.split('<ul class="sa-cgrid"')[1].split("</ul>")[0]
        self.assertIn('<p class="sa-citem-note">Waiting since today</p>', cards)
        self.assertNotIn("sa-progress", cards)


class TypeaheadNamesTests(P4dTestCase):
    def setUp(self):
        self.categories = make_categories()
        self.ali = self.student("Ali Khan", MALE)
        self.complaint = submit(self.ali, self.categories["academic"], title="Projector in Room 204 is dim")
        self.idea = voice_services.submit(self.ali, type=Submission.Type.IDEA, text="Ali's idea: a projector rota")

    def items(self, user, query, group):
        self.client.force_login(user)
        data = self.client.get(reverse("quick_search"), {"q": query, "format": "json"}).json()
        return [item for g in data["groups"] if g["label"] == group for item in g["items"]]

    def test_staff_see_the_students_name(self):
        for user in (self.advisor, self.admin):
            with self.subTest(role=user.role):
                [complaint] = self.items(user, "ali", "Complaints")
                self.assertEqual(complaint["meta"], f"{self.complaint.reference} · Ali Khan")
                [idea] = self.items(user, "ali", "Student Voice")
                self.assertEqual(idea["meta"], "Idea · Ali Khan")

    def test_a_student_never_sees_a_name(self):
        [complaint] = self.items(self.ali, "projector", "Complaints")
        self.assertEqual(complaint["meta"], self.complaint.reference)
        [idea] = self.items(self.ali, "projector", "Student Voice")
        self.assertEqual(idea["meta"], "Idea")


class LayoutRuleTests(TestCase):
    """The two CSS rules (checked in the browser; here only that they are present)."""

    def test_rules(self):
        css = Path(settings.BASE_DIR, "static", "css", "app.css").read_text(encoding="utf-8")
        self.assertIn('.sa-views[data-per-row="3"] .sa-citem-title { -webkit-line-clamp: 3;', css)
        self.assertIn('.sa-views .sa-citem-head > .sa-status { grid-column: 2;', css)
        self.assertIn(".sa-dpage { grid-template-rows: auto 1fr; }", css)
        self.assertIn(".sa-facts dd:has(> .sa-copy) { flex-wrap: nowrap; }", css)
