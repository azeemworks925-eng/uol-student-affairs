"""
Batch Advisor notifications (DEC-369, 14 Dec 2026; extends DEC-270).

Before this, only students were notified, so an advisor's bell stayed empty. Now the advisors of
the exact class (batch + semester + section, DEC-205) hear about what a student starts:
- a new complaint, "Still not resolved", a cancellation request;
- a meeting request, or the student accepting or declining a suggested time
  (the meeting's own advisor once one is set, otherwise every advisor of the class);
- a new Student Voice submission;
- a new section issue raised by the CR or GR.

The Super Admin is not notified: the Overview already shows everything. Called inside each
service's transaction, so a rolled-back action leaves no notification. Each notification's source
is the event (or submission) that caused it, so an action notifies each advisor at most once.
Titles carry the reference or the student's first name only, as advisors already see both.
"""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils.text import Truncator

from .services import notify

PREVIEW = 80


def class_advisors(obj):
    """Active Batch Advisors assigned to obj's exact batch + semester + section. None at all when
    ADVISOR_NOTIFICATIONS is off (settings; on by default)."""
    User = get_user_model()
    if not getattr(settings, "ADVISOR_NOTIFICATIONS", True):
        return User.objects.none()
    return (
        User.objects.filter(
            role=User.Role.BATCH_ADVISOR,
            is_active=True,
            advisor_assignments__batch_id=obj.batch_id,
            advisor_assignments__semester_id=obj.semester_id,
            advisor_assignments__section_id=obj.section_id,
        ).distinct()
    )


def _first_name(user):
    name = (user.get_full_name() or "").strip()
    return name.split()[0] if name else "A student"


def complaint_event(event):
    from complaints.models import ComplaintEvent
    Kind = ComplaintEvent.Kind
    titles = {
        Kind.SUBMITTED: "New complaint",
        Kind.STILL_NOT_RESOLVED: "Still not resolved",
        Kind.CANCELLATION_REQUESTED: "Cancellation requested",
    }
    if event.kind not in titles:
        return
    complaint = event.complaint
    for advisor in class_advisors(complaint):
        if advisor.pk == event.actor_id:
            continue
        notify(advisor, event_type="staff.complaint", source=event,
               title=f"{titles[event.kind]}: {complaint.reference}", body=Truncator(complaint.title).chars(PREVIEW),
               target_url_name="advisor_complaint_detail", target_arg=complaint.reference)


def meeting_event(event):
    from meetings.models import MeetingEvent
    Kind = MeetingEvent.Kind
    meeting = event.meeting
    if event.actor_id != meeting.student_id:
        return  # only what the student does
    titles = {
        Kind.REQUESTED: "New meeting request",
        Kind.ACCEPTED: "Suggested time accepted",
        Kind.DECLINED: "Suggested time declined",
        Kind.CANCELLED: "Meeting cancelled by the student",
    }
    if event.kind not in titles:
        return
    if not getattr(settings, "ADVISOR_NOTIFICATIONS", True):
        return
    recipients = [meeting.advisor] if meeting.advisor_id and meeting.advisor.is_active else list(class_advisors(meeting))
    for advisor in recipients:
        notify(advisor, event_type="staff.meeting", source=event,
               title=titles[event.kind], body=f"{_first_name(meeting.student)}: {Truncator(meeting.reason).chars(PREVIEW)}",
               target_url_name="advisor_meeting_detail", target_arg=str(meeting.pk))


def voice_submission(submission):
    for advisor in class_advisors(submission):
        notify(advisor, event_type="staff.voice", source=submission,
               title=f"New {submission.get_type_display().lower()} in Student Voice",
               body=Truncator(submission.text).chars(PREVIEW),
               target_url_name="advisor_voice_detail", target_arg=str(submission.pk))


def issue_published(issue, event):
    for advisor in class_advisors(issue):
        notify(advisor, event_type="staff.issue", source=event, title=f"New section issue: {issue.reference}",
               body=Truncator(issue.title).chars(PREVIEW),
               target_url_name="advisor_issue_detail", target_arg=issue.reference)
