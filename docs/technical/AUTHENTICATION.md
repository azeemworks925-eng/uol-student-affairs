# Authentication and Account Foundation

**Status:** Implemented and tested with simulated Google responses. **Not yet verified with a real UOL Google account** (see section 8).
**Related decisions:** DEC-010 to DEC-016, DEC-020, DEC-021, DEC-200 to DEC-205, DEC-210 to DEC-212, DEC-327. Open items O2, O3, O20 and O26.

## 1. Sign-in flow

Every role uses one sign-in page with one "Sign in with Google" button. There is no role selector (DEC-010, DEC-200).

1. The user submits the sign-in form. This is a CSRF-protected POST; a GET only shows a confirmation page.
2. They are redirected to Google with a one-time `state` value and a PKCE challenge, requesting only the `openid email profile` scopes.
3. Google redirects back with an authorization code. The server exchanges it for an ID token directly with Google over TLS.
4. django-allauth validates the ID token's issuer (`https://accounts.google.com`), audience (our client ID), expiry and `state`.
5. `accounts.adapters.PortalSocialAccountAdapter` applies the portal's identity rules (section 3).
6. The user is signed in and returned to the page they were opening (`next`), or sent to `/`, which redirects by stored role. A student who has not registered is sent to registration first.

Google's OAuth tokens are not stored (`SOCIALACCOUNT_STORE_TOKENS = False`). Only the identity claims are kept, in allauth's `SocialAccount.extra_data`.

### Session and return behaviour (DEC-327)

- **Idle timeout.** A session ends after 30 minutes without activity. `SESSION_SAVE_EVERY_REQUEST` makes every request extend it.
- **Timed-out or signed-out message.** `SessionMarkerMiddleware` sets a cookie, `sa_had_session=1`, while someone is signed in and clears it on sign-out. If the cookie is there but the session is not, the session timed out, so the sign-in page says so once. The cookie holds no personal data and grants no access.
- **Back where you left off.** `next` travels through the Google sign-in POST. `PortalAccountAdapter.is_safe_url` accepts only same-site paths. A page in another role's area goes Home instead of showing a 403. A form sent after the timeout returns to the page the form was on, because its POST-only address cannot be opened with a GET. The text typed into that form is not kept.
- **Choose an account.** Every sign-in sends `prompt=select_account`.
- **Refused sign-in.** `accounts/sign_in_denied.html` shows the email used, the reason, a "Try another account" button that restarts Google sign-in, and a link to the landing page.

## 2. Approved authentication library

**django-allauth 65.22.1** with its Google provider (`requirements.txt` pins it and its dependencies). Reasons:

- It is very actively maintained.
- It validates Google ID tokens and protects against login CSRF, using a POST start, a `state` parameter and PKCE.
- It binds each Google identity to one user through a unique `(provider, uid)` record.
- Its adapter hooks let the portal decide account matching without patching the library.

`SOCIALACCOUNT_ONLY = True` removes password login, sign-up, password reset and email-confirmation URLs entirely. The Django admin's password login page is replaced by a redirect to the Google sign-in page.

On signatures: when the ID token arrives through the direct server-to-Google exchange, allauth skips signature verification, as OpenID Connect Core 1.0 section 3.1.3.7 allows. It always checks the issuer, audience and expiry. Tokens posted by browsers to `/accounts/google/login/token/` (Google One Tap) are signature-verified against Google's published keys.

## 3. Identity rules

All rules are in `accounts/identity.py` and `accounts/adapters.py`.

| Rule | Detail |
|---|---|
| Email normalization | The whole address is lowercased and stripped, everywhere: creation, validation, admin forms, sync and async lookups. |
| Verified email | Google's `email_verified` claim must be true. |
| Hosted domain | By default Google's `hd` claim must be present and either listed in `UOL_GOOGLE_ALLOWED_HOSTED_DOMAINS` or be an active department's own domain, for example `se.uol.edu.pk` (DEC-350). Only Google Workspace accounts carry `hd`, so personal Google accounts are refused. A deactivated department's own domain is refused as `department_inactive`. Which `hd` a real department account sends is not verified yet; see section 8. |
| Student email | Exactly eight digits followed by `@student.uol.edu.pk` (DEC-011). The SAP ID is extracted from it and never typed by the student. |
| Staff email | `<name>@<code>.uol.edu.pk`, where `<code>` is an **active** Department (Configuration → Departments; DEC-348, DEC-350). One function, `identity.department_for_email`, decides it for both account creation and sign-in. Plain `@uol.edu.pk` is not a staff address. The codes `student`, `www` and `mail` are reserved, so the student domain is never a staff domain. `DEMO_STAFF_EMAILS` is the only exception, and only while `DEBUG` is True. |
| Known Google identity | Signs in to its linked account. If the Google email no longer matches the account's email, sign-in is refused. |
| Unknown Google identity, existing account | It is linked to the account with the same email. This is how Super Admin-created accounts are activated. If that account is already linked to a different Google identity, sign-in is refused. |
| Unknown Google identity, no account | Only a valid student email may sign up (DEC-012). Any other email is refused, because staff accounts are created only by the Super Admin (DEC-013). A `@uol.edu.pk` or `@<code>.uol.edu.pk` address gets `staff_not_set_up`: "Your account isn't set up yet. Ask your department's Super Admin." |
| Staff account, department inactive | An invited staff account whose department has been deactivated is refused as `department_inactive`, both on its first sign-in and once linked. A staff account whose email is no department email at all (for example an old `@uol.edu.pk` row) is refused as `staff_not_set_up`. |
| Display name (DEC-348) | The name the Super Admin typed wins. A name left as the suggestion parsed from the email (`nadia.mushtaq1` → "Nadia Mushtaq") is replaced by Google's `name` claim on the first sign-in, if there is one. Later sign-ins never change a name. |
| Inactive account | Sign-in is refused, and existing sessions stop working on their next request. |
| Linking extra accounts | Not supported. Connecting or disconnecting Google accounts is refused. |

## 4. Account model

| Topic | Implementation |
|---|---|
| Roles (review M1) | `role` is the single source of truth. `User.save()` sets `is_staff` and `is_superuser` to true only for the Super Admin and false for everyone else, whatever was passed in. Only the Super Admin can open the Django admin. |
| Validation (review M2) | `create_user()` runs full model validation: email format, a known role, the role's email rule, and uniqueness. |
| Full name | `User.full_name`, collected at student registration (DEC-201); for staff, typed by the Super Admin or suggested from the email (DEC-348). `User.name_source` records where it came from: suggested, admin, google or self. Every user can change their own name at Edit name (`/account/name/`). `first_name`/`last_name` remain from Django's base model but are unused. |
| SAP ID | `StudentProfile.sap_id`: unique, not editable, always derived from the student email on save. |
| Department | `StudentProfile.department`, fixed at "Software Engineering" (DEC-201). |
| Deactivation | `is_active = False`. Accounts, student profiles and audit records cannot be deleted in the admin (DEC-212). Advisor assignments can be removed, because assignments change (DEC-204). |
| Email and role | Fixed after creation in the admin. The email is the Google identity, and the role defines the account type. |
| Audit (DEC-211, DEC-348) | `StudentProfileChange` records changes to a registered student's full name, batch, semester and section: old and new values, who made the change, and when. `AccountNameChange` records every other account's name changes (`changed_by` is empty for the name taken from Google). Both go through `services.set_account_name`. |
| Departments (DEC-348) | `academics.Department`: code (unique, 2 to 10 lowercase letters or digits, fixed once created), name and `is_active`. Seeded with `se` = Software Engineering. Never deleted; a department with active staff accounts can't be deactivated. |
| Academic structure (DEC-020, DEC-210) | The `academics` app holds `Batch`, `Semester` and `Section` with `is_active` flags. They cannot be deleted. Inactive entries are not offered at registration. |

| Advisor assignments | `AdvisorAssignment` links a Batch Advisor to one **cohort**: the exact batch + semester + section combination (DEC-205). All three are required. Each advisor and cohort pair is unique. Several advisors may share a cohort, and one advisor may hold several cohorts (DEC-204). |

Migrations:
- `academics/0001_initial` and `accounts/0002_account_foundation` are additive; `accounts/0001_initial` is unchanged.
- `accounts/0003_advisor_assignment_batch` adds the required batch and replaces the unique constraint, changing it from advisor + semester + section to advisor + batch + semester + section.
  - A batch cannot be inferred for an assignment made before batches were part of the scope, and guessing would give an advisor access to the wrong students. So the migration's first step refuses to continue if any assignments exist.
  - It does this before any schema change, which matters because MySQL cannot roll back schema changes. Nothing is changed or deleted, and the error message lists each assignment.
  - Recovery: record the listed assignments, remove them, run `migrate` again, then re-create each with its batch.
  - Both the refusal and the normal path are covered by `accounts/tests/test_migrations.py`.

## 5. Staff accounts and the initial Super Admin

**Initial Super Admin (O26; DEC-203, DEC-350).** Run on the server, after `python manage.py migrate` (the department table and its `se` seed must exist):

```
python manage.py bootstrap_super_admin --email rizwan.amin@se.uol.edu.pk --full-name "Dr. Rizwan Amin"
python manage.py bootstrap_super_admin          # email from UOL_FIRST_SUPER_ADMIN_EMAIL in .env
```

The command:
- runs only when no Super Admin exists, so a second run is refused;
- takes `--email`, or else `UOL_FIRST_SUPER_ADMIN_EMAIL` from `.env`;
- requires a staff email of an active department (with `DEBUG` off, a Gmail address in `DEMO_STAFF_EMAILS` is refused);
- takes an optional `--full-name`; without it, the name suggested from the email is used, and Google's profile name replaces it on the first sign-in;
- sets no password.

The Super Admin then signs in with Google. The first sign-in links their Google identity to the account. Because the command needs shell access to the server, it cannot be triggered from the web.

**Departments (DEC-348).** Configuration → Departments (Super Admin only; a 404 for other roles) lists each department with its email pattern, for example `name@se.uol.edu.pk`. The Super Admin adds a department (code and name), edits its name, and activates or deactivates it. The code never changes and nothing is deleted. Deactivation is refused while the department has active staff accounts; the page shows the count.

**Staff (DEC-013, DEC-348).** The Super Admin adds Batch Advisors and Super Admins on People → Staff. As the department email is typed, the dialog shows the department's name (or "No active department xy") and fills the name box with the suggested name, which stays editable. The Django admin (Accounts → Users → Add) still works as a fallback, with name, official email and role. No password is set. The advisor's first Google sign-in with that email activates the account; the user list shows "Google sign-in: Linked" or "Not signed in yet". Cohorts (batch, semester and section, all required) are assigned on the advisor's page or under Accounts → Advisor assignments. One advisor may hold several cohorts, and several advisors may share a cohort (DEC-204). There is no self-registration.

Django's own `createsuperuser` command still works, but it creates a password that no page accepts. Use `bootstrap_super_admin`.

## 6. Access control for later modules

From `accounts.permissions`:

- Decorators: `student_required`, `batch_advisor_required`, `super_admin_required`, and `role_required(*roles)`. They redirect anonymous users to sign-in and return 403 for any other role.
- `visible_student_profiles(user)`: everything for the Super Admin, only students in the advisor's assigned cohorts for a Batch Advisor, only their own profile for a student, and nothing for inactive or anonymous users.
- `can_access_cohort(user, batch, semester, section)`: the same rule for a single cohort.

A cohort matches only when **all three** of batch, semester and section match. An advisor assigned to Fall 2024, Semester 4, Section A cannot see Spring 2025, Semester 4, Section A. When a later module scopes its own records, such as complaints, it must filter on all three fields as well, for example through the profile of the student who owns the record.

Access is decided only from the stored role and assignments, never from URL or request parameters. `StudentRegistrationMiddleware` keeps unregistered students on the registration page whatever URL they request.

## 7. Configuration

| Variable | Purpose | Default |
|---|---|---|
| `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET` | OAuth client. Without both, the sign-in page says Google is not configured. | empty |
| `UOL_GOOGLE_REQUIRE_HOSTED_DOMAIN` | Require the `hd` claim | `True` |
| `UOL_GOOGLE_ALLOWED_HOSTED_DOMAINS` | Accepted `hd` values. An active department's own domain is accepted as well (DEC-350). | `student.uol.edu.pk,uol.edu.pk` |
| `UOL_FIRST_SUPER_ADMIN_EMAIL` | The first Super Admin's email for `bootstrap_super_admin` when `--email` is not given | empty |
| `DEMO_STAFF_EMAILS` | Laptop demo only. Comma-separated addresses that may sign in as staff while `DEBUG` is True. The account must already exist and the email must be verified. Ignored when `DEBUG` is False. `seed_demo` makes the first a Super Admin and the second a Batch Advisor of both demo cohorts. | empty |
| `DJANGO_SESSION_COOKIE_AGE` | Idle timeout in seconds; every request extends it | `1800` (30 minutes) |
| `DJANGO_SECURE_COOKIES` | Secure-only session and CSRF cookies | `True` whenever `DEBUG` is off |

Staff email domains are not a setting: they come from the active Department rows (DEC-348). `UOL_STAFF_EMAIL_DOMAINS` was removed in P4a. Secrets live only in `.env`, which is never committed. Session cookies are HttpOnly with `SameSite=Lax`, which keeps the session across Google's top-level redirect back.

**Local setup.** In Google Cloud Console, create an OAuth client of type "Web application" with the authorized redirect URI `http://localhost:8000/accounts/google/login/callback/`. Then put the client ID and secret in `.env`. Open the site at `http://localhost:8000`, so the address matches that redirect URI. A manual end-to-end test needs a real Google account that passes the identity rules. The only development exception is `DEMO_STAFF_EMAILS`, which still needs a real, verified Google account and an existing portal account. While the Google app is in "Testing" status, each account must also be listed as a test user.

## 8. External verification required

**Student sign-in has worked once; staff sign-in is still to be verified.** The owner reports that a real `@student.uol.edu.pk` Google sign-in worked locally on 2026-11-23 (so, for students, items 1, 2 and 4 held on that day for a test user). Nothing below has been verified for staff: no real `<name>@<code>.uol.edu.pk` account has signed in. The automated tests prove the portal's logic against simulated Google responses only. Before claiming that UOL accounts work, confirm each item and record the outcome in `DEVELOPMENT_LOG.md`:

1. **UOL uses Google Workspace for students and staff.** `@student.uol.edu.pk` and the department staff addresses (`@se.uol.edu.pk`, DEC-348) must be Google Workspace accounts, not Microsoft 365 or another provider. If students are not on Google Workspace, Google sign-in with those addresses is not possible as designed.
2. **UOL permits the app.**
   - The Workspace administrator's API controls ("third-party app access") may block unconfigured apps. If so, UOL IT must allow or trust this app's OAuth client ID.
   - Ask UOL IT whether apps requesting only basic sign-in information (`openid email profile`) are allowed for students and staff.
3. **The actual `hd` values (still unverified).** We do not know which `hd` a real `@se.uol.edu.pk` account sends: its own domain `se.uol.edu.pk` (accepted while the department is active) or the organization's primary domain `uol.edu.pk` (accepted through `UOL_GOOGLE_ALLOWED_HOSTED_DOMAINS`). Both are accepted today, so neither guess locks staff out, but the list should be narrowed to what is observed. Sign in once with a real student account and a real staff account. Inspect `SocialAccount.extra_data["hd"]` in the admin, then set `UOL_GOOGLE_ALLOWED_HOSTED_DOMAINS` to those values. A secondary domain may report the organization's primary domain instead of the email's domain. If the claim is absent, Workspace is not in use (item 1).
4. **`email_verified` is true** for UOL accounts in the same test.
5. **Department staff addresses** for Batch Advisors and the Super Admin (O2). `<name>@<code>.uol.edu.pk` (DEC-348) comes from the teacher's feedback; that `se.uol.edu.pk` exists as a mail domain with Google accounts, and the codes of other departments, are not verified.
6. **OAuth consent screen and publishing.**
   - A Google Cloud project outside UOL's Workspace organization must use the "External" user type.
   - While the app is in "Testing" status, only listed test users can sign in.
   - Check Google's current requirements for moving to "In production" with only the basic scopes.
   - A project created inside UOL's Workspace organization by UOL IT could use the "Internal" user type instead. That decision belongs to UOL.

## 9. Known limitations

- **MySQL warning W036 during `migrate`.** MySQL cannot enforce two conditional unique constraints on allauth's `EmailAddress` table. The portal's identity guarantees do not depend on that table; they rest on `User.email UNIQUE` and `SocialAccount (provider, uid) UNIQUE`.
- **Google One Tap endpoint.** allauth also exposes `/accounts/google/login/token/`. It verifies signatures and goes through the same adapter rules.
- **Sign-in pages (P3a, DEC-347).** The sign-in page is a split screen; the sign-in denied, registration and error (400, 403, 404, 500) pages use the compact card (`templates/layouts/auth.html`; `500.html` stands alone). The django-allauth pages a user can reach (sign-out confirmation, sign-in cancelled, sign-in error, account inactive) are overridden in `templates/account/` and `templates/socialaccount/`; any other allauth page falls back to the same layout through `templates/allauth/layouts/base.html`. Sign-out is always a POST.
