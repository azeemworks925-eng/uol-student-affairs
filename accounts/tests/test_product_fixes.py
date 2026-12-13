"""Product fixes before the final submission (DEC-363): privacy wording, minimum lengths, no past
meeting dates, the student's Locked tooltip and primary buttons that never look disabled.

The staff name rule, the Open-first complaints list and the locked staff actions are tested next to
their features (accounts/tests/test_redesign.py, complaints/tests/test_advisor_workspace.py,
complaints/tests/test_super_admin_workspace.py, accounts/tests/test_p4a_staff_signin.py)."""

from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.tests.helpers import cohort, make_academics, make_advisor, make_student
from complaints import services as complaint_services
from complaints.models import Complaint
from complaints.tests.helpers import make_categories, submit
from issues.services import validate_content
from meetings.models import Meeting

PRIVACY = "Only you, your Batch Advisors and the department head can see"
Status = Complaint.Status


class PrivacyWordingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.academics = make_academics()
        make_categories()
        cls.student = make_student(academics=cls.academics)

    def setUp(self):
        self.client.force_login(self.student)

    def test_the_new_complaint_form_says_who_can_see_it_under_the_button(self):
        html = self.client.get(reverse("student_complaint_new")).content.decode()
        button = html.index(">Send complaint</button>")
        note = html.index(f"{PRIVACY} this.")
        self.assertGreater(note, button)

    def test_student_voice_says_the_same(self):
        self.assertContains(self.client.get(reverse("student_voice")), f"{PRIVACY} them.")
        self.assertContains(self.client.get(reverse("student_voice_new")), f"{PRIVACY} this.")

    def test_the_public_home_says_the_same(self):
        self.client.logout()
        html = self.client.get(reverse("home")).content.decode()
        self.assertIn(f"{PRIVACY} your complaints.", html)
        self.assertNotIn("never names a student", html)

    def test_no_page_says_only_you_and_your_batch_advisors(self):
        for name in ("student_voice", "student_voice_new", "student_complaint_new"):
            with self.subTest(page=name):
                self.assertNotContains(self.client.get(reverse(name)), "Only you and your Batch Advisors")


class StudentLockedPillTests(TestCase):
    def test_the_locked_pill_explains_what_to_do(self):
        academics = make_academics()
        categories = make_categories()
        student = make_student(academics=academics)
        complaint = submit(student, categories["academic"])
        self.client.force_login(student)
        response = self.client.get(reverse("student_complaint_detail", args=[complaint.reference]))
        self.assertContains(response, "data-tip=\"You can't edit this. Use Add information to add details.\"")


class PrimaryButtonTests(TestCase):
    def test_send_buttons_keep_the_brand_colour(self):
        academics = make_academics()
        make_categories()
        student = make_student(academics=academics)
        make_advisor(cohorts=[cohort(academics)])
        self.client.force_login(student)
        for name, label in (("student_complaint_new", "Send complaint"), ("student_voice_new", "Send"),
                            ("student_meeting_request", "Send request")):
            with self.subTest(page=name):
                html = self.client.get(reverse(name)).content.decode()
                self.assertIn(f'class="btn btn-sa-primary" data-submit-label="Sending…">{label}</button>', html)
                self.assertNotIn("data-requires-valid", html)


class MinimumLengthTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.academics = make_academics()
        cls.categories = make_categories()
        cls.student = make_student(academics=cls.academics)
        cls.advisor = make_advisor(cohorts=[cohort(cls.academics)])

    def post_complaint(self, title, description):
        self.client.force_login(self.student)
        return self.client.post(reverse("student_complaint_new"), {
            "category": self.categories["academic"].pk, "subcategory": "", "title": title, "description": description})

    def test_a_complaint_title_and_text_need_ten_characters(self):
        response = self.post_complaint("Too short", "Also short")
        self.assertContains(response, "Write at least 10 characters.", count=1)
        self.assertIn("title", response.context["form"].errors)
        response = self.post_complaint("Lab clash!", "Too short")
        self.assertIn("description", response.context["form"].errors)
        self.assertFalse(Complaint.objects.exists())
        response = self.post_complaint("Lab clash!", "Ten chars!")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Complaint.objects.count(), 1)

    def test_an_advisor_response_and_a_status_note_need_ten_characters(self):
        complaint = submit(self.student, self.categories["academic"])
        self.client.force_login(self.advisor)
        response = self.client.post(reverse("advisor_complaint_respond", args=[complaint.reference]), {"message": "Okay."})
        self.assertContains(response, "Write at least 10 characters.", status_code=400)
        response = self.client.post(reverse("advisor_complaint_status", args=[complaint.reference]), {
            "new_status": Status.RESOLVED, "note": "Done.", "expected_status": Status.RECEIVED})
        self.assertContains(response, "Write at least 10 characters.", status_code=400)
        complaint.refresh_from_db()
        self.assertEqual((complaint.status, complaint.events.count()), (Status.RECEIVED, 1))
        # Under Review needs no note at all.
        self.client.post(reverse("advisor_complaint_status", args=[complaint.reference]), {
            "new_status": Status.UNDER_REVIEW, "note": "", "expected_status": Status.RECEIVED})
        complaint.refresh_from_db()
        self.assertEqual(complaint.status, Status.UNDER_REVIEW)

    def test_the_form_carries_the_minimum_for_the_live_check(self):
        self.client.force_login(self.student)
        html = self.client.get(reverse("student_complaint_new")).content.decode()
        self.assertEqual(html.count('data-min="10"'), 2)

    def test_a_section_issue_title_needs_ten_characters(self):
        description = "The projector in room 12 has not worked for two weeks."
        with self.assertRaises(ValidationError) as caught:
            validate_content("Projector", description)
        self.assertEqual(caught.exception.message_dict["title"], ["Write a title of 10 to 120 characters."])
        self.assertEqual(validate_content("Projector broken", description)[0], "Projector broken")


class MeetingDateTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.academics = make_academics()
        cls.student = make_student(academics=cls.academics)
        make_advisor(cohorts=[cohort(cls.academics)])

    def setUp(self):
        self.client.force_login(self.student)

    def test_the_picker_starts_today(self):
        html = self.client.get(reverse("student_meeting_request")).content.decode()
        self.assertIn(f'min="{timezone.localdate().isoformat()}"', html)

    def test_a_past_date_is_refused_on_the_server(self):
        yesterday = timezone.localdate() - timedelta(days=1)
        response = self.client.post(reverse("student_meeting_request"), {
            "reason": "To talk about my attendance.", "date": yesterday.isoformat(), "time": "10:00"})
        self.assertContains(response, "Pick today or a later date.", status_code=400)
        self.assertIn("date", response.context["form"].errors)
        self.assertFalse(Meeting.objects.exists())

    def test_a_later_date_is_accepted(self):
        tomorrow = timezone.localdate() + timedelta(days=1)
        response = self.client.post(reverse("student_meeting_request"), {
            "reason": "To talk about my attendance.", "date": tomorrow.isoformat(), "time": "10:00"})
        self.assertEqual(response.status_code, 302)


class LabelTests(TestCase):
    def test_voice_types_read_idea_question_feedback_like_the_form_chips(self):
        student = make_student(academics=make_academics())
        self.client.force_login(student)
        for name in ("student_voice", "student_voice_new"):
            with self.subTest(page=name):
                html = self.client.get(reverse(name)).content.decode()
                marks = ("voice-idea", "voice-question", "voice-feedback") if name == "student_voice" else (
                    'value="idea"', 'value="question"', 'value="feedback"')
                positions = [html.index(mark) for mark in marks]
                self.assertEqual(positions, sorted(positions))

    def test_the_status_reads_under_review_as_the_model_does(self):
        self.assertEqual(Status.UNDER_REVIEW.label, "Under Review")
        academics = make_academics()
        self.client.force_login(make_advisor(cohorts=[cohort(academics)]))
        html = self.client.get(reverse("advisor_complaints")).content.decode()
        self.assertIn("Under Review", html)  # the status tile and the status tab
        self.assertNotIn("Under review", html)


class WaitingLineTests(TestCase):
    def test_the_staff_list_row_says_how_long_it_has_waited_in_plain_grey(self):
        academics = make_academics()
        categories = make_categories()
        complaint = submit(make_student(academics=academics), categories["academic"])
        self.client.force_login(make_advisor(cohorts=[cohort(academics)]))
        html = self.client.get(reverse("advisor_complaints")).content.decode()
        rows = html.split('<ul class="sa-rows')[1].split("</ul>")[0]
        self.assertIn(complaint.reference, rows)
        self.assertIn('<small class="sa-row-note">Waiting since today</small>', rows)
        self.assertNotIn("overdue", html.lower())
