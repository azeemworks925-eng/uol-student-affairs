"""
Quick search in the top bar. It adds no permission path: every result comes from
visible_complaints / visible_submissions / visible_issues for the signed-in user.

- A complaint or section issue reference jumps straight to it (hash table, ordering.find_visible).
- Staff: names and SAP IDs match students behind their visible records (trie).
- Students: only their own complaints and Student Voice submissions, never other people.
- Typeahead (P4c, DEC-352): `suggestions` turns the same results into at most eight grouped
  suggestions for the top bar, so it can never suggest anything the page would not show.
"""

from dataclasses import dataclass, field

from django.db.models import Q
from django.urls import reverse

from complaints import ordering
from complaints.permissions import visible_complaints
from complaints.presentation import status_tone
from issues.permissions import visible_issues
from voice.permissions import visible_submissions
from voice.presentation import add_tones

from .models import User

MAX_QUERY = 60
RESULT_LIMIT = 8
COMPLAINT_DETAIL = {
    User.Role.STUDENT: "student_complaint_detail",
    User.Role.BATCH_ADVISOR: "advisor_complaint_detail",
    User.Role.SUPER_ADMIN: "super_admin_complaint_detail",
}
ISSUE_DETAIL = {
    User.Role.STUDENT: "student_issue_detail",
    User.Role.BATCH_ADVISOR: "advisor_issue_detail",
    User.Role.SUPER_ADMIN: "super_admin_issue_detail",
}
COMPLAINT_LIST = {User.Role.BATCH_ADVISOR: "advisor_complaints", User.Role.SUPER_ADMIN: "super_admin_complaints"}
VOICE_DETAIL = {
    User.Role.STUDENT: "student_voice_detail",
    User.Role.BATCH_ADVISOR: "advisor_voice_detail",
    User.Role.SUPER_ADMIN: "super_admin_voice_detail",
}


@dataclass
class SearchResults:
    query: str = ""
    jump_url: str = ""
    complaints: list = field(default_factory=list)
    students: list = field(default_factory=list)
    submissions: list = field(default_factory=list)

    @property
    def total(self):
        return len(self.complaints) + len(self.students) + len(self.submissions)


def clean_query(text):
    return " ".join((text or "").split())[:MAX_QUERY]


def quick_search(user, text):
    query = clean_query(text)
    results = SearchResults(query=query)
    if not query:
        return results

    complaints = visible_complaints(user)
    submissions = visible_submissions(user)
    if ordering.normalise_reference(query).startswith("CMP-"):
        found = ordering.find_visible(complaints, query)
        if found is not None:
            results.jump_url = reverse(COMPLAINT_DETAIL[user.role], args=[found.reference])
            return results
    if ordering.normalise_reference(query).startswith("CI-"):
        # The same hash-table lookup, built only from the issues this user can already see.
        found = ordering.find_visible(visible_issues(user), query)
        if found is not None:
            results.jump_url = reverse(ISSUE_DETAIL[user.role], args=[found.reference])
            return results

    if user.is_student:
        matches = complaints.filter(Q(reference__icontains=query) | Q(title__icontains=query))
        voice = submissions.filter(text__icontains=query)
    else:
        student_ids = {*ordering.matching_student_ids(complaints, query),
                       *ordering.matching_student_ids(submissions, query)}
        search = Q(reference__icontains=query) | Q(student_id__in=student_ids)
        if user.is_super_admin:  # the same fields as the Super Admin's complaint list search
            search |= Q(title__icontains=query)
        matches = complaints.filter(search)
        voice = submissions.filter(student_id__in=student_ids)
        people = (User.objects.filter(pk__in=student_ids).select_related("student_profile")
                  .order_by("full_name", "pk")[:RESULT_LIMIT])
        list_url = reverse(COMPLAINT_LIST[user.role])
        for person in people:
            profile = getattr(person, "student_profile", None)
            sap_id = profile.sap_id if profile else ""
            results.students.append({"name": person.get_full_name(), "sap_id": sap_id,
                                     "url": f"{list_url}?{_q(sap_id or person.get_full_name())}"})

    for complaint in matches.select_related("student").order_by("-created_at", "-pk")[:RESULT_LIMIT]:
        complaint.tone = status_tone(complaint.status)
        complaint.url = reverse(COMPLAINT_DETAIL[user.role], args=[complaint.reference])
        results.complaints.append(complaint)
    rows = list(voice.select_related("student").order_by("-created_at", "-pk")[:RESULT_LIMIT])
    add_tones(rows)
    for submission in rows:
        submission.url = reverse(VOICE_DETAIL[user.role], args=[submission.pk])
    results.submissions = rows
    return results


SUGGESTION_LIMIT = 8


def suggestions(user, text):
    """The typeahead's answer: grouped suggestions (Students, Complaints, Student Voice), at most
    SUGGESTION_LIMIT in all, built only from quick_search (so only what the user can see), and
    the "See all results" link that keeps the query. A reference this user can open is offered
    first as "Open <reference>". On staff accounts a complaint or Student Voice suggestion also names
    the student, so it is clear why it matched a name search (DEC-353); never on a student's own."""
    results = quick_search(user, text)

    def meta(first, record):
        return first if user.is_student else f"{first} · {record.student.get_full_name()}"

    groups, room = [], SUGGESTION_LIMIT
    if results.jump_url:
        groups.append({"label": "Go to", "items": [{"label": f"Open {ordering.normalise_reference(results.query)}",
                                                    "meta": "", "url": results.jump_url}]})
        room -= 1
    found = (
        ("Students", [{"label": p["name"], "meta": p["sap_id"], "url": p["url"]} for p in results.students]),
        ("Complaints", [{"label": c.title, "meta": meta(c.reference, c), "url": c.url} for c in results.complaints]),
        ("Student Voice", [{"label": s.text if len(s.text) <= 80 else s.text[:79] + "…",
                            "meta": meta(s.get_type_display(), s), "url": s.url} for s in results.submissions]),
    )
    for label, items in found:
        if items and room > 0:
            groups.append({"label": label, "items": items[:room]})
            room -= len(groups[-1]["items"])
    all_url = reverse("quick_search") + "?" + _q(results.query) if results.query else ""
    return {"query": results.query, "groups": groups, "all_url": all_url}


def _q(value):
    from urllib.parse import urlencode

    return urlencode({"q": value})
