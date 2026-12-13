"""Batch Advisor notifications (DEC-369): the advisors of the exact class hear what students start."""

import datetime

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import AdvisorAssignment
from complaints import services as complaints
from complaints.models import ComplaintCategory
from meetings import services as meetings
from notifications.models import Notification
from voice import services as voice

User = get_user_model()


@override_settings(UOL_DEMO_MODE=True, DEMO_MODE=True)
class AdvisorNotificationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=open("/dev/null", "w"))
        cls.both = User.objects.get(email="demo.advisor@se.uol.edu.pk")     # DEMO-A and DEMO-B
        cls.only_b = User.objects.get(email="demo.advisor2@se.uol.edu.pk")  # DEMO-B only
        a = AdvisorAssignment.objects.filter(advisor=cls.both).exclude(
            section__in=AdvisorAssignment.objects.filter(advisor=cls.only_b).values("section")).first()
        cls.student = User.objects.filter(student_profile__section=a.section, is_active=True).first()
        cls.admin = User.objects.get(email="demo.admin@se.uol.edu.pk")

    def mine(self, user, event_type):
        return Notification.objects.filter(recipient=user, event_type=event_type)

    def test_new_complaint_notifies_only_the_class_advisors(self):
        before = {u.pk: self.mine(u, "staff.complaint").count() for u in (self.both, self.only_b, self.admin)}
        complaint = complaints.submit_complaint(
            self.student, category=ComplaintCategory.objects.active().first(),
            title="Broken chair in lab three", description="Two chairs in lab three are broken.")
        self.assertEqual(self.mine(self.both, "staff.complaint").count(), before[self.both.pk] + 1)
        self.assertEqual(self.mine(self.only_b, "staff.complaint").count(), before[self.only_b.pk])  # other class
        self.assertEqual(self.mine(self.admin, "staff.complaint").count(), before[self.admin.pk])   # not the Super Admin
        note = self.mine(self.both, "staff.complaint").first()
        self.assertIn(complaint.reference, note.title)
        self.client.force_login(self.both)
        response = self.client.post(reverse("notification_open", args=[note.pk]))
        self.assertRedirects(response, reverse("advisor_complaint_detail", args=[complaint.reference]),
                             status_code=303, fetch_redirect_response=False)

    def test_meeting_request_and_voice_notify_the_class_advisors(self):
        day = timezone.localdate() + datetime.timedelta(days=3)
        while day.weekday() == 6:  # university hours: Monday to Saturday (DEC-370)
            day += datetime.timedelta(days=1)
        when = timezone.make_aware(datetime.datetime.combine(day, datetime.time(10, 0)))
        meetings.request_meeting(self.student, reason="Advice on my semester project plan.", preferred_at=when)
        self.assertTrue(self.mine(self.both, "staff.meeting").exists())
        self.assertFalse(self.mine(self.only_b, "staff.meeting").filter(body__startswith=self.student.get_full_name().split()[0]).exists())
        voice.submit(self.student, type="question", text="When is the timetable out?")
        self.assertTrue(self.mine(self.both, "staff.voice").exists())

    @override_settings(ADVISOR_NOTIFICATIONS=False)
    def test_the_setting_turns_it_off(self):
        count = Notification.objects.filter(event_type__startswith="staff.").count()
        complaints.submit_complaint(
            self.student, category=ComplaintCategory.objects.active().first(),
            title="Another broken chair here", description="One more broken chair in lab three.")
        self.assertEqual(Notification.objects.filter(event_type__startswith="staff.").count(), count)
