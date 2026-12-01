from urllib.parse import urlencode

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.http import HttpResponseRedirect, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_GET, require_http_methods

from complaints.analytics import build_overview
from complaints.workspace import advisor_cohort_counts, cohort_value
from complaints.presentation import current_post
from issues.presentation import section_board
from meetings.presentation import student_home_updates

from .dashboards import advisor_dashboard, student_dashboard, super_admin_dashboard
from .forms import GenderForm, StudentRegistrationForm
from .identity import department_for_email, extract_sap_id, inactive_department_for_email
from .models import StudentProfile, User
from .people_forms import NameForm
from .people_views import apply_service_error
from .permissions import batch_advisor_required, student_required, super_admin_required
from .presentation import hello, personal_summary
from .search import quick_search, suggestions
from .services import AlreadyRegistered, register_student, set_account_name, set_student_gender

ROLE_HOME_URL_NAMES = {
    User.Role.STUDENT: "student_home",
    User.Role.BATCH_ADVISOR: "advisor_home",
    User.Role.SUPER_ADMIN: "super_admin_home",
}


def home(request):
    """Signed-out visitors see the landing page; everyone else goes to their role's area.
    There is no role selector (DEC-200)."""
    if not request.user.is_authenticated:
        if request.session_timed_out:  # the sign-in page explains what happened
            return redirect("account_login")
        return render(request, "accounts/landing.html")
    return redirect(ROLE_HOME_URL_NAMES[request.user.role])


@student_required
@require_http_methods(["GET", "POST"])
def student_register(request):
    if StudentProfile.objects.filter(user=request.user).exists():
        # Registration is one-time; corrections are made by the Super Admin (DEC-202).
        return redirect("home")

    form = StudentRegistrationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            register_student(request.user, **form.cleaned_data)
        except (IntegrityError, AlreadyRegistered):
            # A concurrent submission registered first (seen under the locks, or kept out by the
            # one-profile-per-user constraint), so the student is already registered.
            pass
        except ValidationError as error:
            # An entry was deactivated after the form was shown (checked under the cohort lock).
            form.add_error(None, error.messages)
            return render(request, "accounts/register.html",
                          {"form": form, "sap_id": extract_sap_id(request.user.email)}, status=400)
        return redirect("home")
    return render(request, "accounts/register.html", {"form": form, "sap_id": extract_sap_id(request.user.email)})


@student_required
@require_http_methods(["GET", "POST"])
def student_complete_profile(request):
    """Complete your profile (P4b, DEC-351): the gender a student registered before P4b still
    owes. The middleware sends them here before any other student page; once set, it's gone."""
    profile = StudentProfile.objects.filter(user=request.user).first()
    if profile is None:
        return redirect("student_register")
    if profile.gender:
        return redirect("home")
    form = GenderForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            set_student_gender(profile, form.cleaned_data["gender"], actor=request.user)
        except ValidationError as error:
            apply_service_error(form, error)
        else:
            return redirect("home")
    return render(request, "accounts/complete_profile.html", {"form": form}, status=400 if form.errors else 200)


@student_required
def student_home(request):
    profile = request.user.student_profile
    # The student's latest staff updates: complaint status changes and responses, Student Voice
    # answers and replies, and meeting updates, merged newest first.
    updates = student_home_updates(request.user)
    return render(request, "accounts/student_home.html", {
        "profile": profile,
        "today": timezone.localdate(),
        "hello": hello(request.user),
        "post": current_post(request.user),
        "summary": personal_summary([update.headline for update in updates]),
        "updates": updates,
        "dashboard": student_dashboard(request.user),
        "board": section_board(request.user),
    })


@batch_advisor_required
def advisor_home(request):
    assignments = list(request.user.advisor_assignments.select_related("batch", "semester", "section"))
    workspace = reverse("advisor_complaints")
    counts = advisor_cohort_counts(request.user)
    for a in assignments:
        value = cohort_value(a.batch_id, a.semester_id, a.section_id)
        # P3-8: each cohort bar opens the complaints workspace filtered to this exact cohort.
        a.complaints_url = f"{workspace}?{urlencode({'cohort': value})}"
        a.counts = counts.get(value, {"open": 0, "resolved_recently": 0, "total": 0})
    return render(request, "accounts/advisor_home.html", {
        "assignments": assignments,
        "today": timezone.localdate(),
        "hello": hello(request.user),
        "dashboard": advisor_dashboard(request.user, assignments),
    })


@super_admin_required
def super_admin_home(request):
    analytics = build_overview(request.user)
    return render(request, "accounts/super_admin_home.html", {
        "analytics": analytics,
        "dashboard": super_admin_dashboard(request.user, analytics),
        "today": timezone.localdate(),
        "hello": hello(request.user),
        "terms_url": reverse("super_admin_terms"),
    })


@login_required
@require_GET
def quick_search_view(request):
    """Top-bar search, scoped by accounts.search to what this user can already see. With
    ?format=json it answers the typeahead (accounts.search.suggestions)."""
    if request.GET.get("format") == "json":
        return JsonResponse(suggestions(request.user, request.GET.get("q")))
    results = quick_search(request.user, request.GET.get("q"))
    if results.jump_url:
        return redirect(results.jump_url)
    return render(request, "accounts/search.html", {"results": results})


def admin_login_redirect(request):
    """The Django admin has no password login: send it to the shared Google login page."""
    next_url = request.GET.get("next") or reverse("admin:index")
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = reverse("admin:index")
    return HttpResponseRedirect(f"{reverse('account_login')}?{urlencode({'next': next_url})}")


def _account_department(user):
    """The department shown (locked) on the Edit name page: a student's from their profile, a
    staff member's from their email (DEC-348), or nothing for a demo address."""
    if user.is_student:
        profile = StudentProfile.objects.filter(user=user).first()
        return profile.department if profile else ""
    department = department_for_email(user.email) or inactive_department_for_email(user.email)
    return department.name if department else ""


@login_required
@require_http_methods(["GET", "POST"])
def account_name(request):
    """Edit name, for every user (DEC-348): one field, only for the signed-in user's own
    account (there is no id in the URL). Email, role and department are shown and locked.
    The change is audited through services.set_account_name."""
    user = request.user
    form = NameForm(request.POST if request.method == "POST" else None, initial={"full_name": user.full_name})
    if request.method == "POST" and form.is_valid():
        try:
            set_account_name(user, form.cleaned_data["full_name"], actor=user)
        except ValidationError as error:
            apply_service_error(form, error)
        else:
            messages.success(request, "Your name was updated.")
            return redirect("account_name")
    return render(request, "accounts/account_name.html", {
        "form": form,
        "department": _account_department(user),
        "tips": ["Use the name people know you by", "Your email and role can't be changed here"],
    }, status=400 if form.errors else 200)
