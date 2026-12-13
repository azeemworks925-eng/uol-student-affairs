"""
Email identity rules for UOL Student Affairs.

- Every email is normalized to lowercase in full (see PortalUserManager.normalize_email).
- Students: exactly an eight-digit SAP ID at @student.uol.edu.pk (DEC-011).
- Staff (Batch Advisors and the Super Admin): <name>@<code>.uol.edu.pk, where <code> is an
  active academics.Department (DEC-348). Plain @uol.edu.pk is not a staff address.
- DEMO_STAFF_EMAILS: demo staff addresses, only while DEBUG or UOL_DEMO_MODE is True (DEC-327, DEC-368).
"""

import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from academics.models import RESERVED_DEPARTMENT_CODES, STAFF_EMAIL_PARENT_DOMAIN, Department

STUDENT_EMAIL_DOMAIN = "student.uol.edu.pk"
_STUDENT_EMAIL_RE = re.compile(r"^(?P<sap_id>\d{8})@student\.uol\.edu\.pk$")
_DEPARTMENT_DOMAIN_RE = re.compile(r"(?P<code>[a-z0-9]{2,10})\." + re.escape(STAFF_EMAIL_PARENT_DOMAIN))
_NAME_SEPARATORS_RE = re.compile(r"[._-]+")


def normalize_email(email):
    return (email or "").strip().lower()


def email_domain(email):
    _, _, domain = normalize_email(email).rpartition("@")
    return domain


def extract_sap_id(email):
    """Return the SAP ID from a valid student email, or None."""
    match = _STUDENT_EMAIL_RE.fullmatch(normalize_email(email))
    return match.group("sap_id") if match else None


def is_student_email(email):
    return extract_sap_id(email) is not None


def department_code(domain):
    """The <code> of a <code>.uol.edu.pk domain, or None. It may not be a Department; a reserved
    code (student, www, mail) never is one."""
    match = _DEPARTMENT_DOMAIN_RE.fullmatch(normalize_email(domain))
    code = match.group("code") if match else None
    return None if code in RESERVED_DEPARTMENT_CODES else code


def department_for_domain(domain):
    """The active Department whose staff domain this is, or None."""
    code = department_code(domain)
    return Department.objects.active().filter(code=code).first() if code else None


def department_for_email(email):
    """The active Department of a staff email <name>@<code>.uol.edu.pk, or None (DEC-348).
    Both the account rule (User.clean) and Google sign-in use it."""
    local, _, domain = normalize_email(email).rpartition("@")
    return department_for_domain(domain) if local else None


def inactive_department_for_email(email):
    """The department of a staff email whose Department exists but is deactivated, or None."""
    code = department_code(email_domain(email))
    return Department.objects.filter(code=code, is_active=False).first() if code else None


def demo_staff_emails():
    """
    The demo staff addresses (DEC-327), in the order listed. Empty unless DEBUG is True or the
    server is a demo server (UOL_DEMO_MODE, DEC-368), so the setting has no effect on a real
    production server. A student-domain or malformed address is never a demo staff address.
    """
    if not (settings.DEBUG or settings.DEMO_MODE):
        return []
    emails = []
    for email in map(normalize_email, settings.DEMO_STAFF_EMAILS):
        try:
            validate_email(email)
        except ValidationError:
            continue
        if email_domain(email) != STUDENT_EMAIL_DOMAIN and email not in emails:
            emails.append(email)
    return emails


def is_demo_staff_email(email):
    return normalize_email(email) in demo_staff_emails()


def is_staff_email(email):
    return department_for_email(email) is not None or is_demo_staff_email(email)


def looks_like_staff_email(email):
    """A UOL staff-style address (@uol.edu.pk or @<code>.uol.edu.pk), valid or not. It only
    chooses the wording of a refusal; it never lets anyone in."""
    domain = email_domain(email)
    return is_staff_email(email) or domain == STAFF_EMAIL_PARENT_DOMAIN or bool(department_code(domain))


def staff_email_problem(email):
    """Why an email is not a valid staff email, in words the Super Admin can act on."""
    code = department_code(email_domain(email))
    if code:
        inactive = Department.objects.filter(code=code).first()
        if inactive is not None:
            return f"The {inactive.name} department is inactive. Activate it in Departments first."
        return f"No active department {code}."
    example = Department.objects.active().first()
    pattern = f"name@{example.email_domain}" if example else f"name@<code>.{STAFF_EMAIL_PARENT_DOMAIN}"
    return f"Use a department email, like {pattern}."


def suggest_name_from_email(email):
    """A display name from the part before @ (DEC-348): split on . _ -, digits removed, empty
    parts dropped, Title Case. "nadia.mushtaq1@..." gives "Nadia Mushtaq"; nothing left gives ""."""
    local = normalize_email(email).partition("@")[0]
    parts = (re.sub(r"\d", "", part) for part in _NAME_SEPARATORS_RE.split(local))
    return " ".join(part.capitalize() for part in parts if part)
