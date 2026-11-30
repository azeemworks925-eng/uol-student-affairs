"""Account operations shared by views, the admin and management commands.

The lifecycle services (`set_account_active`, `update_student_profile`) and registration keep
DEC-016/DEC-323 (no vacant CR/GR post in a represented, eligible cohort) by taking the cohort
lock and calling accounts.representation in the same transaction as the account or profile
change. Every caller (the admin now, portal pages later) must use them.
"""

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from . import identity
from .models import (
    AccountNameChange,
    AdvisorAssignment,
    CohortRepresentation,
    StudentProfile,
    StudentProfileChange,
    User,
)
from .representation import (  # noqa: F401  (the representation operations are part of this API)
    DETAILS_CHANGED,
    Cohort,
    appoint_representatives,
    cohort_is_active,
    current_post_of,
    lock_all_sections,
    lock_current_periods,
    lock_sections,
    lock_users,
    replace_representatives,
    resolve_departure,
    swap_representatives,
)

LAST_SUPER_ADMIN = "The last active Super Admin cannot be deactivated."
INACTIVE_ACCOUNT = "This account is not active, so it cannot be registered."
INACTIVE_TARGET = "Choose an active batch, semester and section."
PROFILE_FIELDS = ("batch", "semester", "section")


class BootstrapError(Exception):
    pass


class AlreadyRegistered(ValueError):
    """The student already has a profile (registration is one-time, DEC-202)."""


@transaction.atomic
def register_student(user, *, full_name, batch, semester, section, gender=""):
    """Complete a student's one-time registration after their first Google sign-in. The form
    requires gender (P4b); callers from before P4b leave it blank, to be completed later."""
    if not user.is_student:
        raise ValueError("Only student accounts can register a student profile.")
    if StudentProfile.objects.filter(user=user).exists():
        raise AlreadyRegistered("This student has already registered.")
    # The cohort lock (spec 5.7): registration changes the cohort's membership, so it is
    # serialised with appointments, departures and academic deactivations of this cohort, and
    # with deactivation of an unregistered student (which locks every Section). Then the User
    # row (step 4), re-read under the lock: the caller's instance may be stale.
    cohort = Cohort(batch.pk, semester.pk, section.pk)
    lock_sections([cohort.section_id])
    if not cohort_is_active(cohort):
        raise ValidationError(INACTIVE_TARGET)
    fresh = lock_users([user.pk])[user.pk]
    if not fresh.is_active:
        raise ValidationError(INACTIVE_ACCOUNT)
    if not fresh.is_student:
        raise ValueError("Only student accounts can register a student profile.")
    if StudentProfile.objects.filter(user_id=fresh.pk).exists():
        raise AlreadyRegistered("This student has already registered.")
    fresh.full_name, fresh.name_source = full_name.strip(), User.NameSource.SELF  # DEC-201
    fresh.full_clean()
    fresh.save(update_fields=["full_name", "name_source"])
    user.full_name, user.name_source = fresh.full_name, fresh.name_source
    profile = StudentProfile(user=fresh, batch=batch, semester=semester, section=section, gender=gender)
    profile.full_clean(exclude=["sap_id"])
    profile.save()
    return profile


def record_profile_changes(profile, changes, changed_by):
    """
    Audit changes to a student's details (DEC-211).

    `changes` maps a field name to an (old_value, new_value) pair.
    """
    StudentProfileChange.objects.bulk_create(
        StudentProfileChange(
            profile=profile,
            field_name=field,
            old_value=str(old if old is not None else "")[:255],
            new_value=str(new if new is not None else "")[:255],
            changed_by=changed_by,
        )
        for field, (old, new) in changes.items()
        if old != new
    )


@transaction.atomic
def bootstrap_super_admin(*, email, full_name=""):
    """
    Create the initial Super Admin (DEC-203).

    Runs only from the server shell (manage.py bootstrap_super_admin), refuses to run
    once a Super Admin exists, and sets no password: the account signs in with Google.
    The email must pass the staff rule (an active department's email, DEC-348). Without a
    full name, the name suggested from the email is used until Google's replaces it.
    """
    if User.objects.filter(role=User.Role.SUPER_ADMIN).exists():
        raise BootstrapError("A Super Admin already exists. Bootstrap can only create the first one.")
    email = User.objects.normalize_email(email)
    if User.objects.filter(email=email).exists():
        raise BootstrapError(f"An account already exists for {email}.")
    name, source = staff_name(email, full_name)
    return User.objects.create_superuser(email=email, password=None, full_name=name, name_source=source)


# ---------------------------------------------------------------------------------------------
# Lifecycle (COLLECTIVE_ISSUES_SPEC.md section 5.4; DEC-212, DEC-323)
# ---------------------------------------------------------------------------------------------

@transaction.atomic
def set_account_active(user, active, *, actor, replacement=None):
    """Activate or deactivate an account in one transaction.

    Deactivating a CR or GR of an active, represented cohort needs `replacement` (appointed in the
    same transaction), or is refused, unless fewer than two active students would remain, in which
    case the cohort's representation closes (DEC-323). In an inactive cohort the period simply
    ends. Reactivation never restores a post. The last active Super Admin can't be deactivated.
    """
    uid = user.pk
    profile_section = StudentProfile.objects.filter(user_id=uid).values_list("section_id", flat=True).first()
    held = current_post_of(uid)
    # An unregistered student has no known cohort, and a concurrent registration may be choosing
    # one: lock every Section (still step 1, ascending), which covers whichever Section that
    # registration locks. The profile is re-read below; a registration that committed first is
    # simply the account's current state (its cohort is among the locked Sections).
    unregistered = profile_section is None and User.objects.filter(pk=uid, role=User.Role.STUDENT).exists()
    if unregistered:
        lock_all_sections()
    else:
        sections = {profile_section, held.section_id if held else None}
        lock_sections(sections)
    # Re-read under the cohort locks; refuse rather than act on a cohort that just changed.
    held = current_post_of(uid)
    if not unregistered and (
            StudentProfile.objects.filter(user_id=uid).values_list("section_id", flat=True).first() != profile_section
            or (held is not None and held.section_id not in sections)):
        raise ValidationError(DETAILS_CHANGED)
    if held is not None:
        held = lock_current_periods([held.pk]).get(held.pk)
    deactivating_admin = not active and user.role == User.Role.SUPER_ADMIN
    admin_ids = (list(User.objects.filter(role=User.Role.SUPER_ADMIN, is_active=True).values_list("pk", flat=True))
                 if deactivating_admin else [])
    users = lock_users([uid, replacement.pk if replacement is not None else None, *admin_ids])
    current = users[uid]
    if deactivating_admin and current.is_active and not User.objects.filter(
            role=User.Role.SUPER_ADMIN, is_active=True).exclude(pk=uid).exists():
        raise ValidationError({"is_active": LAST_SUPER_ADMIN})
    if replacement is not None and (active or held is None):
        raise ValidationError({"replacement": "A replacement is only needed when deactivating a CR or GR."})
    if not active and current.is_active and held is not None:
        resolve_departure(current, held, actor=actor,
                          replacement=users.get(replacement.pk) if replacement is not None else None,
                          inactive_reason=CohortRepresentation.EndReason.STUDENT_DEACTIVATED)
    if current.is_active != active:
        current.is_active = active
        current.save(update_fields=["is_active"])
    user.is_active = active
    return current


@transaction.atomic
def update_student_profile(profile, changes, *, actor, replacement=None):
    """Change a student's batch, semester or section, audit it, and keep DEC-323, in one
    transaction. A CR or GR leaving an active, represented cohort needs `replacement`, or the
    change is refused, unless fewer than two active students would remain (closure). The new
    cohort must be active (spec 5.7). Students arriving in a cohort never change its posts."""
    unknown = set(changes) - set(PROFILE_FIELDS)
    if unknown:
        raise ValueError(f"Unsupported profile fields: {sorted(unknown)}")
    before = StudentProfile.objects.filter(pk=profile.pk).values_list(
        "batch_id", "semester_id", "section_id", "user_id").get()
    old, uid = Cohort(*before[:3]), before[3]
    new = Cohort(
        changes["batch"].pk if "batch" in changes else old.batch_id,
        changes["semester"].pk if "semester" in changes else old.semester_id,
        changes["section"].pk if "section" in changes else old.section_id,
    )
    held = current_post_of(uid)
    sections = {old.section_id, new.section_id, held.section_id if held else None}
    lock_sections(sections)
    held = current_post_of(uid)
    if held is not None and held.section_id not in sections:
        raise ValidationError(DETAILS_CHANGED)
    if held is not None:
        held = lock_current_periods([held.pk]).get(held.pk)
    users = lock_users([uid, replacement.pk if replacement is not None else None])
    fresh = StudentProfile.objects.select_for_update().select_related("batch", "semester", "section").get(pk=profile.pk)
    if Cohort.of(fresh) != old:
        raise ValidationError(DETAILS_CHANGED)
    moving = new != old
    if moving and not cohort_is_active(new):
        raise ValidationError(INACTIVE_TARGET)
    if replacement is not None and not (moving and held is not None):
        raise ValidationError({"replacement": "A replacement is only needed when a CR or GR moves out of their class."})
    if moving and held is not None and users[uid].is_active:
        resolve_departure(users[uid], held, actor=actor,
                          replacement=users.get(replacement.pk) if replacement is not None else None,
                          inactive_reason=CohortRepresentation.EndReason.COHORT_CHANGED)
    previous = {field: getattr(fresh, field) for field in changes}
    for field, value in changes.items():
        setattr(fresh, field, value)
        setattr(profile, field, value)
    fresh.save()
    record_profile_changes(fresh, {field: (previous[field], value) for field, value in changes.items()}, actor)
    return fresh


GENDER_REQUIRED = "Choose Male or Female."
GENDER_CANT_CLEAR = "A gender can be changed, not cleared."
SITTING_GR_MALE = "Replace the GR first."


@transaction.atomic
def set_student_gender(profile, gender, *, actor):
    """Set or change a student's gender, audited in their profile history (DEC-211, DEC-351).

    A GR must be Female (DEC-016 as amended), so a Super Admin can't make a sitting GR Male:
    the GR is replaced first. A student's own first answer (Complete your profile) is always
    recorded, even a sitting GR's, so nobody is locked out; the CR/GR card then shows "Check GR".
    Lock order (spec 5.7): the cohort's Section row, the current period, then the rows."""
    if gender not in StudentProfile.Gender.values:
        raise ValidationError({"gender": GENDER_CANT_CLEAR if gender == "" else GENDER_REQUIRED})
    section_id = StudentProfile.objects.filter(pk=profile.pk).values_list("section_id", flat=True).get()
    held = current_post_of(profile.user_id)
    sections = {section_id, held.section_id if held else None}
    lock_sections(sections)
    held = current_post_of(profile.user_id)
    if held is not None and held.section_id not in sections:
        raise ValidationError(DETAILS_CHANGED)
    if held is not None:
        held = lock_current_periods([held.pk]).get(held.pk)
    lock_users([profile.user_id])
    fresh = StudentProfile.objects.select_for_update().get(pk=profile.pk)
    previous = fresh.gender
    own_first_answer = actor is not None and actor.pk == fresh.user_id and previous == ""
    if (held is not None and held.gr_id == fresh.user_id and gender != StudentProfile.Gender.FEMALE
            and not own_first_answer):
        raise ValidationError({"gender": SITTING_GR_MALE})
    if previous != gender:
        fresh.gender = gender
        fresh.save(update_fields=["gender", "updated_at"])
        labels = dict(StudentProfile.Gender.choices)
        record_profile_changes(fresh, {"gender": (labels.get(previous, ""), labels[gender])}, actor)
    profile.gender = fresh.gender
    return fresh


# ---------------------------------------------------------------------------------------------
# Portal people management (DEC-330). Same lock order as above: Section rows, current periods,
# then User and StudentProfile rows.
# ---------------------------------------------------------------------------------------------

NAME_REQUIRED = "Enter a full name."
NAME_TOO_LONG = "A full name can be at most 150 characters."
ACCOUNT_EXISTS = "An account with this email already exists."


def clean_full_name(full_name):
    name = " ".join((full_name or "").split())
    if not name:
        raise ValidationError({"full_name": NAME_REQUIRED})
    if len(name) > 150:
        raise ValidationError({"full_name": NAME_TOO_LONG})
    return name


def staff_name(email, typed=""):
    """A new staff account's name and where it came from (DEC-348): the name the admin typed,
    or else the one suggested from the email. Keeping the suggestion unchanged counts as
    suggested, so Google's profile name replaces it on the first sign-in."""
    suggestion = identity.suggest_name_from_email(email)
    name = clean_full_name(typed or suggestion)
    return name, User.NameSource.SUGGESTED if name == suggestion else User.NameSource.ADMIN


def _create_account(email, full_name, role, name_source=User.NameSource.ADMIN):
    """A Google-only account: no usable password. Validates the role's email rule."""
    try:
        with transaction.atomic():
            return User.objects.create_user(email=email, full_name=full_name, role=role, name_source=name_source)
    except IntegrityError as error:  # the same email saved at the same moment
        raise ValidationError({"email": ACCOUNT_EXISTS}) from error


@transaction.atomic
def set_account_name(user, full_name, *, actor, source=None):
    """Change an account's display name; every change is audited (DEC-211, DEC-348). A registered
    student's change goes in their profile history (StudentProfileChange); any other account's in
    AccountNameChange. `actor` is None for the name taken from Google at the first sign-in.
    The source is the user themselves, or else a Super Admin, unless `source` says otherwise."""
    name = clean_full_name(full_name)
    if source is None:
        source = User.NameSource.SELF if actor is not None and actor.pk == user.pk else User.NameSource.ADMIN
    fresh = lock_users([user.pk])[user.pk]
    previous = fresh.full_name
    if previous != name:
        fresh.full_name, fresh.name_source = name, source
        fresh.save(update_fields=["full_name", "name_source"])
        profile = StudentProfile.objects.filter(user_id=fresh.pk).first()
        if profile is not None:
            record_profile_changes(profile, {"full_name": (previous, name)}, actor)
        else:
            AccountNameChange.objects.create(user=fresh, old_value=previous, new_value=name, changed_by=actor)
    user.full_name, user.name_source = fresh.full_name, fresh.name_source
    return fresh


@transaction.atomic
def update_student_details(profile, *, full_name, batch, semester, section, actor, replacement=None, gender=""):
    """Change a student's name, cohort and gender together: all commit or none does. The cohort
    part goes through update_student_profile, so its locks, audit and DEC-323 rules apply; the
    gender goes through set_student_gender (audited; a sitting GR can't become Male). An empty
    gender leaves it as it is. Order: cohort, gender, then name, which keeps the lock order."""
    name = clean_full_name(full_name)
    wanted = {"batch": batch, "semester": semester, "section": section}
    changes = {field: value for field, value in wanted.items() if getattr(profile, f"{field}_id") != value.pk}
    if changes:
        profile = update_student_profile(profile, changes, actor=actor, replacement=replacement)
    elif replacement is not None:
        raise ValidationError({"replacement": "A replacement is only needed when a CR or GR moves out of their class."})
    if gender and gender != profile.gender:
        set_student_gender(profile, gender, actor=actor)
    set_account_name(profile.user, name, actor=actor)
    return profile


@transaction.atomic
def create_student_account(*, email, full_name):
    """A student account made ahead of the student's first Google sign-in. The student still
    completes the one-time registration (DEC-201), which sets their cohort."""
    return _create_account(email, clean_full_name(full_name), User.Role.STUDENT)


DUPLICATE_ASSIGNMENT = "This advisor is already assigned to that exact class."
INACTIVE_ADVISOR = "Reactivate this advisor before adding a class."
ASSIGNMENT_GONE = "This assignment was already removed."


@transaction.atomic
def create_staff_account(*, email, full_name, role, actor, cohorts=()):
    """A Batch Advisor (with any exact cohorts) or Super Admin who signs in with Google. The
    model enforces the staff email rule (an active department's email, DEC-348), including
    DEMO_STAFF_EMAILS only while DEBUG. An empty name falls back to the suggested one."""
    if role not in User.STAFF_ROLES:
        raise ValueError("Only staff accounts are created here.")
    if cohorts and role != User.Role.BATCH_ADVISOR:
        raise ValueError("Only a Batch Advisor has class assignments.")
    name, source = staff_name(email, full_name)
    wanted = list(dict.fromkeys(cohorts))
    lock_sections([cohort.section_id for cohort in wanted])
    if not all(cohort_is_active(cohort) for cohort in wanted):
        raise ValidationError({"cohorts": INACTIVE_TARGET})
    user = _create_account(email, name, role, source)
    for cohort in wanted:
        AdvisorAssignment.objects.create(advisor=user, assigned_by=actor, **cohort.filter())
    return user


@transaction.atomic
def add_advisor_assignment(advisor, cohort, *, actor):
    """Assign an active Batch Advisor to one exact, active cohort (DEC-205)."""
    lock_sections([cohort.section_id])
    if not cohort_is_active(cohort):
        raise ValidationError(INACTIVE_TARGET)
    fresh = lock_users([advisor.pk]).get(advisor.pk)
    if fresh is None or not fresh.is_batch_advisor:
        raise ValidationError("Only Batch Advisor accounts can be assigned to classes.")
    if not fresh.is_active:
        raise ValidationError(INACTIVE_ADVISOR)
    if AdvisorAssignment.objects.filter(advisor=fresh, **cohort.filter()).exists():
        raise ValidationError(DUPLICATE_ASSIGNMENT)
    try:
        with transaction.atomic():
            return AdvisorAssignment.objects.create(advisor=fresh, assigned_by=actor, **cohort.filter())
    except IntegrityError as error:
        raise ValidationError(DUPLICATE_ASSIGNMENT) from error


@transaction.atomic
def end_advisor_assignment(assignment):
    """End one assignment. Returns True when its cohort now has no active advisor, so the
    caller can warn; an uncovered cohort is allowed."""
    section_id = AdvisorAssignment.objects.filter(pk=assignment.pk).values_list("section_id", flat=True).first()
    if section_id is None:
        raise ValidationError(ASSIGNMENT_GONE)
    lock_sections([section_id])
    fresh = AdvisorAssignment.objects.select_for_update().filter(pk=assignment.pk).first()
    if fresh is None:
        raise ValidationError(ASSIGNMENT_GONE)
    cohort = Cohort.of(fresh)
    fresh.delete()
    return not AdvisorAssignment.objects.filter(advisor__is_active=True, **cohort.filter()).exists()
