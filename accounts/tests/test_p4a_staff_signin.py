"""Polish v2 P4a: staff sign-in by university email, departments and display names (DEC-348)."""

from io import StringIO

from allauth.socialaccount.models import SocialAccount
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.html import escape

from academics import services as academic_services
from academics.models import Department
from accounts import identity, services
from accounts.adapters import DENIAL_MESSAGES
from accounts.models import AccountNameChange, StudentProfileChange, User
from accounts.presentation import hello

from .helpers import (
    GOOGLE_PROVIDERS,
    make_academics,
    make_advisor,
    make_student,
    make_super_admin,
    google_claims,
    google_sign_in,
)


def signed_in_user(client):
    user_id = client.session.get("_auth_user_id")
    return User.objects.filter(pk=user_id).first() if user_id else None


# --- Departments ---------------------------------------------------------------------------------

class DepartmentModelTests(TestCase):
    def test_software_engineering_is_seeded_and_active(self):
        department = Department.objects.get(code="se")
        self.assertEqual((department.name, department.is_active), ("Software Engineering", True))
        self.assertEqual(department.email_domain, "se.uol.edu.pk")

    def test_code_format(self):
        for code in ("cs", "ee2", "abcdefghij", "12"):
            with self.subTest(code=code):
                Department(code=code, name="X").full_clean()
        for code in ("", "a", "abcdefghijk", "CS", "c-s", "c s", "c.s", "cś"):
            with self.subTest(code=code), self.assertRaises(ValidationError):
                Department(code=code, name="X").full_clean()

    def test_reserved_codes_are_always_refused(self):
        for code in ("student", "www", "mail"):
            with self.subTest(code=code), self.assertRaisesMessage(ValidationError, "reserved"):
                academic_services.create_department(code, "Reserved")
        self.assertFalse(Department.objects.filter(code__in=("student", "www", "mail")).exists())

    def test_the_code_cannot_be_changed(self):
        department = Department.objects.get(code="se")
        department.code = "sw"
        with self.assertRaisesMessage(ValidationError, "can't be changed"):
            department.full_clean()
        with self.assertRaisesMessage(ValidationError, "can't be changed"):
            department.save()
        self.assertTrue(Department.objects.filter(code="se").exists())

    def test_create_lowercases_the_code_and_refuses_a_duplicate(self):
        department = academic_services.create_department(" CS ", "  Computer   Science ")
        self.assertEqual((department.code, department.name), ("cs", "Computer Science"))
        with self.assertRaises(ValidationError):
            academic_services.create_department("cs", "Again")

    def test_rename_changes_only_the_name(self):
        department = Department.objects.get(code="se")
        academic_services.rename_department(department, "Software Eng.")
        department.refresh_from_db()
        self.assertEqual((department.code, department.name), ("se", "Software Eng."))


class DeactivationGuardTests(TestCase):
    def test_a_department_with_active_staff_cannot_be_deactivated(self):
        make_super_admin()
        make_advisor()
        department = Department.objects.get(code="se")
        self.assertEqual(academic_services.active_staff_count(department), 2)
        with self.assertRaisesMessage(ValidationError, "has 2 active staff accounts"):
            academic_services.set_department_active(department, False)
        department.refresh_from_db()
        self.assertTrue(department.is_active)

    def test_inactive_staff_and_students_do_not_count(self):
        advisor = make_advisor()
        make_student()
        User.objects.filter(pk=advisor.pk).update(is_active=False)
        department = Department.objects.get(code="se")
        self.assertEqual(academic_services.active_staff_count(department), 0)
        academic_services.set_department_active(department, False)
        department.refresh_from_db()
        self.assertFalse(department.is_active)
        academic_services.set_department_active(department, True)
        department.refresh_from_db()
        self.assertTrue(department.is_active)


# --- The staff email rule ------------------------------------------------------------------------

class StaffEmailRuleTests(TestCase):
    def setUp(self):
        Department.objects.create(code="cs", name="Computer Science", is_active=False)

    def test_department_for_email(self):
        self.assertEqual(identity.department_for_email("Rizwan.Amin@SE.uol.edu.pk").code, "se")
        for email in ("rizwan@cs.uol.edu.pk", "rizwan@uol.edu.pk", "rizwan@xy.uol.edu.pk",
                      "12345678@student.uol.edu.pk", "rizwan@gmail.com", "@se.uol.edu.pk", ""):
            with self.subTest(email=email):
                self.assertIsNone(identity.department_for_email(email))

    def test_valid_and_invalid_staff_accounts(self):
        User.objects.create_user(email="rizwan.amin@se.uol.edu.pk", role=User.Role.BATCH_ADVISOR, full_name="R")
        cases = {
            "teacher@uol.edu.pk": "Use a department email, like name@se.uol.edu.pk.",
            "teacher@xy.uol.edu.pk": "No active department xy.",
            "teacher@cs.uol.edu.pk": "The Computer Science department is inactive.",
            "12345678@student.uol.edu.pk": "Use a department email",
            "teacher@gmail.com": "Use a department email",
        }
        for email, message in cases.items():
            for role in User.STAFF_ROLES:
                with self.subTest(email=email, role=role), self.assertRaisesMessage(ValidationError, message):
                    User.objects.create_user(email=email, role=role, full_name="T")
        self.assertEqual(User.objects.count(), 1)

    def test_no_staff_domain_setting_is_left(self):
        from django.conf import settings
        self.assertFalse(hasattr(settings, "UOL_STAFF_EMAIL_DOMAINS"))


@override_settings(DEBUG=False, DEMO_MODE=True, DEMO_STAFF_EMAILS=["teacher@gmail.com"])
class DemoServerTests(TestCase):
    """DEC-368: on a demo server (UOL_DEMO_MODE) the listed addresses, and only those, count as staff with DEBUG off."""

    def test_listed_address_is_staff_and_others_are_not(self):
        from accounts import identity
        self.assertTrue(identity.is_staff_email("teacher@gmail.com"))
        self.assertFalse(identity.is_staff_email("someone.else@gmail.com"))
        self.assertFalse(identity.is_staff_email("12345678@student.uol.edu.pk"))

    def test_listed_address_can_be_added_as_staff(self):
        admin = make_super_admin()
        user = services.create_staff_account(email="teacher@gmail.com", full_name="T", role=User.Role.BATCH_ADVISOR,
                                             actor=admin)
        self.assertEqual(user.role, User.Role.BATCH_ADVISOR)


@override_settings(DEBUG=False, DEMO_STAFF_EMAILS=["teacher@gmail.com"])
class PersonalGmailOutsideDebugTests(TestCase):
    def test_cannot_be_added_as_staff(self):
        admin = make_super_admin()
        with self.assertRaises(ValidationError):
            services.create_staff_account(email="teacher@gmail.com", full_name="T", role=User.Role.BATCH_ADVISOR,
                                          actor=admin)
        self.client.force_login(admin)
        response = self.client.post(reverse("super_admin_staff"), {"role": "batch_advisor", "email": "teacher@gmail.com",
                                                                   "full_name": "T"})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(email="teacher@gmail.com").exists())

    @override_settings(SOCIALACCOUNT_PROVIDERS=GOOGLE_PROVIDERS)
    def test_cannot_sign_in_even_with_an_existing_account(self):
        User.objects.create(email="teacher@gmail.com", role=User.Role.BATCH_ADVISOR, full_name="T")  # made while DEBUG
        response = google_sign_in(self.client, google_claims("teacher@gmail.com", hd=None))
        self.assertEqual(response.status_code, 403)
        self.assertIsNone(signed_in_user(self.client))
        self.assertFalse(SocialAccount.objects.exists())


# --- Sign-in -------------------------------------------------------------------------------------

@override_settings(SOCIALACCOUNT_PROVIDERS=GOOGLE_PROVIDERS)
class StaffSignInTests(TestCase):
    def assert_denied(self, claims, code):
        response = google_sign_in(self.client, claims)
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, "accounts/sign_in_denied.html")
        self.assertEqual(response.context["reason_code"], code)
        self.assertContains(response, escape(DENIAL_MESSAGES[code]), status_code=403)
        self.assertContains(response, "Try another account", status_code=403)
        self.assertIsNone(signed_in_user(self.client))
        return response

    def test_an_invited_department_email_signs_in(self):
        advisor = make_advisor()
        google_sign_in(self.client, google_claims(advisor.email, sub="sub-a"))
        self.assertEqual(signed_in_user(self.client), advisor)

    def test_an_uninvited_department_email_is_not_set_up(self):
        response = self.assert_denied(google_claims("new.teacher@se.uol.edu.pk"), "staff_not_set_up")
        self.assertContains(response, escape("Your account isn't set up yet. Ask your department's Super Admin."),
                            status_code=403)
        self.assertFalse(User.objects.exists())

    def test_an_uninvited_plain_uol_email_is_not_set_up(self):
        self.assert_denied(google_claims("new.teacher@uol.edu.pk"), "staff_not_set_up")

    def test_an_invited_account_whose_department_is_deactivated_is_refused(self):
        advisor = make_advisor()
        Department.objects.filter(code="se").update(is_active=False)
        self.assert_denied(google_claims(advisor.email, sub="sub-a", hd="uol.edu.pk"), "department_inactive")
        self.assertFalse(SocialAccount.objects.exists())

    def test_the_deactivated_departments_own_hd_gets_the_same_refusal(self):
        advisor = make_advisor()
        Department.objects.filter(code="se").update(is_active=False)
        self.assert_denied(google_claims(advisor.email, sub="sub-a", hd="se.uol.edu.pk"), "department_inactive")

    def test_an_already_linked_account_is_refused_after_deactivation_too(self):
        advisor = make_advisor()
        google_sign_in(self.client, google_claims(advisor.email, sub="sub-a"))
        self.client.logout()
        Department.objects.filter(code="se").update(is_active=False)
        self.assert_denied(google_claims(advisor.email, sub="sub-a", hd="uol.edu.pk"), "department_inactive")

    def test_an_old_plain_uol_staff_row_can_no_longer_sign_in(self):
        User.objects.create(email="old.teacher@uol.edu.pk", role=User.Role.BATCH_ADVISOR, full_name="Old")
        self.assert_denied(google_claims("old.teacher@uol.edu.pk"), "staff_not_set_up")
        self.assertFalse(SocialAccount.objects.exists())

    def test_hd_accepted_from_the_list_or_an_active_department(self):
        for index, hd in enumerate(("uol.edu.pk", "se.uol.edu.pk")):
            advisor = make_advisor(f"teacher{index}@se.uol.edu.pk")
            with self.subTest(hd=hd):
                google_sign_in(self.client, google_claims(advisor.email, sub=f"sub-{index}", hd=hd))
                self.assertEqual(signed_in_user(self.client), advisor)
                self.client.logout()

    def test_hd_refused_otherwise(self):
        Department.objects.create(code="cs", name="Computer Science", is_active=False)
        advisor = make_advisor()
        for hd in (None, "gmail.com", "cs.uol.edu.pk", "xy.uol.edu.pk", "evil.example"):
            with self.subTest(hd=hd):
                self.assert_denied(google_claims(advisor.email, sub="sub-a", hd=hd), "not_uol_google")
        self.assertFalse(SocialAccount.objects.exists())


# --- Names ---------------------------------------------------------------------------------------

class SuggestNameTests(TestCase):
    def test_examples(self):
        cases = {
            "nadia.mushtaq1@se.uol.edu.pk": "Nadia Mushtaq",
            "rizwan.amin@se.uol.edu.pk": "Rizwan Amin",
            "a.b-c_d@se.uol.edu.pk": "A B C D",
            "RIZWAN..AMIN@se.uol.edu.pk": "Rizwan Amin",
            "ali2khan@se.uol.edu.pk": "Alikhan",
            "1234@se.uol.edu.pk": "",
            "1.2_3@se.uol.edu.pk": "",
            "": "",
        }
        for email, name in cases.items():
            with self.subTest(email=email):
                self.assertEqual(identity.suggest_name_from_email(email), name)


@override_settings(SOCIALACCOUNT_PROVIDERS=GOOGLE_PROVIDERS)
class NamePriorityTests(TestCase):
    def setUp(self):
        self.admin = make_super_admin()

    def add(self, email, full_name=""):
        return services.create_staff_account(email=email, full_name=full_name, role=User.Role.BATCH_ADVISOR,
                                             actor=self.admin)

    def test_an_empty_or_kept_suggestion_is_suggested(self):
        self.assertEqual(self.add("nadia.mushtaq1@se.uol.edu.pk").name_source, User.NameSource.SUGGESTED)
        kept = self.add("rizwan.amin@se.uol.edu.pk", "Rizwan Amin")
        self.assertEqual((kept.full_name, kept.name_source), ("Rizwan Amin", User.NameSource.SUGGESTED))

    def test_nothing_to_suggest_and_nothing_typed_is_refused(self):
        with self.assertRaisesMessage(ValidationError, "Enter a full name."):
            self.add("1234@se.uol.edu.pk")

    def test_google_replaces_a_suggested_name_on_the_first_sign_in(self):
        user = self.add("nadia.mushtaq1@se.uol.edu.pk")
        google_sign_in(self.client, google_claims(user.email, sub="sub-n", name="Nadia Mushtaq Khan"))
        user.refresh_from_db()
        self.assertEqual((user.full_name, user.name_source), ("Nadia Mushtaq Khan", User.NameSource.GOOGLE))
        change = AccountNameChange.objects.get(user=user)
        self.assertEqual((change.old_value, change.new_value, change.changed_by), ("Nadia Mushtaq", "Nadia Mushtaq Khan", None))

    def test_the_admin_name_wins_over_google(self):
        user = self.add("rizwan.amin@se.uol.edu.pk", "Dr. Rizwan Amin")
        self.assertEqual(user.name_source, User.NameSource.ADMIN)
        google_sign_in(self.client, google_claims(user.email, sub="sub-r", name="Rizwan A."))
        user.refresh_from_db()
        self.assertEqual(user.full_name, "Dr. Rizwan Amin")
        self.assertFalse(AccountNameChange.objects.exists())

    def test_without_a_google_name_the_suggestion_stays(self):
        user = self.add("nadia.mushtaq1@se.uol.edu.pk")
        google_sign_in(self.client, google_claims(user.email, sub="sub-n", name=""))
        user.refresh_from_db()
        self.assertEqual((user.full_name, user.name_source), ("Nadia Mushtaq", User.NameSource.SUGGESTED))
        self.assertEqual(signed_in_user(self.client), user)

    def test_a_later_sign_in_never_changes_the_name(self):
        user = self.add("nadia.mushtaq1@se.uol.edu.pk")
        google_sign_in(self.client, google_claims(user.email, sub="sub-n", name="Nadia Mushtaq Khan"))
        self.client.logout()
        google_sign_in(self.client, google_claims(user.email, sub="sub-n", name="Someone Else"))
        user.refresh_from_db()
        self.assertEqual(user.full_name, "Nadia Mushtaq Khan")
        self.assertEqual(AccountNameChange.objects.count(), 1)

    def test_the_greeting_shows_no_digits_from_the_email(self):
        user = self.add("nadia.mushtaq1@se.uol.edu.pk")
        self.assertEqual(hello(user).split(", ")[1], "Nadia")


class EditNameTests(TestCase):
    def setUp(self):
        self.academics = make_academics()
        self.admin = make_super_admin()
        self.advisor = make_advisor()
        self.student = make_student(academics=self.academics)

    def test_every_role_can_open_and_change_only_their_own_name(self):
        for user in (self.admin, self.advisor, self.student):
            with self.subTest(role=user.role):
                self.client.force_login(user)
                page = self.client.get(reverse("account_name"))
                self.assertContains(page, user.email)
                self.assertContains(page, user.get_role_display())
                self.assertContains(page, "Locked")
                response = self.client.post(reverse("account_name"), {"full_name": f"New {user.role}"})
                self.assertRedirects(response, reverse("account_name"))
                user.refresh_from_db()
                self.assertEqual((user.full_name, user.name_source), (f"New {user.role}", User.NameSource.SELF))

    def test_the_department_is_shown(self):
        self.client.force_login(self.advisor)
        self.assertContains(self.client.get(reverse("account_name")), "Software Engineering")

    def test_the_page_never_takes_another_account(self):
        self.client.force_login(self.advisor)
        self.client.post(reverse("account_name") + f"?pk={self.admin.pk}", {"full_name": "Hijack", "pk": self.admin.pk})
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.full_name, "Head of Batch Advisors")

    def test_another_users_name_page_is_a_404_for_non_admins(self):
        for user in (self.advisor, self.student):
            self.client.force_login(user)
            response = self.client.post(reverse("super_admin_staff_name", args=[self.admin.pk]), {"full_name": "Hijack"})
            self.assertEqual(response.status_code, 404)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.full_name, "Head of Batch Advisors")

    def test_an_empty_name_is_refused(self):
        self.client.force_login(self.advisor)
        response = self.client.post(reverse("account_name"), {"full_name": "   "})
        self.assertEqual(response.status_code, 400)
        self.advisor.refresh_from_db()
        self.assertEqual(self.advisor.full_name, "Test Advisor")

    def test_the_avatar_menu_links_to_edit_name(self):
        self.client.force_login(self.advisor)
        self.assertContains(self.client.get(reverse("advisor_home")), f'href="{reverse("account_name")}"')

    def test_anonymous_goes_to_sign_in(self):
        response = self.client.get(reverse("account_name"))
        self.assertEqual(response.status_code, 302)


class NameAuditTests(TestCase):
    def setUp(self):
        self.academics = make_academics()
        self.admin = make_super_admin()
        self.advisor = make_advisor()
        self.student = make_student(academics=self.academics)

    def test_every_name_change_is_audited_for_every_role(self):
        services.set_account_name(self.advisor, "Self Advisor", actor=self.advisor)
        services.set_account_name(self.advisor, "Admin Advisor", actor=self.admin)
        services.set_account_name(self.admin, "Self Admin", actor=self.admin)
        services.set_account_name(self.student, "Self Student", actor=self.student)
        services.set_account_name(self.student, "Admin Student", actor=self.admin)
        services.set_account_name(self.advisor, "Admin Advisor", actor=self.admin)  # unchanged: no record

        staff = list(AccountNameChange.objects.order_by("pk").values_list("user", "old_value", "new_value", "changed_by"))
        self.assertEqual(staff, [
            (self.advisor.pk, "Test Advisor", "Self Advisor", self.advisor.pk),
            (self.advisor.pk, "Self Advisor", "Admin Advisor", self.admin.pk),
            (self.admin.pk, "Head of Batch Advisors", "Self Admin", self.admin.pk),
        ])
        student = list(StudentProfileChange.objects.order_by("pk").values_list("field_name", "old_value", "new_value",
                                                                               "changed_by"))
        self.assertEqual(student, [("full_name", "Test Student", "Self Student", self.student.pk),
                                   ("full_name", "Self Student", "Admin Student", self.admin.pk)])
        self.advisor.refresh_from_db()
        self.assertEqual(self.advisor.name_source, User.NameSource.ADMIN)

    def test_the_staff_page_shows_the_name_history(self):
        services.set_account_name(self.advisor, "Dr. Test Advisor", actor=self.admin)
        self.client.force_login(self.admin)
        html = self.client.get(reverse("super_admin_staff_detail", args=[self.advisor.pk])).content.decode()
        self.assertIn("Name history", html)
        self.assertIn("<s>Test Advisor</s>", html)
        self.assertIn(">Dr. Test Advisor<", html)


# --- Pages ---------------------------------------------------------------------------------------

class DepartmentsPageTests(TestCase):
    def setUp(self):
        self.academics = make_academics()
        self.admin = make_super_admin()
        self.client.force_login(self.admin)

    def test_the_page_lists_departments_with_their_email_pattern(self):
        html = self.client.get(reverse("super_admin_departments")).content.decode()
        self.assertIn("Software Engineering", html)
        self.assertIn("name@se.uol.edu.pk", html)
        self.assertIn("1 active staff", html)
        self.assertIn('id="dialog-add-department"', html)
        self.assertIn(">Departments</span>", html)  # the fourth Configuration item

    def test_add_edit_and_toggle(self):
        response = self.client.post(reverse("super_admin_department_add"), {"new-code": "CS", "new-name": "Computer Science"})
        self.assertRedirects(response, reverse("super_admin_departments"))
        cs = Department.objects.get(code="cs")
        self.client.post(reverse("super_admin_department_edit", args=[cs.pk]),
                         {f"dept-{cs.pk}-name": "Computer Sciences", f"dept-{cs.pk}-code": "zz"})
        cs.refresh_from_db()
        self.assertEqual((cs.code, cs.name), ("cs", "Computer Sciences"))
        self.client.post(reverse("super_admin_department_active", args=[cs.pk]), {"active": "0"})
        cs.refresh_from_db()
        self.assertFalse(cs.is_active)

    def test_a_reserved_code_reopens_the_dialog_with_the_error(self):
        response = self.client.post(reverse("super_admin_department_add"), {"new-code": "www", "new-name": "Web"})
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "This code is reserved.", status_code=400)
        self.assertContains(response, 'id="dialog-add-department" aria-labelledby="add-department-title" data-open-on-load',
                            status_code=400)

    def test_deactivating_a_department_with_active_staff_is_refused_with_the_count(self):
        se = Department.objects.get(code="se")
        response = self.client.post(reverse("super_admin_department_active", args=[se.pk]), {"active": "0"}, follow=True)
        self.assertContains(response, "Software Engineering has 1 active staff account")
        se.refresh_from_db()
        self.assertTrue(se.is_active)

    def test_the_deactivate_button_is_disabled_while_it_has_active_staff(self):
        """DEC-363: the button matches the rule the page states."""
        html = self.client.get(reverse("super_admin_departments")).content.decode()
        self.assertIn('disabled aria-label="Deactivate Software Engineering (it has active staff)"', html)
        cs = Department.objects.create(code="cs", name="Computer Science")
        html = self.client.get(reverse("super_admin_departments")).content.decode()
        self.assertIn('aria-label="Deactivate Computer Science">Deactivate</button>', html)

    def test_nothing_is_deleted(self):
        se = Department.objects.get(code="se")
        self.assertEqual(self.client.delete(reverse("super_admin_department_active", args=[se.pk])).status_code, 405)


class SuperAdminOnlyTests(TestCase):
    def test_the_departments_pages_and_the_live_check_are_a_404_for_other_roles(self):
        academics = make_academics()
        se = Department.objects.get(code="se")
        urls = [("get", reverse("super_admin_departments")),
                ("get", reverse("super_admin_staff_email_check") + "?email=a@se.uol.edu.pk"),
                ("post", reverse("super_admin_department_add")),
                ("post", reverse("super_admin_department_edit", args=[se.pk])),
                ("post", reverse("super_admin_department_active", args=[se.pk]))]
        for user in (make_advisor(), make_student(academics=academics)):
            self.client.force_login(user)
            for method, url in urls:
                with self.subTest(role=user.role, url=url):
                    self.assertEqual(getattr(self.client, method)(url, {"active": "0"} if method == "post" else {}).status_code, 404)
        self.client.logout()
        for method, url in urls:
            self.assertEqual(getattr(self.client, method)(url).status_code, 302)
        se.refresh_from_db()
        self.assertTrue(se.is_active)


class LiveEmailCheckTests(TestCase):
    def setUp(self):
        Department.objects.create(code="cs", name="Computer Science", is_active=False)
        self.client.force_login(make_super_admin())

    def check(self, email):
        return self.client.get(reverse("super_admin_staff_email_check"), {"email": email}).json()

    def test_answers(self):
        self.assertEqual(self.check("nadia.mushtaq1@se.uol.edu.pk"),
                         {"ok": True, "message": "Software Engineering", "name": "Nadia Mushtaq"})
        self.assertEqual(self.check("rizwan@xy.uol.edu.pk")["message"], "No active department xy.")
        self.assertFalse(self.check("rizwan@cs.uol.edu.pk")["ok"])
        self.assertIn("department email", self.check("rizwan@uol.edu.pk")["message"])
        self.assertEqual(self.check("rizwan.amin"), {"ok": False, "message": "", "name": "Rizwan Amin"})

    def test_the_add_staff_dialog_uses_it(self):
        html = self.client.get(reverse("super_admin_staff")).content.decode()
        dialog = html[html.index('id="dialog-add-staff"'):]
        self.assertIn(f'data-email-check-url="{reverse("super_admin_staff_email_check")}"', dialog)
        self.assertIn('id="staff-email-status"', dialog)
        self.assertIn("data-suggested-name", dialog)
        self.assertLess(dialog.index('name="email"'), dialog.index('name="full_name"'))

    def test_adding_staff_with_an_empty_name_uses_the_suggestion(self):
        response = self.client.post(reverse("super_admin_staff"), {"role": "batch_advisor",
                                                                   "email": "nadia.mushtaq1@se.uol.edu.pk", "full_name": ""})
        user = User.objects.get(email="nadia.mushtaq1@se.uol.edu.pk")
        self.assertRedirects(response, reverse("super_admin_staff_detail", args=[user.pk]))
        self.assertEqual((user.full_name, user.name_source), ("Nadia Mushtaq", User.NameSource.SUGGESTED))


# --- Demo data -----------------------------------------------------------------------------------

@override_settings(DEBUG=True, DEMO_STAFF_EMAILS=[])
class SeedDemoRenameTests(TestCase):
    def test_old_unlinked_demo_rows_are_renamed_and_nothing_else_is_touched(self):
        old_admin = User.objects.create(email="demo.admin@uol.edu.pk", role=User.Role.SUPER_ADMIN, full_name="Demo Super Admin")
        linked = User.objects.create(email="demo.advisor@uol.edu.pk", role=User.Role.BATCH_ADVISOR, full_name="Linked")
        SocialAccount.objects.create(user=linked, provider="google", uid="sub-linked")
        other = User.objects.create(email="someone@uol.edu.pk", role=User.Role.BATCH_ADVISOR, full_name="Other")

        call_command("seed_demo", stdout=StringIO())

        old_admin.refresh_from_db()
        self.assertEqual(old_admin.email, "demo.admin@se.uol.edu.pk")
        self.assertEqual(User.objects.get(pk=linked.pk).email, "demo.advisor@uol.edu.pk")
        self.assertEqual(User.objects.get(pk=other.pk).email, "someone@uol.edu.pk")
        self.assertTrue(User.objects.filter(email="demo.advisor@se.uol.edu.pk").exists())
        self.assertFalse(User.objects.filter(email="demo.admin@uol.edu.pk").exists())
