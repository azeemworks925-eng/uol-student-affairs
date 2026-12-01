"""
Representatives (Batch Advisor) and CR/GR Management (Super Admin): Collective Issues CI-1.

Specification: docs/technical/COLLECTIVE_ISSUES_SPEC.md sections 5.5, 9.2 and 9.3. DEC-016,
DEC-245, DEC-323.

- A Batch Advisor sees and manages only the exact cohorts assigned to them (DEC-205); the
  Super Admin sees every known cohort. Anything else is a 404, never a hint that it exists.
- Every change is a POST (CSRF) to a cohort-scoped URL and goes through accounts.representation,
  which re-checks the actor, the cohort and every candidate under the cohort lock. Choices posted
  by the browser are only ever narrowed to the cohort's eligible students.
- There is no remove action: a post changes only by replacement (DEC-323). Swap CR and GR was
  removed in P4b (DEC-351): its URL is a 404, and the history rows it wrote are kept.
"""

from dataclasses import dataclass, field
from functools import wraps
from urllib.parse import urlencode

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from academics.models import Batch, Section, Semester

from . import people
from .forms import AccessibleErrorsMixin
from .models import AdvisorAssignment, CohortRepresentation, StudentProfile, User
from .permissions import batch_advisor_required, super_admin_required
from .representation import (
    POST_LABELS,
    POST_NAMES,
    Cohort,
    appoint_representatives,
    can_manage_cohort,
    current_holder_ids,
    eligible_candidates,
    replace_representatives,
    representation_breaches,
)

COHORT_FIELDS = ("batch_id", "semester_id", "section_id")
FILTER_KEYS = ("status", "batch", "semester", "section")
STATUS_CHOICES = [("", "All classes"), ("awaiting", "Awaiting representatives"),
                  ("represented", "Represented"), ("inactive", "Inactive")]


@dataclass(frozen=True)
class Scope:
    name: str  # "advisor" or "admin"
    list_url_name: str
    appoint_url_name: str
    replace_url_name: str
    pick_url_name: str

    def cohorts(self, user):
        """The cohorts this user may see here, as Cohort values."""
        if self.name == "advisor":
            rows = AdvisorAssignment.objects.filter(advisor=user).values_list(*COHORT_FIELDS)
            return {Cohort(*row) for row in rows}
        rows = set(AdvisorAssignment.objects.values_list(*COHORT_FIELDS))
        rows |= set(StudentProfile.objects.values_list(*COHORT_FIELDS))
        rows |= set(CohortRepresentation.objects.values_list(*COHORT_FIELDS))
        return {Cohort(*row) for row in rows}


ADVISOR = Scope("advisor", "advisor_representatives", "advisor_representatives_appoint", "advisor_representatives_replace",
                "advisor_representatives_pick")
ADMIN = Scope("admin", "super_admin_representatives", "super_admin_representatives_appoint",
              "super_admin_representatives_replace", "super_admin_representatives_pick")


# ---------------------------------------------------------------------------------------------
# Forms
# ---------------------------------------------------------------------------------------------

def female(students):
    """The students a GR can be chosen from (DEC-351). The service checks again."""
    return [s for s in students if s.student_profile.gender == StudentProfile.Gender.FEMALE]


def _student_choices(students):
    return [("", "Choose a student")] + [
        (str(s.pk), f"{s.get_full_name()} ({s.student_profile.sap_id})") for s in students
    ]


class AppointForm(AccessibleErrorsMixin, forms.Form):
    cr = forms.ChoiceField(label="CR (Class Representative)")
    gr = forms.ChoiceField(label="GR (Girls Representative)")

    def __init__(self, *args, candidates=(), **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("cr", "gr"):
            self.fields[name].choices = _student_choices(candidates if name == "cr" else female(candidates))
            self.fields[name].widget.attrs["class"] = "form-select"
        self.fields["cr"].error_messages["required"] = "Choose the CR."
        self.fields["gr"].error_messages["required"] = "Choose the GR."

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("cr") and cleaned.get("cr") == cleaned.get("gr"):
            self.add_error("gr", "The CR and the GR must be different students.")
        return cleaned


class ReplaceForm(AccessibleErrorsMixin, forms.Form):
    person = forms.ChoiceField()
    expected_period = forms.IntegerField(widget=forms.HiddenInput)

    def __init__(self, *args, post="cr", candidates=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["person"].label = f"New {POST_LABELS[post]} ({POST_NAMES[post]})"
        self.fields["person"].choices = _student_choices(candidates if post == "cr" else female(candidates))
        self.fields["person"].widget.attrs["class"] = "form-select"
        self.fields["person"].error_messages["required"] = f"Choose the new {POST_LABELS[post]}."


# ---------------------------------------------------------------------------------------------
# Page data
# ---------------------------------------------------------------------------------------------

@dataclass
class CohortCard:
    cohort: Cohort
    label: str
    batch: Batch
    semester: Semester
    section: Section
    is_active: bool
    active_students: int
    period: CohortRepresentation | None
    history: list
    candidates: list
    forms: dict = field(default_factory=dict)

    @property
    def title(self):
        """The card's short title: "DEMO-A · Semester 4" (the full label is its tooltip)."""
        return f"{self.section.name} · {self.semester}"

    @property
    def tone(self):
        return {"represented": "resolved", "awaiting": "review"}.get(self.state, "neutral")

    @property
    def state_label(self):
        return {"represented": "Represented", "awaiting": "Awaiting", "inactive": "Inactive"}[self.state]

    @property
    def tiles(self):
        """The CR and GR person tiles: (post, student, post name)."""
        if not self.period:
            return []
        return [("cr", self.period.cr, "Class Representative"), ("gr", self.period.gr, "Girls Representative")]

    @property
    def check_gr(self):
        """A sitting GR whose gender is blank or Male (DEC-351): a soft warning, not an error.
        The post is not ended automatically; an advisor replaces the GR when ready."""
        if not self.period:
            return False
        profile = getattr(self.period.gr, "student_profile", None)
        return profile is None or profile.gender != StudentProfile.Gender.FEMALE

    @property
    def anchor(self):
        return "cohort-" + self.cohort.key.replace(".", "-")

    @property
    def state(self):
        if not self.is_active:
            return "inactive"
        return "represented" if self.period else "awaiting"

    @property
    def can_change(self):
        return self.is_active


def _cards(scope, user, cohorts):
    """Build every card with a fixed number of queries, whatever the number of cohorts."""
    if not cohorts:
        return []
    batches = Batch.objects.in_bulk({c.batch_id for c in cohorts})
    semesters = Semester.objects.in_bulk({c.semester_id for c in cohorts})
    sections = Section.objects.in_bulk({c.section_id for c in cohorts})
    students = (User.objects.filter(is_active=True, role=User.Role.STUDENT, student_profile__isnull=False,
                                    student_profile__batch_id__in={c.batch_id for c in cohorts})
                .select_related("student_profile").order_by("full_name", "email"))
    periods = list(CohortRepresentation.objects.filter(batch_id__in={c.batch_id for c in cohorts})
                   .select_related("cr__student_profile", "gr__student_profile", "ended_by", "started_by"))
    # Global, not just this page's cohorts: a student may hold a post in a cohort this page
    # doesn't show (another advisor's), and must not be offered as a candidate here.
    holders = current_holder_ids()
    members, history, current = {}, {}, {}
    for student in students:
        members.setdefault(Cohort.of(student.student_profile), []).append(student)
    for period in periods:
        cohort = Cohort.of(period)
        history.setdefault(cohort, []).append(period)
        if period.is_active:
            current[cohort] = period
    cards = []
    for cohort in cohorts:
        batch, semester, section = batches[cohort.batch_id], semesters[cohort.semester_id], sections[cohort.section_id]
        cohort_members = members.get(cohort, [])
        cards.append(CohortCard(
            cohort=cohort, label=f"{batch} · {semester} · {section}", batch=batch, semester=semester, section=section,
            is_active=batch.is_active and semester.is_active and section.is_active,
            active_students=len(cohort_members), period=current.get(cohort),
            history=sorted(history.get(cohort, []), key=lambda p: (p.started_at, p.pk), reverse=True),
            candidates=[s for s in cohort_members if s.pk not in holders],
        ))
    cards.sort(key=lambda c: (c.semester.number, c.batch.name, c.section.name, c.cohort.key))
    for card in cards:
        _default_forms(card)
    return cards


def _default_forms(card):
    if card.period:
        expected = {"expected_period": card.period.pk}
        card.forms.setdefault("cr", ReplaceForm(post="cr", candidates=card.candidates, initial=expected, prefix=f"{card.anchor}-cr"))
        card.forms.setdefault("gr", ReplaceForm(post="gr", candidates=card.candidates, initial=expected, prefix=f"{card.anchor}-gr"))
    else:
        card.forms.setdefault("appoint", AppointForm(candidates=card.candidates, prefix=f"{card.anchor}-appoint"))


class FilterForm(forms.Form):
    status = forms.ChoiceField(label="Show", required=False, choices=STATUS_CHOICES)
    batch = forms.ModelChoiceField(label="Batch", required=False, queryset=Batch.objects.order_by("name"), empty_label="All batches")
    semester = forms.ModelChoiceField(label="Semester", required=False, queryset=Semester.objects.order_by("number"), empty_label="All semesters")
    section = forms.ModelChoiceField(label="Section", required=False, queryset=Section.objects.order_by("name"), empty_label="All sections")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            f.widget.attrs["class"] = "form-select"



def _render(request, scope, status=200):
    cohorts = scope.cohorts(request.user)
    cards = _cards(scope, request.user, cohorts)
    filters = FilterForm(request.GET or None) if scope.name == "admin" else None
    shown = cards
    if filters is not None and filters.is_valid():
        wanted = filters.cleaned_data
        # Every filter but the status: the stat cards count within it.
        cards = [c for c in cards
                 if (not wanted["batch"] or c.batch.pk == wanted["batch"].pk)
                 and (not wanted["semester"] or c.semester.pk == wanted["semester"].pk)
                 and (not wanted["section"] or c.section.pk == wanted["section"].pk)]
        shown = [c for c in cards if not wanted["status"] or c.state == wanted["status"]]
    counts = {state: sum(1 for c in cards if c.state == state) for state in ("represented", "awaiting", "inactive")}
    filter_choices = []
    if filters is not None:
        filter_choices = [(name, filters.fields[name].label, [(str(value), text) for value, text in filters.fields[name].choices],
                           request.GET.get(name, "")) for name in ("batch", "semester", "section")]
    return render(request, "accounts/representatives/index.html", {
        "scope": scope,
        "cards": shown,
        "total": len(cards),
        **counts,
        "stats": [
            {"value": len(cards), "label": "Classes", "icon": "users"},
            {"value": counts["represented"], "label": "Represented", "icon": "check", "tone": "resolved",
             "param": "status" if filters else "", "filter": "represented"},
            {"value": counts["awaiting"], "label": "Awaiting", "icon": "clock", "tone": "review",
             "param": "status" if filters else "", "filter": "awaiting"},
            {"value": counts["inactive"], "label": "Inactive", "icon": "x", "tone": "neutral",
             "param": "status" if filters else "", "filter": "inactive"},
        ],
        "current": {name: request.GET.get(name, "") for name in FILTER_KEYS},
        "filters": filters,
        "filter_choices": filter_choices,
        "filter_specs": [(name, label, choices) for name, label, choices, _value in filter_choices],
        "list_keys": FILTER_KEYS,
        "filtered": filters is not None and any(request.GET.get(name) for name in FILTER_KEYS),
        "breaches": representation_breaches() if scope.name == "admin" else [],
    }, status=status)


# ---------------------------------------------------------------------------------------------
# Changes
# ---------------------------------------------------------------------------------------------

def _cohort_or_404(request, scope, key):
    cohort = Cohort.parse(key)
    if cohort is None or cohort not in scope.cohorts(request.user) or not can_manage_cohort(request.user, cohort):
        raise Http404
    return cohort


def _apply(request, scope, cohort, post, form, run, success):
    """Validate, run the service and go back to the class's card with a toast; a refusal shows
    the picker again with the problem (status 400)."""
    list_url = reverse(scope.list_url_name) + "#cohort-" + cohort.key.replace(".", "-")
    if form.is_valid():
        try:
            run(form.cleaned_data)
        except ValidationError as error:
            if hasattr(error, "error_dict"):
                for name, errors in error.error_dict.items():
                    target = name if name in form.fields else ("person" if "person" in form.fields and name in ("cr", "gr") else None)
                    form.add_error(target, errors)
            else:
                form.add_error(None, error.messages)
            return _picker(request, scope, cohort, post, form=form)
        except PermissionDenied:
            raise Http404
        messages.success(request, success(form.cleaned_data))
        return redirect(list_url)
    return _picker(request, scope, cohort, post, form=form)


def _candidates(cohort):
    return list(eligible_candidates(cohort))


def _student(pk):
    return User.objects.filter(pk=pk).first()


def _name(user):
    return user.get_full_name() if user else "The student"


def appoint(request, scope, key):
    cohort = _cohort_or_404(request, scope, key)
    prefix = "cohort-" + cohort.key.replace(".", "-") + "-appoint"
    form = AppointForm(request.POST, candidates=_candidates(cohort), prefix=prefix)

    def run(data):
        return appoint_representatives(request.user, cohort, cr=_student(data["cr"]), gr=_student(data["gr"]))

    return _apply(request, scope, cohort, "gr", form, run, lambda d: (
        f"{_name(_student(d['cr']))} is now the CR and {_name(_student(d['gr']))} the GR."))


def replace(request, scope, key, post):
    cohort = _cohort_or_404(request, scope, key)
    prefix = "cohort-" + cohort.key.replace(".", "-") + f"-{post}"
    if post not in ("cr", "gr"):
        raise Http404
    form = ReplaceForm(request.POST, post=post, candidates=_candidates(cohort), prefix=prefix)

    def run(data):
        person = _student(data["person"])
        kwargs = {post: person}
        return replace_representatives(request.user, cohort, expected_period=data["expected_period"], **kwargs)

    return _apply(request, scope, cohort, post, form, run, lambda d: (
        f"{_name(_student(d['person']))} is now the {POST_LABELS[post]}."))


# ---------------------------------------------------------------------------------------------
# The CR/GR picker (Polish v2 P4b, DEC-351)
# ---------------------------------------------------------------------------------------------
#
# One page per post: "Appoint CR - DEMO-A · S4" or "Replace GR - ...". It lists the active
# students of that exact class who hold no post anywhere (so never the other post's holder,
# DEC-240); for the GR, only female students, with those whose gender isn't set greyed out.
# The search narrows the cards with the People trie (accounts.people.matching_students): as
# you type with JavaScript (?format=json), or as a plain GET form without it.
#
# A class with no CR and no GR picks the CR (a GET form, step 1), then the GR (?cr=<id>, step
# 2), and confirms both in one POST to the existing appoint URL, since the service appoints
# them together. A replacement POSTs to the existing replace URL with the period it was shown
# (expected_period), so a stale page is refused by the service as before.

def _short_title(card):
    return f"{card.section.name} · S{card.semester.number}"


def _picker(request, scope, cohort, post, *, form=None):
    """The picker page; `form` is a bound form the service or validation refused (status 400)."""
    [card] = _cards(scope, request.user, [cohort])
    list_url = reverse(scope.list_url_name) + "#" + card.anchor
    appointing = card.period is None
    if form is None and (not card.can_change or (appointing and len(card.candidates) < 2)):
        return redirect(list_url)
    chosen_cr = None
    if appointing and post == "gr":
        wanted = form.data.get(form.add_prefix("cr")) if form is not None else request.GET.get("cr")
        chosen_cr = next((s for s in card.candidates if str(s.pk) == str(wanted)), None)
        if chosen_cr is None:
            if form is None:
                return redirect(reverse(scope.pick_url_name, args=[cohort.key, "cr"]))
            post = "cr"  # a refused first appointment whose CR is not eligible: start again
    pool = [s for s in card.candidates if s != chosen_cr]
    if post == "gr":  # Male students are never listed for the GR; not-set ones are greyed out
        pool = [s for s in pool if s.student_profile.gender != StudentProfile.Gender.MALE]
    query = " ".join(request.GET.get("q", "").split())[:60]
    shown = pool
    if query:
        found = people.matching_students([(s.pk, s.full_name, s.student_profile.sap_id) for s in pool], query)
        shown = [s for s in pool if s.pk in found]
    if request.GET.get("format") == "json":
        return JsonResponse({"ids": [s.pk for s in shown]})
    shown_ids = {s.pk for s in shown}

    pick_url = reverse(scope.pick_url_name, args=[cohort.key, post])
    if appointing:
        prefix = card.anchor + "-appoint"
        field = "cr" if post == "cr" else prefix + "-gr"
        if post == "cr":
            action = reverse(scope.pick_url_name, args=[cohort.key, "gr"])
        else:
            action = reverse(scope.appoint_url_name, args=[cohort.key])
        current = None
    else:
        prefix = f"{card.anchor}-{post}"
        field = prefix + "-person"
        action = reverse(scope.replace_url_name, args=[cohort.key, post])
        current = card.period.cr if post == "cr" else card.period.gr
    # The selection survives a search (DEC-352): every eligible card is on the page and the search
    # only hides the others, so a chosen student hidden by it stays chosen and the strip says so.
    # Without JavaScript the search is a GET, which carries the selection as ?selected=<id>.
    chosen = (form.data.get(field) if form is not None else request.GET.get("selected")) or ""
    cards = [{
        "student": s,
        "sap_id": s.student_profile.sap_id,
        "selectable": post == "cr" or s.student_profile.gender == StudentProfile.Gender.FEMALE,
        "checked": str(s.pk) == str(chosen),
        "shown": s.pk in shown_ids,
    } for s in pool]
    for card_choice in cards:
        card_choice["checked"] = card_choice["checked"] and card_choice["selectable"]
    choices = [card_choice for card_choice in cards if card_choice["shown"]]  # the search's matches
    selected = next((card_choice for card_choice in cards if card_choice["checked"]), None)
    keep = [("cr", chosen_cr.pk)] if chosen_cr else []
    clear_url = pick_url + ("?" + urlencode(keep + ([("selected", selected["student"].pk)] if selected else []))
                            if keep or selected else "")
    errors = [message for found_errors in form.errors.values() for message in found_errors] if form is not None else []
    verb = "Appoint" if appointing else "Replace"
    step = (1 if post == "cr" else 2) if appointing else 0
    return render(request, "accounts/representatives/picker.html", {
        "scope": scope,
        "card": card,
        "post": post,
        "post_label": POST_LABELS[post],
        "post_name": POST_NAMES[post],
        "verb": verb,
        "short_title": _short_title(card),
        "page_title": f"{verb} {POST_LABELS[post]} — {_short_title(card)}",
        "subtitle": f"Step {step} of 2 · CR, then GR" if appointing else POST_NAMES[post],
        "appointing": appointing,
        "step": step,
        "has_choice": selected is not None,
        "selected": selected,
        "hidden_selected": selected is not None and not selected["shown"],
        "any_shown": bool(shown),
        "clear_url": clear_url,
        "current": current,
        "chosen_cr": chosen_cr,
        "expected_period": card.period.pk if card.period else "",
        "prefix": prefix,
        "field": field,
        "action": action,
        "method": "get" if appointing and post == "cr" else "post",
        "choices": choices,
        "cards": cards,
        "query": query,
        "pick_url": pick_url,
        "list_url": list_url,
        "pool_size": len(pool),
        "errors": errors,
    }, status=400 if form is not None else 200)


def pick(request, scope, key, post):
    cohort = _cohort_or_404(request, scope, key)
    if post not in ("cr", "gr"):
        raise Http404
    return _picker(request, scope, cohort, post)


def _role_or_404(role):
    """The picker is a 404 for every other role, so it is never hinted at."""
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped(request, *args, **kwargs):
            if request.user.role != role:
                raise Http404
            return view_func(request, *args, **kwargs)
        return wrapped
    return decorator


# ---------------------------------------------------------------------------------------------
# Routed views
# ---------------------------------------------------------------------------------------------

@_role_or_404(User.Role.BATCH_ADVISOR)
def advisor_pick(request, cohort, post):
    return pick(request, ADVISOR, cohort, post)


@_role_or_404(User.Role.SUPER_ADMIN)
def admin_pick(request, cohort, post):
    return pick(request, ADMIN, cohort, post)


@batch_advisor_required
def advisor_index(request):
    return _render(request, ADVISOR)


@batch_advisor_required
@require_POST
def advisor_appoint(request, cohort):
    return appoint(request, ADVISOR, cohort)


@batch_advisor_required
@require_POST
def advisor_replace(request, cohort, post):
    return replace(request, ADVISOR, cohort, post)


@super_admin_required
def admin_index(request):
    return _render(request, ADMIN)


@super_admin_required
@require_POST
def admin_appoint(request, cohort):
    return appoint(request, ADMIN, cohort)


@super_admin_required
@require_POST
def admin_replace(request, cohort, post):
    return replace(request, ADMIN, cohort, post)
