"""
Student complaint pages (Complaints Part 2): submit, My Submissions (DEC-031) and details.

Views stay thin:
- access: `student_required` (signed-in, active student; unregistered students are sent
  to registration by accounts.middleware) and, for one complaint, `get_visible_complaint`,
  which returns 404 for anything that is not the student's own;
- changes: only through complaints.services, which re-check ownership and the rules;
- the student and the cohort always come from the signed-in account, never from the form.
"""

from urllib.parse import urlencode

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Max, Q
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.permissions import student_required
from accounts.presentation import PILL_LIMIT, cohort_key, pill_choices, varies
from accounts.tones import category_pastel

from . import services
from .forms import CancellationRequestForm, ComplaintSubmissionForm, FurtherInformationForm, StillNotResolvedForm
from .models import Complaint, ComplaintCategory
from .ordering import DEFAULT_SORT, STUDENT_SORTS, clean_sort, sort_complaints
from .permissions import get_visible_complaint, visible_complaints
from .presentation import (has_cancellation_request, list_display, status_journey, status_stats, status_tone,
                           student_timeline)

PAGE_SIZE = 10
LIST_PARAMS = ("q", "status", "category", "sort", "page")
Status = Complaint.Status
OPEN_STATUSES = (Status.RECEIVED, Status.UNDER_REVIEW)


def _apply_service_errors(form, error):
    """Show a service ValidationError on the form: on its field if the form has one."""
    if hasattr(error, "error_dict"):
        for field, field_errors in error.error_dict.items():
            form.add_error(field if field in form.fields else None, field_errors)
    else:
        form.add_error(None, error)


def _field_errors(form, error):
    """Whether a service error belongs to one of the form's fields."""
    return hasattr(error, "error_dict") and any(field in form.fields for field in error.error_dict)


def _similar_complaints(student, title):
    """For the non-blocking duplicate check (DEC-225): the student's own open complaints with a
    similar title, from services.possible_duplicates (dsa.edit_distance). Never anyone else's."""
    return [
        {"reference": c.reference, "title": c.title, "url": reverse("student_complaint_detail", args=[c.reference]),
         "status_label": c.get_status_display(), "tone": status_tone(c.status)}
        for c in services.possible_duplicates(student, title)
    ]


COMPLAINT_TIPS = ["One concern per complaint", "Say what happened and when", "Say what would fix it"]


def _similar_context(student, title):
    return {"matches": _similar_complaints(student, title), "noun": "complaints", "tips": COMPLAINT_TIPS}


@student_required
@require_GET
def complaint_similar(request):
    """The form's side card while the student types a title: an HTML fragment, scoped exactly like
    the duplicate warning (the student's own open complaints). It changes nothing."""
    title = request.GET.get("title", "")[:Complaint._meta.get_field("title").max_length]
    return render(request, "includes/ui/similar.html", _similar_context(request.user, title))


@student_required
@require_http_methods(["GET", "POST"])
def complaint_new(request):
    # Bind on every POST: an entirely empty POST is a falsey QueryDict, and must still be
    # validated so the required-field errors are shown.
    form = ComplaintSubmissionForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            complaint = services.submit_complaint(
                request.user,
                category=data["category"],
                subcategory=data["subcategory"],
                title=data["title"],
                description=data["description"],
            )
        except ValidationError as error:
            _apply_service_errors(form, error)
        else:
            messages.success(request, f"Your complaint was submitted. Its reference is {complaint.reference}.", extra_tags="moment")
            return redirect("student_complaint_detail", reference=complaint.reference)
    categories = form.fields["category"].queryset
    form.fields["title"].widget.attrs["data-similar-url"] = reverse("student_complaint_similar")
    return render(request, "complaints/student/new.html", {
        "form": form,
        "category_pills": (pill_choices(form["category"], lambda value: category_pastel(value.instance))
                           if len(categories) <= PILL_LIMIT else None),
        # After a failed submit the similar complaints are already there, even without JavaScript.
        **_similar_context(request.user, request.POST.get("title", "") if form.is_bound else ""),
    })


STATUS_TABS = [("", "All"), ("open", "Open"), *Status.choices]


@student_required
def complaint_list(request):
    """Complaints (the sidebar's name; DEC-031's "My Submissions"): the student's own only."""
    status = request.GET.get("status", "")
    if status not in dict(STATUS_TABS):
        status = ""
    sort = clean_sort(request.GET.get("sort"), STUDENT_SORTS)
    own = visible_complaints(request.user)
    query = " ".join(request.GET.get("q", "").split())[:100]
    categories = list(ComplaintCategory.objects.filter(pk__in=own.order_by().values("category_id")).order_by("position", "name"))
    category = request.GET.get("category", "")
    if category not in {str(c.pk) for c in categories}:
        category = ""
    # Every filter but the status: the stat cards count within it (Polish v2 "Filters & reset").
    narrowed = own.filter(category_id=int(category)) if category else own
    if query:
        narrowed = narrowed.filter(Q(reference__icontains=query) | Q(title__icontains=query))
    if status == "open":
        complaints = narrowed.filter(status__in=OPEN_STATUSES)
    else:
        complaints = narrowed.filter(status=status) if status else narrowed
    complaints = (complaints.select_related("category", "batch", "semester", "section")
                  .annotate(last_activity=Max("events__created_at"), event_count=Count("events")).order_by())
    # Filtered in the database, merge-sorted in Python (dsa.sorting), then paginated.
    page = Paginator(sort_complaints(list(complaints), sort), PAGE_SIZE).get_page(request.GET.get("page"))
    list_display(page.object_list, show_cohort=varies(page.object_list, cohort_key))
    state = _student_list_state(request.GET)
    category_choices = [("", "All categories")] + [(str(c.pk), c.name) for c in categories]
    return render(request, "complaints/student/list.html", {
        "page": page,
        "query": query,
        "status_tabs": STATUS_TABS,
        "category_choices": category_choices,
        "sort": sort,
        "sorts": STUDENT_SORTS,
        "current": {"status": status, "category": category, "sort": sort if sort != DEFAULT_SORT else ""},
        "has_filters": bool(status or category or query),
        "list_keys": LIST_PARAMS,
        "list_defaults": {"sort": DEFAULT_SORT},
        "filter_specs": [("q", "Search", None), ("category", "Category", category_choices), ("sort", "Sort", STUDENT_SORTS)],
        "query_suffix": f"?{state}" if state else "",
        "search_hidden": [(k, request.GET[k]) for k in ("status", "category", "sort") if request.GET.get(k)],
        "stats": status_stats(narrowed, param="status"),
        "total": own.count(),
    })


def _student_list_state(params):
    """The list's search, filters, sort and page, carried to a complaint and back."""
    return urlencode([(key, params[key]) for key in LIST_PARAMS if params.get(key)])


def _render_detail(request, complaint, status=200, **forms):
    is_open = complaint.status in OPEN_STATUSES
    list_state = _student_list_state(request.GET)
    cancellation_requested = has_cancellation_request(complaint)
    context = {
        "complaint": complaint,
        "tone": status_tone(complaint.status),
        "journey": status_journey(complaint),
        "timeline": student_timeline(complaint),  # students keep oldest first (P3-7)
        "last_activity": complaint.events.aggregate(latest=Max("created_at"))["latest"],
        "back_url": reverse("student_complaints") + (f"?{list_state}" if list_state else ""),
        "information_form": forms.get("information_form") or FurtherInformationForm(),
        "still_form": forms.get("still_form") or StillNotResolvedForm(),
        "cancel_form": forms.get("cancel_form") or CancellationRequestForm(),
        "can_mark_still_not_resolved": complaint.status == Status.RESOLVED,
        # Shown for open complaints until a request is recorded. What happens to a request
        # is OPEN (O28); this page only records it.
        "can_request_cancellation": is_open and not cancellation_requested,
        "cancellation_requested": cancellation_requested,
        "open_panel": forms.get("open_panel", ""),
    }
    return render(request, "complaints/student/detail.html", context, status=status)


@student_required
def complaint_detail(request, reference):
    return _render_detail(request, get_visible_complaint(request.user, reference))


def _student_action(request, reference, form_class, form_key, action, success_message):
    complaint = get_visible_complaint(request.user, reference)
    form = form_class(request.POST)
    if form.is_valid():
        try:
            action(request.user, complaint, *form.cleaned_data.values())
        except ValidationError as error:
            if not _field_errors(form, error):
                # The complaint's state does not allow this (for example, "Still not resolved"
                # on a complaint that is not Resolved): say so on the page, change nothing.
                messages.error(request, " ".join(error.messages))
                return redirect("student_complaint_detail", reference=complaint.reference)
            _apply_service_errors(form, error)
        else:
            messages.success(request, success_message)
            return redirect("student_complaint_detail", reference=complaint.reference)
    complaint.refresh_from_db()
    return _render_detail(request, complaint, status=400, **{form_key: form, "open_panel": form_key})


@student_required
@require_POST
def complaint_add_information(request, reference):
    return _student_action(
        request, reference, FurtherInformationForm, "information_form",
        services.add_further_information, "Your information was added to the complaint.",
    )


@student_required
@require_POST
def complaint_still_not_resolved(request, reference):
    return _student_action(
        request, reference, StillNotResolvedForm, "still_form",
        services.mark_still_not_resolved, "Thank you. Your complaint is back Under Review.",
    )


@student_required
@require_POST
def complaint_request_cancellation(request, reference):
    return _student_action(
        request, reference, CancellationRequestForm, "cancel_form",
        services.request_cancellation, "Your cancellation request was recorded.",
    )
