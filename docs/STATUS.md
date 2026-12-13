# Project status

**As of:** 2026-12-14 · **Course demo:** held on 2026-11-26 · **Now:** building toward the final submission

**Feature-complete and live (v1.0, 14 Dec 2026). Final QA done; CSS consolidation is left as known debt.**

An independent BS Software Engineering student project. It is not an official University of
Lahore system. For the full history, see [`DEVELOPMENT_LOG.md`](DEVELOPMENT_LOG.md); for every
decision, see [`decisions/DECISIONS.md`](decisions/DECISIONS.md).

## What is built

Every V1 module is merged into `main`:

| Module | App | What it covers |
|---|---|---|
| Sign-in and accounts | `accounts` | Google sign-in for every role, student self-registration (with gender; students registered earlier complete it at their next sign-in), staff sign-in by department email (`<name>@<code>.uol.edu.pk`, invite-only), Edit name for every user, a 30-minute idle timeout, role home pages, and CR/GR assignment through a picker page (a GR must be female; no Swap) |
| Super Admin management | `accounts`, `academics` | Portal pages for Students, Staff, Academic Structure (the DSA department tree), Academic Terms and Departments. The Django admin is kept only as a fallback. |
| Complaints | `complaints` | Submission, workflow and history; the Batch Advisor and Super Admin workspaces; categories; owner assignment; DSA sorting, search, "Go to reference", "Next complaint" and duplicate warnings |
| Analytics | `complaints` | Super Admin Overview for the current term; every cohort is shown with its real count (suppression removed, DEC-339) |
| Notifications | `notifications` | In-app notifications and the bell |
| Student Voice | `voice` | Ideas, Questions and Feedback, with advisor answers and replies |
| Meetings | `meetings` | Requests, confirm / suggest / decline / cancel, Month / Week / List calendar, overlap warnings, and Add to Google Calendar / .ics on confirmed meetings |
| Section issues | `issues` | CR/GR-raised section issues, anonymous support counts, advisor review / respond / resolve, and Super Admin oversight |
| DSA | `dsa` | Seven hand-written structures and algorithms, each used in a feature (see [`../dsa/README.md`](../dsa/README.md)) |

## Polish v2 (docs/POLISH_V2.md)

| Session | Scope | State |
|---|---|---|
| P1 Foundation | Tokens and dark mode first pass, all Inter, status colour map, shell, motion system, shared components, toasts, theme toggle, `/dev/ui/` gallery (DEBUG only) | Done (DEC-332 to DEC-338) |
| P2a Pages | Homes for all four roles (Tier 1 hero + bento), every list page, every detail page, page naming, Overview heatmap and small-cohort suppression removed | Done (DEC-339, DEC-340) |
| P2b Pages | Forms (one pattern, live duplicate check), meetings Month / Week calendar, Google Calendar option A, People, CR/GR management, Configuration, static cache-busting, "class" wording | Done (DEC-341 to DEC-346) |
| P3a Public home + auth | Teacher feedback recorded (DEC-347, DEC-348); scrolling public home page at `/`; split-screen sign-in page; one compact card for every other auth page; 400 / 403 / 404 / 500 error pages | Done (DEC-347 to DEC-349) |
| P4a Staff sign-in | Staff sign-in by university email `<name>@<code>.uol.edu.pk`, Department rows, invite-only staff, display names (DEC-348) | Done (DEC-350) |
| P4b Gender + CR/GR | Gender field with registration and Complete your profile, the GR rule (server-enforced), Swap CR and GR removed, the CR/GR picker page, gender in People | Done (DEC-351) |
| P4c Logic + polish | Card time line and share of class (no unlabelled bars), filter bars packed left, CR/GR picker fixes, search typeahead, demo-data clean-up; role switcher not built (needs permission changes) | Done (DEC-352) |
| P4d Logic + naming fixes | Owner on closing, share of class with the raiser, current-only CR/GR badges and "Raised as", one name per feature ("Section issues", "CR/GR"), Voice time line, "Student · CR", typeahead names for staff, detail-page gap | Done (DEC-353) |
| P3b Doodles + moments | The doodle set into every empty slot P1, P2 and P3a left (auth, error pages, form tips, banners, detail heroes, empty states), success moments and the loading plane; the campus art (home heroes, sign-in and public home), the official logo, and a density pass | Done (PR #41, 1 Dec; DEC-354 to DEC-360). The owner accepted the r11 EE building and the flag on 1 Dec; P3b art is closed |
| Landing v2 | Public home and sign-in in the app's own language: a rounded Forest scene card with the building larger on a lawn strip, the logo thickened with a flat brick highlight, a bigger headline and Google button, the app's soft white cards, About rebuilt, sign-in wording for first-timers and one pitch on both pages (QA #9, #10). The first version's sky and outlined cards (DEC-361) were replaced the same evening because they did not match the app | Done (DEC-361, DEC-362) |
| Product fixes | From the 2 Dec browser review and `QA_REPORT.md`: demo data, privacy wording, one name-display rule, advisor queue order, disabled actions on locked items, no past meeting dates, a custom 404. Check each against DECISIONS first: cancellation requests are record-only (DEC-311) and there is no "waiting for you" queue (DEC-312) | Done (DEC-363): one privacy sentence, staff see student names, the staff list opens on Open oldest first, closed complaints locked for staff, minimum lengths, no past meeting dates, brand-colour Send buttons, one spelling for statuses and Voice types |
| Visual fixes | Phone list pages (compact status tiles, tabs and List / Cards on one row), no Locked pill for staff, the Super Admin weekly chart (straight lines, 15% headroom) and By category bars at their share, the Super Admin header button, the grey-text token and date tiles (QA #1, #3, #4), 44px phone targets (QA #2), the Meetings phone layout (QA #5, #6), the favicon (QA #12); recorded with them: calmer page loads and the steady sidebar (PR #44, #46) | Done (DEC-364, DEC-365) |
| CSS consolidation | `static/css/app.css` into one layer (see Known limitations). The contrast, tap-target and Meetings phone fixes it was to carry were done in Visual fixes (DEC-364) | Not started |
| Teacher feedback (13 Dec) | Public home: a 5-second slideshow of the four campus scenes in the hero, pictures on the feature and audience cards, an even Privacy grid, and a footer with the university's official contact details (DEC-366) | Done |
| Online demo | Live at https://uolstudentaffairs.pythonanywhere.com (DEC-368, docs/DEPLOY.md): SQLite demo data, Google sign-in published, Super Admin and Batch Advisor set by DEMO_STAFF_EMAILS. Renew the free site monthly (Web tab, "Run until 1 month from today"). | Done |
| Full audit (14 Dec) | Every page as six roles on laptop and phone, light and dark (1,812 loads: no errors); 4,095 privacy probes and a search-leak check (no leaks); end-to-end complaint, meeting and Voice flows. Fixes shipped: filter chip on phones, console error, Locked pill for staff, past-meeting calendar links, dialog focus, closed-complaint wording, notifications empty text, structure names on phones; advisor notifications added (DEC-369) | Done |
| Late additions (14 Dec) | Advisor notifications (DEC-369); meetings only Monday to Saturday, 8 AM to 5 PM, and no list flash on Meetings (DEC-370); the paper-plane app logo (DEC-371); photo details on the climbing-wall and academic-block scenes | Done |
| Final QA | Full pass of every page, every role, light and dark, before the final submission | Done (the 14 Dec audit above) |

Order from 30 Nov (teacher feedback after the 26 Nov demo): **P3a → P4a → P4b → P4c → P4d → P3b → CSS consolidation → final QA.** Updated 2 Dec: **Landing v2 → product fixes → CSS consolidation → final QA.** Updated 13 Dec: visual fixes before CSS consolidation.

Open P3b points settled on 2 Dec (delegated by the owner; note under DEC-360): DEC-354 and DEC-355 approved as built; the loading plane, dialog-header doodles and sidebar plane are cut; the first campus-art round is approved as a whole.

Art round r9 (1 Dec, DEC-358): the Batch Advisor scene became the courtyard, the Pakistan flag
was redrawn, the mosque palm moved, the new gold logo file was copied in at about 15% larger, and
every scene now fits whole, anchored bottom-right, at every width (hero height `clamp()`, art 48%).
A density pass through the tokens makes 1536px at 100% read like the old 80% zoom (body 14px,
click targets 40px or more). The scene generator is `docs/design/campus_scenes.py`.
Art round r10 (1 Dec, DEC-359): the courtyard was rejected; the Batch Advisor scene is now the EE
building (refs 20 to 23), and the flag was redrawn flat with the crescent centred. The mosque scene
is approved.
Art round r11 (1 Dec, DEC-360): the home hero is taller (about 300px at 1536); the EE building
is drawn whole (full roofline, both ends finished) with a detailed entrance (coffered soffit, glass
wall and doors over two steps, the sloped canopy on two curved arches); the deeper gold logo file
was copied in. The owner accepted the r11 EE building and the flag as they are (1 Dec, note under
DEC-360), so P3b art is closed and the Batch Advisor home keeps the EE building.
Logo fix (1 Dec, note under DEC-360): the dilated gold PNG on the climbing wall is replaced by a
clean two-tone gold vector, inlined (source in `docs/brand-source/`); the PNG is deleted.

Notes for P3b from the P2b visual check: the empty doodle slots (form tips card, banners,
detail heroes, success moment) are sized but blank; on phones the status tabs scroll sideways
when they do not fit, which is intended.
From P4c: the seed replaced the local DEMO-A GR (the demo account 12345678, Male) with Fatima
Noor, so no card shows "Check GR"; the open questions from the P4c review are in DEC-352 and the
P4c log entry (a complaint can be resolved or rejected with no owner; junk titles such as "Sad"
and "AC is dead" are real records on the owner's own student account and are kept).

## Last verified commit

`main` after PR #64 (this status update), tagged `v1.0` (14 Dec 2026). The full suite with the CI SQLite settings: 1477 tests, all passed, 35 skipped (the MySQL row-lock concurrency tests, not yet run on the owner's MySQL after the 14 Dec changes). GitHub Actions ran the suite on every pull request. The live demo runs this commit.

## Known limitations

- **Real UOL staff sign-in is not yet verified.** The owner reports that a real
  `@student.uol.edu.pk` Google sign-in worked locally on 2026-11-23. Staff sign-in as
  `<name>@<code>.uol.edu.pk` is still unverified: it needs a real staff account. The automated
  sign-in tests use simulated Google responses.
  Staff now sign in as `<name>@<code>.uol.edu.pk` for an active department (DEC-348, DEC-350).
  Whether `se.uol.edu.pk` accounts exist on Google Workspace, which hosted-domain (`hd`) claim
  they send (`se.uol.edu.pk` or `uol.edu.pk`; both are accepted today) still have to be verified
  ([`technical/AUTHENTICATION.md`](technical/AUTHENTICATION.md), section 8). For the laptop
  demo, `DEMO_STAFF_EMAILS` (`DEBUG` only) stands in for staff accounts.
- **The Overview shows small classes.** Small-cohort suppression was removed (DEC-339), so a
  class with one or two students shows its real complaint count. The Overview is Super Admin
  only and never names a student, but the figures are not anonymous (DEC-341).
- **`static/css/app.css` is about 190 KB** (189,350 bytes after DEC-364, which added 2,881); the file
  still stacks three layers (original, redesign, Polish v2). Consolidating it into one layer is
  known debt for a separate, later task.
- **Production static files need `collectstatic`.** With `DEBUG` off the portal serves hashed
  file names from the manifest (DEC-345), so a deployment must run `collectstatic` first.
- **Demo deployment only.** The portal runs on a free PythonAnywhere demo server with SQLite
  (DEC-368). Backups are not configured, and a privacy review is required before any pilot use (DEC-322).
- **CI does not cover MySQL-only behaviour.** The row-lock concurrency tests run only
  locally on MySQL.
