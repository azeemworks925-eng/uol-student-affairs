"""Polish v2 P2b: one form pattern, live duplicate checks (permission-scoped), Voice type from the
URL, and the request / schedule meeting forms (docs/POLISH_V2.md "Forms")."""

from django.test import TestCase
from django.urls import reverse

from accounts import representation as rep
from accounts.representation import Cohort
from complaints.models import ComplaintCategory
from complaints.tests.helpers import make_categories, submit
from issues import services as issue_services
from meetings.models import Meeting
from voice.models import Submission

from .helpers import cohort, make_academics, make_advisor, make_student, make_super_admin

ISSUE_TITLE = "Projector in Room 204 is broken"
ISSUE_TEXT = "The projector has not worked for two weeks and lectures suffer."


class FormsTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = make_academics()
        cls.categories = make_categories()
        cls.home, cls.away = cohort(cls.a), cohort(cls.a, section="other_section")
        cls.student = make_student(academics=cls.a, full_name="Ali Khan")
        cls.classmate = make_student("87654321@student.uol.edu.pk", academics=cls.a, full_name="Zara Ahmed")
        cls.cr = make_student("10000001@student.uol.edu.pk", academics=cls.a, full_name="Cara Rep")
        cls.gr = make_student("10000002@student.uol.edu.pk", academics=cls.a, full_name="Gita Rep")
        cls.outsider = make_student("10000005@student.uol.edu.pk", academics=cls.a, cohort=cls.away, full_name="Omar Away")
        cls.outsider_gr = make_student("10000006@student.uol.edu.pk", academics=cls.a, cohort=cls.away, full_name="Ola Away")
        cls.advisor = make_advisor(cohorts=[cls.home], full_name="Dr. Ayesha Rahman")
        cls.admin = make_super_admin()
        rep.appoint_representatives(cls.admin, Cohort(*(e.pk for e in cls.home)), cr=cls.cr, gr=cls.gr)
        rep.appoint_representatives(cls.admin, Cohort(*(e.pk for e in cls.away)), cr=cls.outsider, gr=cls.outsider_gr)


class FormPatternTests(FormsTestCase):
    def pages(self):
        return [
            (self.student, reverse("student_complaint_new")),
            (self.cr, reverse("student_issue_new")),
            (self.student, reverse("student_voice_new")),
            (self.student, reverse("student_meeting_request")),
            (self.advisor, reverse("advisor_meeting_schedule")),
        ]

    def test_every_form_uses_the_one_pattern(self):
        for user, url in self.pages():
            with self.subTest(url=url):
                self.client.force_login(user)
                html = self.client.get(url).content.decode()
                self.assertIn('class="sa-banner', html)  # Tier 2 banner
                self.assertIn('class="sa-form-grid"', html)  # centred card + helper card
                self.assertIn("data-form", html)  # counters, blur validation, auto-grow
                self.assertNotIn("data-requires-valid", html)  # the primary keeps the brand colour (DEC-363)
                self.assertIn('class="btn btn-sa-ghost"', html)  # Cancel as a ghost button
                self.assertIn('class="sa-card sa-form-tips"', html)
                self.assertNotIn("data-doodle-slot", html)  # the tips doodle was cut (DEC-354)
                self.assertNotIn(">Back<", html)
                self.assertNotIn("← Back", html)
                self.assertIn("data-counter", html)

    def test_helper_sentences_are_replaced_by_counters(self):
        self.client.force_login(self.student)
        html = self.client.get(reverse("student_complaint_new")).content.decode()
        self.assertNotIn("form-text", html)
        self.assertNotIn("You cannot edit this", html)

    def test_category_is_pills_with_six_or_fewer_and_a_dropdown_above(self):
        self.client.force_login(self.student)
        active = ComplaintCategory.objects.active().count()
        self.assertLessEqual(active, 6)
        html = self.client.get(reverse("student_complaint_new")).content.decode()
        self.assertIn("sa-pill-choices", html)
        self.assertNotIn('<select name="category"', html)
        for index in range(7 - active):
            ComplaintCategory.objects.create(name=f"Extra {index}", position=50 + index)
        html = self.client.get(reverse("student_complaint_new")).content.decode()
        self.assertIn('<select name="category"', html)

    def test_issue_form_shows_write_then_review_steps(self):
        self.client.force_login(self.cr)
        write = self.client.get(reverse("student_issue_new"))
        self.assertEqual([s["state"] for s in write.context["steps"]], ["current", "upcoming"])
        review = self.client.post(reverse("student_issue_new"),
                                  {"title": ISSUE_TITLE, "description": ISSUE_TEXT, "step": "review"})
        self.assertEqual([s["state"] for s in review.context["steps"]], ["done", "current"])

    def test_success_goes_to_the_detail_page_with_a_toast(self):
        self.client.force_login(self.student)
        response = self.client.post(reverse("student_complaint_new"), {
            "category": self.categories["academic"].pk, "title": "Lab timetable clash",
            "description": "Two labs are scheduled at the same time."}, follow=True)
        self.assertEqual(response.resolver_match.url_name, "student_complaint_detail")
        self.assertContains(response, "data-toast")
        self.assertNotContains(response, "data-doodle-slot")  # success moments were cut (DEC-354)


class LiveDuplicateComplaintTests(FormsTestCase):
    def test_a_student_never_sees_another_students_complaint(self):
        theirs = submit(self.classmate, self.categories["academic"], title="Projector in Room 204 broken")
        self.client.force_login(self.student)
        response = self.client.get(reverse("student_complaint_similar"), {"title": "Projector in Room 204 broken"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["matches"], [])
        self.assertNotContains(response, theirs.reference)
        self.assertNotContains(response, theirs.title)
        self.assertContains(response, 'class="sa-card sa-form-tips"')  # nothing similar: the tips card

    def test_the_students_own_open_complaint_is_offered_with_view(self):
        mine = submit(self.student, self.categories["academic"], title="Projector in Room 204 broken")
        self.client.force_login(self.student)
        response = self.client.get(reverse("student_complaint_similar"), {"title": "Projector in room 204 is broken"})
        self.assertContains(response, mine.reference)
        self.assertContains(response, reverse("student_complaint_detail", args=[mine.reference]))
        self.assertContains(response, ">View<")
        self.assertNotContains(response, "Support it instead")  # complaints have no support

    def test_staff_and_anonymous_users_cannot_use_it(self):
        url = reverse("student_complaint_similar")
        self.assertEqual(self.client.get(url, {"title": "x"}).status_code, 302)
        self.client.force_login(self.advisor)
        self.assertIn(self.client.get(url, {"title": "x"}).status_code, (302, 403, 404))

    def test_it_only_reads(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.post(reverse("student_complaint_similar"), {"title": "x"}).status_code, 405)


class LiveDuplicateIssueTests(FormsTestCase):
    def test_similar_open_issue_of_the_own_class_with_support_it_instead(self):
        existing = issue_services.publish_issue(self.gr, title=ISSUE_TITLE, description=ISSUE_TEXT)
        self.client.force_login(self.cr)
        response = self.client.get(reverse("student_issue_similar"), {"title": "Projector in Room 204 is broke"})
        self.assertContains(response, existing.reference)
        self.assertContains(response, ">View<")
        self.assertContains(response, "Support it instead")
        self.assertContains(response, reverse("student_issue_support", args=[existing.reference]))
        issue_services.support_issue(self.cr, existing)
        response = self.client.get(reverse("student_issue_similar"), {"title": "Projector in Room 204 is broke"})
        self.assertContains(response, "Supported ✓")
        self.assertNotContains(response, "Support it instead")

    def test_another_class_issue_is_never_shown(self):
        theirs = issue_services.publish_issue(self.outsider, title=ISSUE_TITLE, description=ISSUE_TEXT)
        self.client.force_login(self.cr)
        response = self.client.get(reverse("student_issue_similar"), {"title": ISSUE_TITLE})
        self.assertNotContains(response, theirs.reference)
        self.assertContains(response, 'class="sa-card sa-form-tips"')

    def test_a_404_for_students_who_cannot_raise_issues(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("student_issue_similar"), {"title": ISSUE_TITLE}).status_code, 404)


class VoiceFormTests(FormsTestCase):
    def test_the_type_is_preselected_through_the_url(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse("student_voice_new"), {"type": "idea"})
        checked = [pill["value"] for pill in response.context["type_pills"] if pill["checked"]]
        self.assertEqual(checked, ["idea"])
        self.assertContains(response, 'value="idea" id="id_type_')
        nothing = self.client.get(reverse("student_voice_new"), {"type": "nonsense"})
        self.assertFalse(any(pill["checked"] for pill in nothing.context["type_pills"]))

    def test_the_empty_state_tiles_open_the_form_with_their_type(self):
        self.client.force_login(self.student)
        html = self.client.get(reverse("student_voice")).content.decode()
        for kind in ("question", "idea", "feedback"):
            self.assertIn(f'{reverse("student_voice_new")}?type={kind}', html)

    def test_older_links_redirect_to_the_form(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse("student_voice"), {"new": "1", "type": "question"})
        self.assertRedirects(response, reverse("student_voice_new") + "?type=question")

    def test_sending_opens_the_new_submission(self):
        self.client.force_login(self.student)
        response = self.client.post(reverse("student_voice_new"), {"type": "idea", "text": "A quiet study room would help."})
        submission = Submission.objects.get()
        self.assertRedirects(response, reverse("student_voice_detail", args=[submission.pk]))


class MeetingFormTests(FormsTestCase):
    def test_request_form_sends_and_opens_the_meeting(self):
        from datetime import timedelta

        from django.utils import timezone

        self.client.force_login(self.student)
        when = timezone.localtime() + timedelta(days=3)
        response = self.client.post(reverse("student_meeting_request"), {
            "reason": "I would like advice on my electives.", "date": when.date().isoformat(), "time": "11:00"})
        meeting = Meeting.objects.get()
        self.assertRedirects(response, reverse("student_meeting_detail", args=[meeting.pk]))

    def test_older_links_redirect_to_the_request_form(self):
        self.client.force_login(self.student)
        self.assertRedirects(self.client.get(reverse("student_meetings"), {"new": "1"}), reverse("student_meeting_request"))

    def test_schedule_duration_is_pills(self):
        self.client.force_login(self.advisor)
        response = self.client.get(reverse("advisor_meeting_schedule"))
        self.assertEqual([p["label"] for p in response.context["duration_pills"]],
                         ["15 minutes", "30 minutes", "45 minutes", "60 minutes"])
        self.assertEqual([p["value"] for p in response.context["duration_pills"] if p["checked"]], ["30"])
