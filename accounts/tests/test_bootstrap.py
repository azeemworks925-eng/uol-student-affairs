from io import StringIO

from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from academics.models import Department

from accounts.models import User

from .helpers import STUDENT_EMAIL, make_advisor


def bootstrap(email="Head.Advisor@se.UOL.edu.pk", full_name="Head Advisor"):
    out = StringIO()
    call_command("bootstrap_super_admin", email=email, full_name=full_name, stdout=out)
    return out.getvalue()


class BootstrapSuperAdminTests(TestCase):
    def test_creates_the_first_super_admin_without_password(self):
        output = bootstrap()

        head = User.objects.get()
        self.assertEqual(head.email, "head.advisor@se.uol.edu.pk")
        self.assertEqual(head.full_name, "Head Advisor")
        self.assertEqual(head.role, User.Role.SUPER_ADMIN)
        self.assertEqual((head.is_staff, head.is_superuser, head.is_active), (True, True, True))
        self.assertFalse(head.has_usable_password())
        self.assertIn("Sign in with this Google account", output)

    def test_refuses_once_a_super_admin_exists(self):
        bootstrap()
        with self.assertRaisesMessage(CommandError, "already exists"):
            bootstrap(email="second@se.uol.edu.pk")
        self.assertEqual(User.objects.count(), 1)

    def test_refuses_non_staff_emails(self):
        for email in (STUDENT_EMAIL, "head@gmail.com", "not-an-email"):
            with self.subTest(email=email), self.assertRaises(CommandError):
                bootstrap(email=email)
        self.assertFalse(User.objects.exists())

    def test_refuses_an_email_that_already_has_an_account(self):
        make_advisor("head.advisor@se.uol.edu.pk")
        with self.assertRaisesMessage(CommandError, "already exists"):
            bootstrap()
        self.assertFalse(User.objects.filter(role=User.Role.SUPER_ADMIN).exists())

    def test_without_a_full_name_the_name_is_suggested_from_the_email(self):
        call_command("bootstrap_super_admin", email="nadia.mushtaq1@se.uol.edu.pk", stdout=StringIO())
        head = User.objects.get()
        self.assertEqual(head.full_name, "Nadia Mushtaq")
        self.assertEqual(head.name_source, User.NameSource.SUGGESTED)

    def test_a_typed_full_name_is_the_admin_name(self):
        bootstrap(full_name="Dr. Head Advisor")
        self.assertEqual(User.objects.get().name_source, User.NameSource.ADMIN)

    def test_typing_exactly_the_suggestion_keeps_it_suggested(self):
        bootstrap(full_name="Head Advisor")  # what head.advisor@ suggests
        self.assertEqual(User.objects.get().name_source, User.NameSource.SUGGESTED)

    @override_settings(UOL_FIRST_SUPER_ADMIN_EMAIL="Rizwan.Amin@se.uol.edu.pk")
    def test_the_email_falls_back_to_the_env_setting(self):
        call_command("bootstrap_super_admin", stdout=StringIO())
        head = User.objects.get()
        self.assertEqual((head.email, head.full_name, head.role),
                         ("rizwan.amin@se.uol.edu.pk", "Rizwan Amin", User.Role.SUPER_ADMIN))

    @override_settings(UOL_FIRST_SUPER_ADMIN_EMAIL="rizwan.amin@se.uol.edu.pk")
    def test_the_flag_wins_over_the_env_setting(self):
        bootstrap(email="head@se.uol.edu.pk")
        self.assertEqual(User.objects.get().email, "head@se.uol.edu.pk")

    @override_settings(UOL_FIRST_SUPER_ADMIN_EMAIL="rizwan.amin@se.uol.edu.pk")
    def test_a_second_run_from_the_env_is_refused(self):
        call_command("bootstrap_super_admin", stdout=StringIO())
        with self.assertRaisesMessage(CommandError, "already exists"):
            call_command("bootstrap_super_admin", email="other@se.uol.edu.pk", stdout=StringIO())
        self.assertEqual(User.objects.count(), 1)

    @override_settings(UOL_FIRST_SUPER_ADMIN_EMAIL="")
    def test_requires_an_email_from_the_flag_or_the_env(self):
        with self.assertRaisesMessage(CommandError, "UOL_FIRST_SUPER_ADMIN_EMAIL"):
            call_command("bootstrap_super_admin", stdout=StringIO())
        self.assertFalse(User.objects.exists())

    def test_refuses_plain_uol_and_unknown_or_inactive_departments(self):
        Department.objects.create(code="cs", name="Computer Science", is_active=False)
        for email in ("head@uol.edu.pk", "head@xy.uol.edu.pk", "head@cs.uol.edu.pk", "head@student.uol.edu.pk"):
            with self.subTest(email=email), self.assertRaises(CommandError):
                bootstrap(email=email)
        self.assertFalse(User.objects.exists())

    @override_settings(DEBUG=False, DEMO_STAFF_EMAILS=["head@gmail.com"])
    def test_a_demo_gmail_address_is_refused_when_debug_is_off(self):
        with self.assertRaises(CommandError):
            bootstrap(email="head@gmail.com")
        self.assertFalse(User.objects.exists())

    def test_there_is_no_web_path_that_creates_a_super_admin_without_one(self):
        # Every staff page needs a signed-in Super Admin; with none, Add staff is a sign-in redirect.
        response = self.client.post(reverse("super_admin_staff"), {"role": "super_admin", "email": "x@se.uol.edu.pk",
                                                                    "full_name": "X"})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(User.objects.exists())
