"""How meetings appear: lists, the overlap warning, the Google Calendar link, the month view and
Student Home updates. All ordering uses dsa.sorting.merge_sort."""

import calendar
import re
from datetime import date, datetime, time, timedelta
from datetime import timezone as dt_timezone
from urllib.parse import urlencode

from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from django.utils.text import Truncator

from accounts import tones

from complaints.presentation import HOME_UPDATE_LIMIT, StudentUpdate
from dsa.intervals import assign_lanes, overlaps_with
from dsa.sorting import merge_sort
from notifications.models import Notification
from voice.presentation import student_home_updates as complaint_and_voice_updates

from .models import Meeting, MeetingEvent

Status = Meeting.Status
Kind = MeetingEvent.Kind

# The one status colour map (accounts.tones; docs/POLISH_V2.md).
STATUS_TONES = tones.MEETING
GOOGLE_CALENDAR_URL = "https://calendar.google.com/calendar/render"
MONTH_PATTERN = re.compile(r"(\d{4})-(\d{2})")
FIRST_YEAR, LAST_YEAR = 2000, 2100


def local_datetime(day, at):
    """A date and a time entered in the portal's time zone (Asia/Karachi), as an aware datetime."""
    return timezone.make_aware(datetime.combine(day, at), timezone.get_default_timezone())


def _day_start(day):
    return local_datetime(day, time.min)


# --- Lists -----------------------------------------------------------------------------------

CALENDAR_DETAILS = "UOL Student Affairs meeting. The portal has the latest status."


def calendar_title(meeting, viewer):
    """"Meeting with <the other person>": the advisor for the student, the student for staff."""
    other = meeting.advisor if viewer.pk == meeting.student_id else meeting.student
    return f"Meeting with {other.get_full_name()}"


def _utc(moment):
    return moment.astimezone(dt_timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def google_calendar_url(meeting, viewer):
    """A prefilled Google Calendar "new event" link (option A: no Calendar API). The private
    reason is left out because the link goes to Google."""
    return f"{GOOGLE_CALENDAR_URL}?" + urlencode({
        "action": "TEMPLATE",
        "text": calendar_title(meeting, viewer),
        "dates": f"{_utc(meeting.starts_at)}/{_utc(meeting.ends_at)}",
        "details": CALENDAR_DETAILS,
        "location": meeting.location,
    })


def _ics_text(value):
    """Escape a text value for an iCalendar file (RFC 5545, 3.3.11)."""
    value = value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return value.replace("\r\n", "\\n").replace("\n", "\\n")


def ics_calendar(meeting, viewer, now=None):
    """The meeting as a one-event .ics file, for any calendar app. Like the Google link, it leaves
    the private reason out."""
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//UOL Student Affairs//Meetings//EN", "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH", "BEGIN:VEVENT",
        f"UID:meeting-{meeting.pk}@uol-student-affairs",
        f"DTSTAMP:{_utc(now or timezone.now())}",
        f"DTSTART:{_utc(meeting.starts_at)}",
        f"DTEND:{_utc(meeting.ends_at)}",
        f"SUMMARY:{_ics_text(calendar_title(meeting, viewer))}",
        f"LOCATION:{_ics_text(meeting.location)}",
        f"DESCRIPTION:{_ics_text(CALENDAR_DETAILS)}",
        "END:VEVENT", "END:VCALENDAR",
    ]
    return "\r\n".join(lines) + "\r\n"


def decorate(meetings, viewer=None, now=None):
    """Add what the templates need. `viewer` is left out for read-only oversight."""
    now = now or timezone.now()
    for meeting in meetings:
        meeting.tone = STATUS_TONES[meeting.status]
        meeting.has_started = meeting.starts_at is not None and meeting.starts_at <= now
        # Option A: both links go through permission-checked views (meetings.views.meeting_google_calendar
        # and meeting_ics), which 404 for anyone who may not see the meeting.
        has_links = viewer is not None and meeting.is_confirmed and not meeting.has_started  # no "Add to calendar" for the past
        meeting.calendar_url = reverse("meeting_google_calendar", args=[meeting.pk]) if has_links else ""
        meeting.ics_url = reverse("meeting_ics", args=[meeting.pk]) if has_links else ""
    return meetings


def by_start(meetings):
    return merge_sort(meetings, key=lambda m: (m.when, m.pk))


def latest_first(meetings):
    return merge_sort(meetings, key=lambda m: (m.when, m.pk), reverse=True)


def is_upcoming(meeting, now):
    """Open requests and suggestions, and confirmed meetings that have not ended."""
    if meeting.is_requested or meeting.is_time_suggested:
        return True
    return meeting.is_confirmed and meeting.ends_at > now


def split_upcoming(meetings, now=None):
    now = now or timezone.now()
    upcoming = [m for m in meetings if is_upcoming(m, now)]
    closed = [m for m in meetings if not is_upcoming(m, now)]
    return by_start(upcoming), latest_first(closed)


def day_label(day, today):
    if day < today:
        return "Earlier"
    if day == today:
        return "Today"
    if day == today + timedelta(days=1):
        return "Tomorrow"
    return f"{day:%A} {day.day} {day:%B}"


def group_by_day(ordered, today=None):
    """Consecutive meetings of a start-sorted list, grouped under Today, Tomorrow or their date."""
    today = today or timezone.localdate()
    groups = []
    for meeting in ordered:
        label = day_label(timezone.localtime(meeting.when).date(), today)
        if not groups or groups[-1]["label"] != label:
            groups.append({"label": label, "meetings": []})
        groups[-1]["meetings"].append(meeting)
    return groups


# --- Overlap warning -------------------------------------------------------------------------

def overlap_warnings(advisor, starts_at, duration, exclude_pk=None):
    """One sentence for each of the advisor's Confirmed meetings that day overlapping this time."""
    day = timezone.localtime(starts_at).date()
    same_day = Meeting.objects.select_related("student").filter(
        advisor=advisor, status=Status.CONFIRMED,
        starts_at__gte=_day_start(day), starts_at__lt=_day_start(day + timedelta(days=1)),
    ).exclude(pk=exclude_pk).order_by()
    others = [(m.starts_at, m.ends_at, m) for m in same_day]
    target = (starts_at, starts_at + timedelta(minutes=duration), None)
    warnings = []
    for start, end, meeting in overlaps_with(target, others):
        warnings.append(
            f"You already have a meeting from {timezone.localtime(start):%H:%M} to "
            f"{timezone.localtime(end):%H:%M} with {meeting.student.get_full_name()}."
        )
    return warnings


def overlap_token(starts_at, duration):
    """Identifies the exact time the advisor was warned about, so changing it warns again."""
    return f"{starts_at:%Y%m%d%H%M}-{duration}"


# --- Calendar: month and week (Polish v2 "Meetings") ------------------------------------------

# The status pills above the calendar. Declined and Cancelled are hidden until switched on.
CALENDAR_STATUSES = (Status.REQUESTED, Status.TIME_SUGGESTED, Status.CONFIRMED, Status.DECLINED, Status.CANCELLED)
DEFAULT_SHOWN = (Status.REQUESTED, Status.TIME_SUGGESTED, Status.CONFIRMED)
PENDING = (Status.REQUESTED, Status.TIME_SUGGESTED)  # drawn dashed: not agreed yet
CHIP_LIMIT = 3  # chips in one month cell; the rest are "+N more"


def parse_shown(value):
    """The statuses shown, from "?show=requested,confirmed". Missing or invalid: the default."""
    chosen = [status for status in CALENDAR_STATUSES if status in (value or "").split(",")]
    return tuple(chosen) or DEFAULT_SHOWN


def _calendar_query(position, shown):
    """The query of a calendar link, for example "?month=2026-12&show=confirmed,declined".
    `show` is left out when it is the default."""
    params = dict(position)
    if set(shown) != set(DEFAULT_SHOWN):
        params["show"] = ",".join(shown)
    return f"?{urlencode(params)}" if params else "?"


def status_pills(position, shown):
    """One toggle pill per status (on: in its colour), each a link that switches it on or off,
    and the Reset link when the choice is not the default."""
    pills = []
    for status in CALENDAR_STATUSES:
        toggled = tuple(s for s in CALENDAR_STATUSES if (s in shown) != (s == status))
        pills.append({"label": Status(status).label, "tone": STATUS_TONES[status], "on": status in shown,
                      "url": _calendar_query(position, toggled or DEFAULT_SHOWN)})
    changed = len(set(shown) ^ set(DEFAULT_SHOWN))  # statuses switched away from the default
    return {"pills": pills, "reset_url": _calendar_query(position, DEFAULT_SHOWN) if changed else "", "reset_count": changed}


def _in_range(visible, first, end, shown):
    """Shown meetings whose agreed time (or, for a request, the preferred time) is in [first, end)."""
    agreed = Q(starts_at__gte=_day_start(first), starts_at__lt=_day_start(end))
    preferred = Q(starts_at__isnull=True, preferred_at__gte=_day_start(first), preferred_at__lt=_day_start(end))
    return list(visible.filter(agreed | preferred, status__in=shown).select_related("student", "advisor").order_by())


def _chip(meeting):
    meeting.is_pending = meeting.status in PENDING
    meeting.local_when = timezone.localtime(meeting.when)
    return meeting


def parse_month(value, today):
    """(year, month) from "YYYY-MM". Anything invalid means the current month."""
    match = MONTH_PATTERN.fullmatch(value or "")
    if match:
        year, month = int(match.group(1)), int(match.group(2))
        if FIRST_YEAR <= year <= LAST_YEAR and 1 <= month <= 12:
            return year, month
    return today.year, today.month


def _shift(year, month, step):
    index = year * 12 + (month - 1) + step
    return index // 12, index % 12 + 1


def build_month(visible, month_value, show_value, viewer=None, *, for_student=False):
    """The month grid (Python's calendar module, Monday first): status-coloured chips per day,
    at most CHIP_LIMIT then "+N more", today circled, and the month's agenda for phones."""
    today = timezone.localdate()
    year, month = parse_month(month_value, today)
    shown = parse_shown(show_value)
    weeks = calendar.Calendar(firstweekday=0).monthdatescalendar(year, month)
    first, last = weeks[0][0], weeks[-1][-1]
    meetings = by_start(_in_range(visible, first, last + timedelta(days=1), shown))
    decorate(meetings, viewer)
    list_display(meetings, for_student=for_student)
    by_day = {}
    for meeting in meetings:
        by_day.setdefault(timezone.localtime(meeting.when).date(), []).append(_chip(meeting))

    grid = [[{
        "date": day, "in_month": day.month == month, "is_today": day == today,
        "meetings": by_day.get(day, []), "chips": by_day.get(day, [])[:CHIP_LIMIT],
        "more": max(0, len(by_day.get(day, [])) - CHIP_LIMIT),
    } for day in week] for week in weeks]
    current = f"{year:04d}-{month:02d}"
    previous, following = _shift(year, month, -1), _shift(year, month, 1)
    return {
        "title": date(year, month, 1),
        "weekdays": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "weeks": grid,
        "agenda": [{"date": day, "meetings": items} for day, items in sorted(by_day.items()) if day.month == month],
        "previous": _calendar_query({"month": f"{previous[0]:04d}-{previous[1]:02d}"}, shown),
        "next": _calendar_query({"month": f"{following[0]:04d}-{following[1]:02d}"}, shown),
        "today": _calendar_query({}, shown),
        "is_current": (year, month) == (today.year, today.month),
        "status": status_pills({"month": current}, shown),
    }


WEEK_PATTERN = re.compile(r"(\d{4})-W(\d{2})")
DAY_START, DAY_END = 8 * 60, 18 * 60  # 08:00 to 18:00, extended to fit
GRID_MINUTES = 5  # one CSS grid row
SLOT_MINUTES = 30  # one labelled time row
REQUEST_MINUTES = 30  # a request has no length yet: drawn as half an hour at the preferred time


def iso_week(day):
    year, week, _weekday = day.isocalendar()
    return f"{year:04d}-W{week:02d}"


def parse_week(value, today):
    """The Monday of "YYYY-Www". Anything invalid means the current week."""
    match = WEEK_PATTERN.fullmatch(value or "")
    if match and FIRST_YEAR <= int(match.group(1)) <= LAST_YEAR:
        try:
            return date.fromisocalendar(int(match.group(1)), int(match.group(2)), 1)
        except ValueError:
            pass
    return today - timedelta(days=today.weekday())


def _minutes(moment):
    local = timezone.localtime(moment)
    return local.hour * 60 + local.minute


def build_week(visible, week_value, day_value, show_value, viewer=None, *, for_student=False):
    """Monday to Sunday with half-hour rows. Each meeting is placed by its start and sized by its
    length; overlapping meetings sit side by side (dsa.intervals.assign_lanes)."""
    today = timezone.localdate()
    monday = parse_week(week_value, today)
    shown = parse_shown(show_value)
    days = [monday + timedelta(days=offset) for offset in range(7)]
    meetings = by_start(_in_range(visible, days[0], days[-1] + timedelta(days=1), shown))
    decorate(meetings, viewer)
    list_display(meetings, for_student=for_student)

    first, last = DAY_START, DAY_END
    by_day = {day: [] for day in days}
    for meeting in meetings:
        start = _minutes(meeting.when)
        end = min(start + (meeting.duration_minutes or REQUEST_MINUTES), 24 * 60)
        first = min(first, start - start % SLOT_MINUTES)
        last = max(last, end + (-end % SLOT_MINUTES))
        by_day[timezone.localtime(meeting.when).date()].append((start, end, _chip(meeting)))
    try:
        selected = date.fromisoformat(day_value or "")
    except ValueError:
        selected = None
    if selected not in by_day:
        selected = today if today in by_day else monday

    current = iso_week(monday)
    columns = []
    for day in days:
        items = []
        for (start, end, meeting), lane, lanes in assign_lanes(by_day[day]):
            span = max(1, -((start - end) // GRID_MINUTES))
            items.append({"meeting": meeting, "row": (start - first) // GRID_MINUTES + 1, "span": span,
                          "lane": lane, "lanes": lanes, "compact": lanes > 1 or span < SLOT_MINUTES // GRID_MINUTES})
        columns.append({
            "date": day, "items": items, "is_today": day == today, "is_selected": day == selected,
            "lanes": max((item["lanes"] for item in items), default=1),
            "query": _calendar_query({"week": current, "day": day.isoformat()}, shown),
        })
    slots = [{"label": f"{minute // 60:02d}:{minute % 60:02d}", "row": (minute - first) // GRID_MINUTES + 1,
              "span": SLOT_MINUTES // GRID_MINUTES} for minute in range(first, last, SLOT_MINUTES)]
    return {
        "monday": monday, "sunday": days[-1], "days": columns, "slots": slots,
        "title": f"{monday.day} {monday:%b} – {days[-1].day} {days[-1]:%b %Y}",
        "rows": (last - first) // GRID_MINUTES, "first_minute": first, "last_minute": last,
        "previous": _calendar_query({"week": iso_week(monday - timedelta(days=7))}, shown),
        "next": _calendar_query({"week": iso_week(monday + timedelta(days=7))}, shown),
        "today": _calendar_query({}, shown),
        "is_current": monday <= today <= days[-1],
        "has_meetings": bool(meetings),
        "status": status_pills({"week": current}, shown),
    }


def meeting_stats(meetings):
    """The stat cards of a meetings list, from what this user can see within the page's other
    filters. Each is a filter tab that sets the status."""
    rows = list(meetings)
    return [
        {"value": sum(1 for m in rows if m.status == status), "label": label, "icon": icon,
         "tone": STATUS_TONES[status], "param": "status", "filter": status}
        for status, label, icon in ((Status.REQUESTED, "Requested", "inbox"), (Status.TIME_SUGGESTED, "Time suggested", "clock"),
                                    (Status.CONFIRMED, "Confirmed", "calendar"))
    ]


def list_display(meetings, *, for_student=False, show_cohort=False):
    """What a meeting row or card shows: who it is with, when (or the preferred time) and where."""
    for meeting in meetings:
        when = timezone.localtime(meeting.when)
        moment = f"{when:%a} {when.day} {when:%b}, {when:%H:%M}"
        if meeting.starts_at is None:
            parts = [f"Preferred: {moment}"]
        else:
            parts = [moment, f"{meeting.duration_minutes} min", meeting.location]
        if for_student:
            meeting.with_name = meeting.advisor.get_full_name() if meeting.advisor else "Your Batch Advisor"
            parts.insert(0, meeting.with_name)
        else:
            meeting.with_name = meeting.student.get_full_name()
        if show_cohort:
            parts.append(f"{meeting.section.name} · S{meeting.semester.number}")
        meeting.secondary = " · ".join(part for part in parts if part)
    return meetings


# --- Student Home ----------------------------------------------------------------------------

HOME_KINDS = (Kind.CONFIRMED, Kind.SCHEDULED, Kind.SUGGESTED, Kind.DECLINED, Kind.CANCELLED)
HOME_TEXT = {
    Kind.CONFIRMED: ("Meeting confirmed", "Your meeting is confirmed."),
    Kind.SCHEDULED: ("Meeting scheduled", "Your Batch Advisor scheduled a meeting."),
    Kind.SUGGESTED: ("New time suggested", "Your Batch Advisor suggested a meeting time."),
    Kind.DECLINED: ("Meeting declined", "Your meeting request was declined."),
    Kind.CANCELLED: ("Meeting cancelled", "Your meeting was cancelled."),
}


def meeting_updates(student, limit=HOME_UPDATE_LIMIT):
    """The student's latest advisor actions on their meetings, newest first."""
    events = list(
        MeetingEvent.objects.filter(meeting__student=student, kind__in=HOME_KINDS)
        .exclude(actor=student).select_related("meeting").order_by()
    )
    latest = merge_sort(events, key=lambda e: (e.created_at, e.pk), reverse=True)[:limit]
    unread = set(
        Notification.objects.filter(
            recipient=student, source_type=MeetingEvent._meta.label_lower,
            source_id__in=[e.pk for e in latest], read_at__isnull=True,
        ).values_list("source_id", flat=True)
    )
    updates = []
    for event in latest:
        meeting = event.meeting
        label, headline = HOME_TEXT[event.kind]
        updates.append(StudentUpdate(
            reference="Meeting", complaint_title=Truncator(meeting.reason).chars(60), headline=headline,
            label=label, status=meeting.status, status_label=meeting.get_status_display(),
            tone=STATUS_TONES[meeting.status], when=event.created_at,
            url=reverse("student_meeting_detail", args=[meeting.pk]), is_new=event.pk in unread,
        ))
    return updates


def student_home_updates(student, limit=HOME_UPDATE_LIMIT):
    """Complaint, Student Voice and meeting updates merged, newest first, at most `limit`."""
    combined = [*complaint_and_voice_updates(student, limit), *meeting_updates(student, limit)]
    return merge_sort(combined, key=lambda update: update.when, reverse=True)[:limit]


# --- Detail page -------------------------------------------------------------------------------

EVENT_TONES = {
    Kind.REQUESTED: tones.RECEIVED, Kind.SCHEDULED: tones.RESOLVED, Kind.SUGGESTED: tones.REVIEW,
    Kind.CONFIRMED: tones.RESOLVED, Kind.ACCEPTED: tones.RESOLVED, Kind.DECLINED: tones.REJECTED,
    Kind.CANCELLED: tones.REJECTED,
}
NOTE_LABELS = {Kind.SUGGESTED: "Note", Kind.DECLINED: "Reason", Kind.CANCELLED: "Reason"}


def status_journey(meeting, events):
    """Requested (or Scheduled) → Time suggested (when one was) → Confirmed, or Declined /
    Cancelled, marking where the meeting is now."""
    kinds = {event.kind for event in events}
    steps = [("Requested" if Kind.REQUESTED in kinds or meeting.preferred_at else "Scheduled", tones.RECEIVED)]
    if Kind.SUGGESTED in kinds or meeting.is_time_suggested:
        steps.append(("Time suggested", tones.REVIEW))
    if meeting.status == Status.DECLINED:
        steps.append(("Declined", tones.REJECTED))
    else:
        if meeting.status != Status.CANCELLED or kinds & {Kind.CONFIRMED, Kind.ACCEPTED, Kind.SCHEDULED}:
            steps.append(("Confirmed", tones.RESOLVED))
        if meeting.status == Status.CANCELLED:
            steps.append(("Cancelled", tones.REJECTED))
    labels = [label for label, _tone in steps]
    current = {Status.REQUESTED: 0, Status.TIME_SUGGESTED: labels.index("Time suggested") if "Time suggested" in labels else 0,
               Status.CONFIRMED: labels.index("Confirmed") if "Confirmed" in labels else 0}.get(meeting.status, len(steps) - 1)
    return [{"label": label, "tone": tone, "state": "done" if i < current else "current" if i == current else "upcoming"}
            for i, (label, tone) in enumerate(steps)]


def timeline(events, *, staff):
    """The meeting's history, toned by event. Students see staff by role; staff see names."""
    return [{
        "title": event.get_kind_display(), "when": event.created_at, "tone": EVENT_TONES.get(event.kind, tones.NEUTRAL),
        "by": event.actor.get_full_name() if staff or event.actor.is_student else event.actor.get_role_display(),
        "message": event.note, "message_label": NOTE_LABELS.get(event.kind, "Note"),
    } for event in events]
