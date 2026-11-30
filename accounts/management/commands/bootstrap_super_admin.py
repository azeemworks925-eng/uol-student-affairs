from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from accounts.services import BootstrapError, bootstrap_super_admin


class Command(BaseCommand):
    help = (
        "Create the initial Super Admin account (DEC-203). Refuses to run if a Super Admin "
        "already exists. No password is set: the Super Admin signs in with Google. Run it after "
        "`migrate`: the email must belong to an active department (DEC-348)."
    )

    def add_arguments(self, parser):
        parser.add_argument("--email", help="Department staff email, <name>@<code>.uol.edu.pk. "
                                            "Defaults to UOL_FIRST_SUPER_ADMIN_EMAIL from .env.")
        parser.add_argument("--full-name", default="", help="Optional. Without it, the name is suggested from "
                                                           "the email, and Google's profile name replaces it "
                                                           "on the first sign-in.")

    def handle(self, *args, email=None, full_name="", **options):
        email = (email or settings.UOL_FIRST_SUPER_ADMIN_EMAIL or "").strip()
        if not email:
            raise CommandError("Give --email, or set UOL_FIRST_SUPER_ADMIN_EMAIL in .env.")
        try:
            user = bootstrap_super_admin(email=email, full_name=full_name or "")
        except BootstrapError as exc:
            raise CommandError(str(exc)) from exc
        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages)) from exc
        self.stdout.write(
            self.style.SUCCESS(
                f"Super Admin {user.full_name} created for {user.email}. "
                "Sign in with this Google account to activate it."
            )
        )
