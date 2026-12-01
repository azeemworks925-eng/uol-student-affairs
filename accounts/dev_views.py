"""
The hidden component gallery (Polish v2): every shared component, in light and dark, for the owner
and later polish sessions. Not linked anywhere. A plain 404 unless DEBUG is True and the signed-in
user is staff, so it never exists in production.
"""

from datetime import timedelta

from django.conf import settings
from django.http import Http404
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET

from . import tones

# The P3b doodle set (DEC-354), in review order (#1, the sign-in student, became the showcase panel): (number, file in includes/doodles/, size, what it is for).
DOODLES = (
    (2, "profile-card", "l", "Registration, Complete your profile"),
    (3, "error", "l", "400 / 403 / 404 / 500"),
    (4, "status-sent", "s", "Received, Waiting, Requested"),
    (5, "status-review", "s", "Under review, Reviewed, Time suggested"),
    (6, "status-done", "s", "Resolved, Answered, Confirmed"),
    (7, "status-closed", "s", "Rejected, Declined, Cancelled"),
    (8, "empty-search", "m", "No results"),
    (9, "empty-nothing", "m", "Nothing yet"),
    (10, "empty-caught-up", "m", "All caught up"),
    (11, "banner-complaints", "s", "Complaints"),
    (12, "banner-issues", "s", "Section issues"),
    (13, "banner-voice", "s", "Student Voice"),
    (14, "banner-meetings", "s", "Meetings"),
    (15, "banner-students", "s", "Students"),
    (16, "banner-staff", "s", "Staff"),
    (17, "banner-crgr", "s", "CR/GR and the picker"),
    (18, "banner-structure", "s", "Academic Structure"),
    (19, "banner-terms", "s", "Academic Terms"),
    (20, "banner-departments", "s", "Departments"),
    (21, "banner-history", "s", "Profile history"),
    (22, "banner-notifications", "s", "Notifications"),
)


@require_GET
def component_gallery(request):
    user = request.user
    if not (settings.DEBUG and user.is_authenticated and user.is_staff):
        raise Http404("Not found.")
    now = timezone.now()
    journey = [
        {"label": "Received", "state": "done", "tone": "received"},
        {"label": "Under Review", "state": "current", "tone": "review"},
        {"label": "Resolved", "state": "upcoming", "tone": "resolved"},
    ]
    resolved = [
        {"label": "Received", "state": "done", "tone": "received"},
        {"label": "Under Review", "state": "done", "tone": "review"},
        {"label": "Resolved", "state": "current", "tone": "resolved"},
    ]
    rejected = [
        {"label": "Received", "state": "done", "tone": "received"},
        {"label": "Under Review", "state": "done", "tone": "review"},
        {"label": "Rejected", "state": "current", "tone": "rejected"},
    ]
    statuses = [
        ("complaint", value, label) for value, label in (("received", "Received"), ("under_review", "Under review"),
                                                         ("resolved", "Resolved"), ("rejected", "Rejected"))
    ] + [
        ("voice", value, label) for value, label in (("waiting", "Waiting"), ("reviewed", "Reviewed"), ("answered", "Answered"))
    ] + [
        ("issue", "support_open", "Open for support"), ("issue", "support_closed", "Support closed"),
    ] + [
        ("meeting", value, label) for value, label in (("requested", "Requested"), ("time_suggested", "Time suggested"),
                                                       ("confirmed", "Confirmed"), ("declined", "Declined"),
                                                       ("cancelled", "Cancelled"), ("past", "Past"))
    ] + [
        ("account", "active", "Active"), ("account", "inactive", "Inactive"),
        ("representation", "represented", "Represented"), ("representation", "awaiting", "Awaiting"),
    ]
    return render(request, "dev/gallery.html", {
        "doodles": DOODLES,
        "now": now,
        "earlier": now - timedelta(days=2),
        "journey": journey,
        "journey_resolved": resolved,
        "journey_rejected": rejected,
        "statuses": statuses,
        "pastels": tones.PASTELS,
        "tones": tones.TONES,
        "voice_types": [("question", "Question"), ("idea", "Idea"), ("feedback", "Feedback")],
        "choices": [("", "All"), ("received", "Received"), ("under_review", "Under review"), ("resolved", "Resolved")],
        "themes": ("light", "dark"),
    })
