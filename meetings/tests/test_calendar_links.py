"""Google Calendar option A (Polish v2 P2b): a prefilled "Add to Google Calendar" link and an .ics
download on confirmed meetings, for the meeting's student, its class's Batch Advisors and the
Super Admin only. Anyone else gets a 404."""

from urllib.parse import parse_qs, urlparse

from django.urls import reverse

from .test_meetings import REASON, MeetingTestCase


class CalendarLinkTests(MeetingTestCase):
    def setUp(self):
        self.meeting = self.confirmed()
        self.google = reverse("meeting_google_calendar", args=[self.meeting.pk])
        self.ics = reverse("meeting_ics", args=[self.meeting.pk])

    def test_the_student_its_advisors_and_the_super_admin_get_both(self):
        for user in (self.student, self.advisor, self.co_advisor, self.admin):
            with self.subTest(user=user.email):
                self.client.force_login(user)
                google = self.client.get(self.google)
                self.assertEqual(google.status_code, 302)
                self.assertTrue(google["Location"].startswith("https://calendar.google.com/calendar/render?"))
                ics = self.client.get(self.ics)
                self.assertEqual(ics.status_code, 200)
                self.assertEqual(ics["Content-Type"], "text/calendar; charset=utf-8")
                self.assertIn("attachment;", ics["Content-Disposition"])

    def test_anyone_else_gets_a_404(self):
        for user in (self.classmate, self.outsider, self.other_advisor, self.near_advisor):
            with self.subTest(user=user.email):
                self.client.force_login(user)
                self.assertEqual(self.client.get(self.google).status_code, 404)
                self.assertEqual(self.client.get(self.ics).status_code, 404)

    def test_signed_out_users_are_sent_to_sign_in(self):
        for url in (self.google, self.ics):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertNotIn("calendar.google.com", response["Location"])

    def test_only_confirmed_meetings(self):
        pending = self.suggested()
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("meeting_google_calendar", args=[pending.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("meeting_ics", args=[pending.pk])).status_code, 404)
        page = self.client.get(reverse("student_meeting_detail", args=[pending.pk]))
        self.assertNotContains(page, self.google.replace(str(self.meeting.pk), str(pending.pk)))

    def test_ics_content_names_the_other_person_and_leaves_the_reason_out(self):
        self.client.force_login(self.student)
        body = self.client.get(self.ics).content.decode()
        self.assertTrue(body.startswith("BEGIN:VCALENDAR\r\n"))
        self.assertIn("SUMMARY:Meeting with First Advisor\r\n", body)
        self.assertIn("LOCATION:Room 204\r\n", body)
        self.assertIn(f"UID:meeting-{self.meeting.pk}@uol-student-affairs", body)
        self.assertRegex(body, r"DTSTART:\d{8}T\d{6}Z\r\nDTEND:\d{8}T\d{6}Z")
        self.assertNotIn(REASON, body)

    def test_google_link_names_the_student_for_staff(self):
        self.client.force_login(self.advisor)
        query = parse_qs(urlparse(self.client.get(self.google)["Location"]).query)
        self.assertEqual(query["text"], ["Meeting with Ali Khan"])
        self.assertNotIn(REASON, self.client.get(self.google)["Location"])

    def test_detail_page_offers_both_links(self):
        self.client.force_login(self.student)
        page = self.client.get(reverse("student_meeting_detail", args=[self.meeting.pk]))
        self.assertContains(page, self.google)
        self.assertContains(page, self.ics)
