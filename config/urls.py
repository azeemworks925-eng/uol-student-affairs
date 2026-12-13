from django.contrib import admin
from django.http import HttpResponseRedirect
from django.templatetags.static import static
from django.urls import include, path

from accounts.dev_views import component_gallery
from accounts.views import admin_login_redirect
from issues.urls import advisor_patterns as issues_advisor, student_patterns as issues_student, super_admin_patterns as issues_super_admin
from meetings.views import meeting_google_calendar, meeting_ics
from meetings.urls import advisor_patterns as meetings_advisor, student_patterns as meetings_student, super_admin_patterns as meetings_super_admin
from voice.urls import advisor_patterns as voice_advisor, student_patterns as voice_student, super_admin_patterns as voice_super_admin

urlpatterns = [
    # Browsers and other clients still ask for /favicon.ico; send them to the UOL mark (DEC-364).
    path("favicon.ico", lambda request: HttpResponseRedirect(static("img/favicon.svg"))),
    # Must precede admin.site.urls: replaces the admin's password login page.
    path("admin/login/", admin_login_redirect, name="admin_login_redirect"),
    path("admin/", admin.site.urls),
    path("accounts/", include("allauth.urls")),
    path("student/complaints/", include("complaints.urls")),
    path("advisor/complaints/", include("complaints.advisor_urls")),
    path("super-admin/people/", include("accounts.people_urls")),
    path("super-admin/academics/", include("academics.urls")),
    path("super-admin/complaints/", include("complaints.admin_urls")),
    path("super-admin/complaint-categories/", include("complaints.category_urls")),
    path("student/voice/", include(voice_student)),
    path("advisor/voice/", include(voice_advisor)),
    path("super-admin/voice/", include(voice_super_admin)),
    path("student/meetings/", include(meetings_student)),
    path("advisor/meetings/", include(meetings_advisor)),
    path("super-admin/meetings/", include(meetings_super_admin)),
    path("student/section-issues/", include(issues_student)),
    path("advisor/collective-issues/", include(issues_advisor)),
    path("super-admin/collective-issues/", include(issues_super_admin)),
    # Google Calendar option A for confirmed meetings, for every role that may see the meeting.
    path("meetings/<int:pk>/google-calendar/", meeting_google_calendar, name="meeting_google_calendar"),
    path("meetings/<int:pk>/calendar.ics", meeting_ics, name="meeting_ics"),
    path("notifications/", include("notifications.urls")),
    # DEBUG-only component gallery (404 otherwise); not linked anywhere.
    path("dev/ui/", component_gallery, name="dev_component_gallery"),
    path("", include("accounts.urls")),
]
