"""How section issues appear on pages. All ordering uses dsa.sorting.merge_sort."""

from django.db.models import Count, Q

from accounts import tones

from accounts.models import CohortRepresentation, StudentProfile, User
from accounts.representation import Cohort, current_period, current_representative
from dsa.sorting import merge_sort

from .models import CollectiveIssue
from .permissions import student_cohort, visible_issues

Status = CollectiveIssue.Status

STATUS_TONES = tones.ISSUE  # the one status colour map (accounts.tones)
JOURNEY = (Status.RECEIVED, Status.UNDER_REVIEW, Status.RESOLVED)
# The database form of CollectiveIssue.support_is_open, for the support filter.
SUPPORT_OPEN = Q(first_response_at__isnull=True, batch__is_active=True, semester__is_active=True,
                 section__is_active=True)


def newest_first(issues):
    return merge_sort(list(issues), key=lambda issue: (issue.created_at, issue.pk), reverse=True)


def class_sizes(issues):
    """{issue id: how many active students are in the issue's exact class}, the raiser included
    (DEC-353, amends DEC-352: the raiser can support their own issue, so they count on both sides).
    A count only, never names. One query, whatever the number of issues."""
    cohorts = {Cohort.of(issue) for issue in issues}
    if not cohorts:
        return {}
    members = (StudentProfile.objects.filter(user__is_active=True, user__role=User.Role.STUDENT,
                                             batch_id__in={c.batch_id for c in cohorts})
               .order_by().values_list("batch_id", "semester_id", "section_id").annotate(n=Count("pk")))
    sizes = {Cohort(b, s, c): n for b, s, c, n in members}
    return {issue.pk: sizes.get(Cohort.of(issue), 0) for issue in issues}


def current_badges(issues):
    """{issue id: "cr" | "gr"} for the issues whose raiser holds a post NOW in the issue's exact
    class (DEC-353): list and card badges describe the person today, so a former CR shows none.
    The post they raised it as is on the detail page ("Raised as CR"). One query."""
    cohorts = {Cohort.of(issue) for issue in issues}
    if not cohorts:
        return {}
    periods = {Cohort.of(p): p for p in CohortRepresentation.objects.current().filter(
        batch_id__in={c.batch_id for c in cohorts}).order_by()}
    badges = {}
    for issue in issues:
        period = periods.get(Cohort.of(issue))
        post = period and ("cr" if period.cr_id == issue.raised_by_id else "gr" if period.gr_id == issue.raised_by_id else None)
        if post:
            badges[issue.pk] = post
    return badges


def support_share(supporters, class_size):
    """The support line (DEC-353): "4 of 7 in the class" and a bar filled to that share, or just
    "4 supporters" with no bar when there is no one to compare with (an empty class) or the count
    is larger than the class (supporters who have since left it)."""
    label = f"{supporters} supporter{'' if supporters == 1 else 's'}"
    if class_size <= 0 or supporters > class_size:
        return {"label": label, "fill": None}
    return {"label": f"{supporters} of {class_size} in the class",
            "fill": f"{supporters / class_size:.3f}", "value": supporters, "max": class_size}


def add_display(issues, *, show_cohort=False, share=False):
    """Tone, support label and the list's second line and pills; with `share`, also each issue's
    support share (DEC-352, DEC-353). Counts only: never who supported."""
    sizes = class_sizes(issues) if share else {}
    badges = current_badges(issues)
    for issue in issues:
        issue.tone = STATUS_TONES[issue.status]
        issue.support_label = "Open for support" if issue.support_is_open else "Support closed"
        issue.support_tone = tones.tone("support_open" if issue.support_is_open else "support_closed", "issue")
        if share:
            issue.share = support_share(issue.support_total, sizes.get(issue.pk, 0))
        issue.badge = badges.get(issue.pk, "")  # the post held now in this class, if any (DEC-353)
        issue.raised_as_label = f"Raised as {issue.get_raised_as_display()}"
        issue.secondary = issue.reference + (f" · {issue.section.name} · S{issue.semester.number}" if show_cohort else "")
        supporters = f"{issue.support_total} supporter{'' if issue.support_total == 1 else 's'}"
        issue.flags = [{"label": supporters, "tone": "mint", "icon": "hand"},
                       {"label": issue.support_label, "tone": issue.support_tone}]
        issue.card_flags = issue.flags[1:]  # on cards the share line already gives the count
        issue.row_flags = issue.flags[1:] if share else issue.flags  # rows that show the share line
    return issues


def status_journey(issue):
    """Received → Under Review → Resolved, marking where the issue is now."""
    current = JOURNEY.index(issue.status)
    return [{"label": step.label, "state": "done" if index < current else "current" if index == current else "upcoming",
             "tone": STATUS_TONES[step]}
            for index, step in enumerate(JOURNEY)]


def private_responses(issue):
    """Official responses and the resolution note, newest first. Never for non-representatives."""
    events = issue.events.exclude(message="").select_related("actor")
    return merge_sort(list(events), key=lambda event: (event.created_at, event.pk), reverse=True)


def supported_ids(user, issues):
    """Which of these issues this user has supported. Only ever about the user themselves."""
    return set(user.issue_supports.filter(issue__in=[issue.pk for issue in issues]).values_list("issue_id", flat=True))


def issue_stats(issues):
    """The stat cards, from rows the user can already see within the page's other filters. Each
    is a filter tab: the three statuses, and "Open for support"."""
    rows = list(issues)
    return [
        {"value": sum(1 for i in rows if i.status == Status.RECEIVED), "label": "Received", "icon": "inbox",
         "tone": STATUS_TONES[Status.RECEIVED], "param": "status", "filter": Status.RECEIVED},
        {"value": sum(1 for i in rows if i.status == Status.UNDER_REVIEW), "label": "Under review", "icon": "clock",
         "tone": STATUS_TONES[Status.UNDER_REVIEW], "param": "status", "filter": Status.UNDER_REVIEW},
        {"value": sum(1 for i in rows if i.status == Status.RESOLVED), "label": "Resolved", "icon": "check",
         "tone": STATUS_TONES[Status.RESOLVED], "param": "status", "filter": Status.RESOLVED},
        {"value": sum(1 for i in rows if i.support_is_open), "label": "Open for support", "icon": "hand",
         "tone": "accent", "param": "support", "filter": "open"},
    ]


def section_board(user):
    """The Student Home noticeboard: issues open for support in the student's cohort, newest first."""
    cohort = student_cohort(user)
    period = current_representative(user)
    can_raise = period is not None and all(
        entry.is_active for entry in (period.batch, period.semester, period.section)
    )
    open_issues = [i for i in visible_issues(user).filter(first_response_at__isnull=True).order_by() if i.support_is_open]
    issues = add_display(newest_first(open_issues), share=True)
    mine = supported_ids(user, issues)
    for issue in issues:
        issue.has_supported = issue.pk in mine
    return {
        "issues": issues,
        "is_rep": period is not None,
        "can_raise": can_raise,
        "awaiting": cohort is not None and current_period(cohort) is None,
    }
