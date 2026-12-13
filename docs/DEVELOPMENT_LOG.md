# UOL Student Affairs — Development Log

**Purpose:** A dated record of what was done and decided in each working session.
**Canonical location:** This file in the GitHub repository.

Rules:

- Newest entry first.
- Record what actually happened. Do not record plans as completed work.
- Decisions are recorded in full in `DECISIONS.md`; entries here refer to them by ID.
- Dates use the owner's local time (Asia/Karachi).

---

## 2026-12-13 — Campus art r12 from the owner's photos (DEC-367)

Branch `art/ee-building-facade`. The EE building now matches the photos: brick behind light grey pillars, wide blue three-pane windows, a blank brick left wall, dark grey arches. The mosque's minaret balcony no longer shows sky through its railing. Regenerated with `docs/design/campus_scenes.py` (the other scenes byte-identical). Two art tests updated (the arch colour class; the total doodle budget 90 KB to 92 KB). Full suite: 1471 OK, 35 skipped. Checked in Chrome on the public home slideshow and the Batch Advisor home hero.

---

## 2026-12-13 — Public home after teacher feedback (DEC-366)

Branch `feat/home-slider-footer`. No new dependencies, no migrations.

**Why:** the teacher said the home page looked simple, had no footer and no pictures in the cards, and asked for a slider on the main picture that changes every 5 seconds.

**What was done**

- Hero slideshow of the four campus scenes, cross-fading every 5 s; pause/play, dots, pause on hover/focus/hidden tab, still under reduced motion, first scene without JavaScript.
- Module illustrations on the Features and Who it's for cards; Privacy as an even grid.
- A footer on every public page with portal and project links, the disclaimer and the university's contact details from uol.edu.pk.
- The climbing wall's brick pattern renamed to `sa-cw-brick` so all four scenes can share one page.
- Tests: the slideshow markup, the card pictures and the footer details (the old "no contact in the footer" test is replaced).

**Verified**

- Full suite (CI SQLite settings): 1471 tests, OK, 35 skipped.
- Chrome: the slide index went 0, 1, 2, 3 at 5-second steps; it stayed put after Pause and under reduced motion; no console errors; no horizontal overflow at 390 px; each scene resolves its own brick pattern.

**Not verified**

- Not run against the owner's MySQL database.

---

## 2026-12-13 — Visual and phone fixes (DEC-364); page loads and sidebar recorded (DEC-365)

Branch `fix/visual-polish`, created from `main` after PR #46. No new dependencies, no migrations. Flat colours only, no new animations; PR #44 (sidebar scroll position) and PR #46 (page-load animations only on the home pages) are kept as they are.

**What was done**

- Phone list pages (under 576px): the status tiles are one row of small tiles (number and label, no icon box), still filter links; the status tabs and the List / Cards toggle share one row; "3 | 4 per row" is hidden on phones. At 390 x 844 the first item starts at y 380 to 450 on Complaints, Section issues, Voice, Students and Staff (was 713 to 769).
- The Locked pill is gone from the staff complaint pages; the student's stays.
- Super Admin Overview: Complaints per week uses straight segments and at least 15% headroom (rounded up to an even axis top); By category bars are each category's share of the total, matching the percentage.
- Super Admin header: no top-bar create button (amends DEC-335); "Add Batch Advisor" appears once, in the Staff page's banner.
- Contrast: `--text-3` is `#5E6D66` in the light theme (4.6:1 or more on the grey surfaces); the meeting date tiles' weekday and month use the tile's ink (QA #1, #3, #4).
- Phone tap targets: remove-filter, Reset and calendar status pills 44px tall; a 44px hit area on the copy button (QA #2).
- Meetings on phones: Today, the arrows and Month · Week · List on one row at 390 wide (full width under 390, no gap); no repeated day header in Week; an empty week shows only its empty state (QA #5, #6).
- Favicon: `static/img/favicon.svg` (the UOL mark on a Forest disc) in `base.html` and the admin; `/favicon.ico` redirects to it; the 500 page links `/favicon.ico` (QA #12).
- Fixed on the way: PR #44's multi-line `{# #}` comment printed as text at the top of every signed-in page; it is now a `{% comment %}` (the script itself is unchanged).
- DEC-365 records PR #44 and PR #46, which were merged without a decision entry.

**Verified**

- Full suite, CI SQLite settings: 1470 tests, OK, 35 skipped (MySQL row-lock tests). New tests in `accounts/tests/test_visual_fixes.py`; three older tests updated for the Super Admin header and the chart axis, and the phone day-tab test now books a meeting.
- Headless Chrome on a throwaway SQLite copy with `seed_demo`: the list pages, both complaint detail views, the Super Admin home, Staff, Students and Meetings Month / Week / List at 1366 and 390 wide, light and dark (the Meetings bar also at 375 and 360). No horizontal overflow, no JavaScript errors, no failed requests (the favicon 404 is gone); measured tile and list positions, pill heights, chart geometry and bar widths; checked by eye.

**Not verified**

- The test suite was not run against the owner's MySQL database. The physical laptop in Opera and a real phone were not used.

---

## 2026-12-13 — Product fixes before the final submission (DEC-363)

Branch `fix/product-polish`, created from `main` after PR #43; `origin/main` (PR #44, sidebar scroll fix) merged in before the final test run. No new dependencies, no migrations.

**What was done**

- Privacy wording: one true sentence, "Only you, your Batch Advisors and the department head can see this." (Student Voice, the Private pill, the public home, and a new line under Send complaint). Section issues keep their class-wide wording.
- Name rule: the Super Admin home's Recent activity names the student instead of "A student" (amends DEC-341). Supporters stay a count.
- Staff complaints list: opens on Open (Received + Under Review), oldest first; new "All" tab; all-status counts link with `status=all`; list rows now show the grey "Waiting N days" line the cards already had.
- Closed complaints: Respond and Update status disabled with "Closed complaints can't be changed."; `services.respond` now refuses closed complaints (status changes were already refused). Departments: Deactivate disabled while the department has active staff. The student's Locked pill explains "Use Add information".
- Forms: 10-character minimum for complaint title and text, advisor responses and status notes, and new section-issue titles (the database check keeps 5 for older issues); meeting dates can't be in the past (picker `min` and server); Send buttons keep the brand colour.
- Labels: "Under Review" everywhere (the model's label); Voice types in the order Idea, Question, Feedback.

**Already fine (checked, not changed)**

- Student Voice and meeting reasons already required 10 characters. Status changes on closed complaints were already refused on the server. Complaint cards already showed "Waiting N days" with no overdue flag.

**Local data clean-up (owner-approved, not app code)**

- Backed up only `uol_student_affairs` with `mysqldump` to `C:\dev\backups\` first.
- Read-only scan for junk text in complaints, history notes, meetings and Voice; the owner chose what to change.
- From the Django shell, around the record protection for this one-off only: deleted the owner's test complaint CMP-2026-00016 ("Sad") and its one history row (it had no notifications); reworded two junk entries on CMP-2026-00002 (response 43 and Resolved note 44) and the matching text of notification 93.
- Meeting 12 (a junk reason, still Requested) was left as it is: the app has no student action for a pending request.

**Verified**

- Full suite, CI SQLite settings, after merging `origin/main`: 1457 tests, OK, 35 skipped (MySQL row-lock tests).
- Headless Chrome on a throwaway SQLite copy with `seed_demo`: 11 changed pages at 1366 and 390 wide, no horizontal overflow, no JavaScript errors; checked by eye.

**Not verified**

- The test suite was not run against the owner's MySQL database.

---

## 2026-12-02 — Landing v2, part 2: the public pages match the app (DEC-362)

Branch `style/public-matches-app`, created from `main` after PR #42. No new dependencies, no migrations.

**Why:** the owner saw DEC-361 and found the public site looked too different from the app after sign-in; he chose to change the outside.

**What was done**

- Removed the sky, sun, clouds, outlined cards, hard shadows and tinted bands (`includes/ui/day_sky.html` deleted, its tokens removed).
- New `.sa-scene` card: the app home hero's gradient, radius and shadow, white text, the same Forest in dark mode; the building on a lawn strip (`includes/ui/scene_ground.html`). Used for the public home hero and the sign-in panel.
- Sign-in: the app page background, a plain white card, the scene card on the right.
- Kept: the logo trace and highlight, the larger building and headline, About, the sign-in wording.
- Signed-in homes were screenshotted (student, Batch Advisor, Super Admin) to match the real app, not a memory of it.
- Tests changed to the new class names (`test_frontend`, `test_public_pages`, `test_p3b_doodles`).

**Verified**

- Full suite, CI SQLite settings: 1437 tests, OK, 35 skipped (MySQL row-lock tests).
- Chrome screenshots of home and sign-in at 1366 and 390.

**Not verified**

- Not run against the owner's MySQL database.

---

## 2026-12-02 — Landing v2: the daytime campus scene (public home and sign-in)

Branch `feat/landing-hero-v2`, created from `main` at `0b434d5`. No new dependencies, no migrations. Decision DEC-361; note under DEC-360 for the delegated P3b points.

**Why:** the owner showed the public home to someone whose feedback was that it looked too simple and white, the text, building and Google button were small, About was weak, and the Minar-e-Pakistan lines were too thin. The owner chose the "daytime campus" direction from three offered.

**What was done**

- `includes/ui/day_sky.html` (new): an outlined sun and three outlined clouds, plus the grass band. Used by the home hero and the sign-in page.
- Home hero: full width, sky background, the building larger on the grass and bleeding off the right edge, a bigger headline with "resolved." marked, a bigger lead.
- Logo: the official vector is not redrawn; its shapes are traced in their own colour (0.55 units) and a flat dark-brick copy sits behind as a highlight (`<use>`). Checked at 4x: the Minar's lines stay separate.
- Google button in the scene: 56px, 16px text, 24px G, still Google's light button, on a hard shadow.
- Public cards, the How it works box and privacy pills: dark outline and hard offset shadow. Tinted full-width bands for How it works, Who it's for and About.
- About rebuilt: a short story, the disclaimer, three outlined facts.
- Sign-in: the same scene, the home pitch, an outlined "Sign in" card with wording for first-time students (QA #9), one pitch on both pages (QA #10). The campus panel's `text` option and its CSS are removed.
- Tokens added: `--day-sky`, `--day-sun`, `--day-cloud`, `--day-grass`, `--ink-line`, `--band-mist`, `--band-cream`, `--logo-shade` (dark-mode values for each); the logo golds are slightly brighter.
- Changed existing tests to the new markup and wording (`test_frontend`, `test_p3b_doodles`, `test_public_pages`); the doodle test now allows exactly one internal `href` (the logo highlight). New test: the logo highlight is a `<use>` painted underneath, with the trace in the CSS.
- Docs: DEC-361; the delegated P3b decisions; STATUS; student sign-in recorded as working (owner report, 2026-11-23) in AUTHENTICATION.md section 8 and O2.

**Verified**

- Full suite, CI SQLite settings: 1437 tests, OK, 35 skipped (MySQL row-lock tests).
- Screenshots in Chrome at 1920, 1366 and 390, light and dark, home and sign-in.

**Not verified**

- Not run against the owner's MySQL database. Not checked on a real phone.

---

## 2026-12-01 — Polish v2, Prompt 4d: owner on closing, share maths, current badges, one name per feature

Branch `p4d-fixes`, created from `main` at `2852731`. No new dependencies. Migration `complaints` 0003 (history kind `owner_on_close`). Decision DEC-353 (amends DEC-310 and DEC-352). From the owner and Claude's review as Super Admin, Batch Advisor and Student/CR on 1 Dec.

**What was done**

- Owner on closing (approved): a Batch Advisor who resolves or rejects an unassigned complaint becomes its owner in the same transaction, with a "Became owner on closing" history row after the status change. Existing owners are kept; a Super Admin closing leaves it unassigned. The row shows in the Super Admin history and activity only, like every owner change.
- Seed: the injected owner step is gone (the service sets the owner). Older data: a closed demo complaint whose owner is not the advisor of its latest closing change is reassigned to that advisor, a minute after the change. Locally this fixed CMP-2026-00002 (Dr. Ayesha Rahman → Mr. Imran Javed); a second run created nothing.
- Share (approved): "N of M in the class", M = active students of the exact class including the raiser. Also on Home "Your section" cards and the student Section issues rows (one include, `includes/ui/share_line.html`).
- Badges: CR/GR badges in lists and cards only for a post held now in that class; the Details card says "Raised as CR" / "Raised as GR".
- Names (approved): "Section issues" and "CR/GR" in the sidebars, titles, banners and crumbs; README and POLISH_V2 updated. URLs unchanged, so no redirects.
- Display: three-line card titles at three per row, and the status pill under the title on every card grid (beside it the title had about 120px, so "Projector in Room 204 needs…" was still cut in the same place); Student Voice time line instead of the bar ("Waiting", "Reviewed in", "Answered in", shared helper `elapsed_line`); "Student · CR" / "Student · GR" in the sidebar profile, account menu and Edit name; staff typeahead adds the student's name to complaint and Voice suggestions; detail pages have no gap above History and the reference stays on one line with its copy button.
- Changed existing tests (expected values only): `test_workflow` (two tests read the status event instead of `events.last()`, now the owner row); `test_p4c_polish` (share totals include the raiser, "in the class" wording, `class_sizes`; the seed test checks that the owner is the closer instead of "owner set before closing"; nav labels "CR/GR"); `test_frontend`, `test_redesign`, `test_polish_v2_pages` (sidebar labels; the student and advisor shells also assert the staff links are absent). New: `accounts/tests/test_p4d_fixes.py` (29 tests).
- `static/css/app.css`: 170,213 → 171,874 bytes (+1,661).

**Verified**

- Full suite at `e2ee859`: MySQL 8.0, 1400 passed, 0 skipped; CI SQLite settings, 1365 passed, 35 skipped (the MySQL row-lock tests). `makemigrations --check` clean.
- Visual check in headless Chrome on a throwaway SQLite copy of the local data (seeded, reduced motion), light and dark at 1280×590 and 360 (360 inside a 360px iframe, because headless Chrome keeps a wider minimum window): Super Admin Complaints, Section issues, CR/GR; Batch Advisor Overview, Section issues, Student Voice, CMP-2026-00002; Student/CR Home, Section issues (rows and cards), Edit name; Student Voice cards as the demo student (the CR has no submissions). Fixed from it: the status pill beside card titles, and a too-heavy share line in rows.

**Not verified**

- The physical laptop in Opera. On phones list rows still cut a long title to one line (unchanged row behaviour; the reference differs).

---

## 2026-12-01 — Polish v2, Prompt 4c: honest progress indicators, filter bars, picker fixes, typeahead, demo-data clean-up

Branch `p4c-polish`, created from `main` at `6f683b0`. No new dependencies and no migrations. Decision DEC-352 (amends the seed clause of DEC-351). From the owner's review of the running site (Super Admin, Chrome) on 1 Dec.

**What was done**

- Cards (approved): the unlabelled thin bar is gone from complaint and collective-issue cards for every role. Complaint cards show "Waiting N days" / "Resolved in N days" / "Rejected after N days" in plain grey (calendar days in Asia/Karachi; the closing time is the latest status change to the current closing status, one query per page). Collective-issue cards show "4 of 7 classmates" with a bar (denominator: active students of the exact class without the raiser; "N supporters" and no bar when it is 0 or smaller than the count). Detail pages already had the labelled stepper and are unchanged.
- Complaint cards' details line: reference (in `.sa-ref`) and category, plus the owner on Super Admin cards only when there is one. List rows keep their full second line.
- Filter bars: the cause was a P3a rule for the home doodle (`.sa-dd { width: min(80%, 264px) }`) that also matched every dropdown wrapper. Scoped to `svg.sa-dd`; the Complaints and Students bars now fit one row at 1280×590 and wrap under a full-width search at 360px. Dropdown menus open directly under their triggers.
- CR/GR picker: 16px between the cards and the strip; full page width (the 880px cap removed); nav highlight and the top-bar crumb "CR/GR Management › Replace GR · DEMO-A · S4"; a selection hidden by a search stays selected with a "Hidden by search" pill and Confirm active; "Clear search" (keeps the selection; `?selected=` without JavaScript). The context's `choices` still lists only the search's matches; `cards` lists every eligible student.
- Display: plain "Good morning" for a role-like or placeholder name; the student page's email wraps only before the "@" (`email_break` filter); CR/GR tiles are avatar | name over SAP ID, so a long name wraps beside the avatar.
- Typeahead: `?format=json` on `/search/` (from `accounts.search.quick_search`, so the same scoping and the same trie); a combobox in the top bar (↑ / ↓ / Enter / Esc, 44px rows, at most eight suggestions, "See all results"). No recent searches are stored.
- Role switcher: not built. `User.role` is single, `AdvisorAssignment.clean()` refuses non-advisors and advisor views require the Batch Advisor role, so it needs permission changes.
- Seed: realistic names for placeholder-named demo accounts (audited rename); a demo class's non-female sitting GR is replaced by a free female classmate before the genders are set; closed demo complaints get their section advisor as owner. Safe to run again.
- Changed existing tests (expected values only, setup unchanged): `test_people_navigation.SeedNameTests` (the demo staff seed names) and `test_p4b_gender_picker.test_seed_never_makes_a_sitting_gr_male` (the GR is now replaced; the old outcome is covered by a new test when no female student is free). Picker markup keeps `method` and `action` first so existing assertions still match.
- `static/css/app.css`: 169,365 → 170,213 bytes (+848).

**Found, not changed (for the owner)**

- Closed complaints with no owner: the services allow it. `complaints.services.change_status` checks only `can_manage_complaint` (any Batch Advisor of the exact class, or a Super Admin) and never the owner, and DEC-310 says an unassigned complaint stays unassigned. CMP-2026-00001 and 00002 were seed data resolved that way; the seed now sets owners, the rule is unchanged.
- "Super Admin" and "Demo Super Admin" on the CR/GR cards were two different Super Admin accounts (the DEMO_STAFF_EMAILS account, self-named "Super Admin", and demo.admin@se.uol.edu.pk). Both cards read the starter's current name; with real names they are now consistent.
- A GR who must leave (deactivation or a class move) in a class with no free female student: the form's "New GR" list is empty, the change is refused ("Choose a new GR first: this change would leave the post vacant.", and `representation.resolve_departure` refuses it too), and the Replace GR picker shows "No eligible students". She can leave only once a female classmate is free (for example after the CR is replaced, or a gender is set to Female) or when fewer than two other active students would remain (the period then closes, DEC-323).
- The reference is shown in `.sa-ref`, which DEC-332 sets to Inter with tabular figures, not a true monospace font.
- Student Voice cards still have their bar (not in the P4c list).

**Verified**

- Full test suite at `1495955`: MySQL 8.0, 1371 passed, 0 skipped; CI SQLite settings, 1371 run, 35 skipped (the MySQL row-lock tests). `makemigrations --check` clean.
- Visual check in headless Chrome (throwaway SQLite copy of the local data, seeded; reduced motion), light and dark at 1280×590 and 360: Complaints and Collective Issues (cards), Students, CR/GR Management, the picker (selected; searched away with Clear search), a student page and the Super Admin Overview, plus the typeahead and an open filter dropdown. No horizontal overflow; dropdowns open under their triggers; typeahead rows are 44px.
- Local database: `seed_demo` replaced the DEMO-A GR (12345678) with Fatima Noor, set his gender, renamed seven placeholder-named demo accounts and set owners on seven closed complaints; a second run created nothing.

**Not verified**

- The physical laptop in Opera (headless viewports only). On phones the picker's top bar shows no title, the same as every other sub-page.

---

## 2026-12-01 — Polish v2, Prompt 4b: gender, the GR rule, Swap removal and the CR/GR picker

Branch `feat/polish-v2-p4b`, created from `main` at `1cfcd3e`. No new dependencies. Migration `accounts` 0007 (`StudentProfile.gender`, blank for existing rows). Decision DEC-351 (amends DEC-016 and DEC-245); O26 closed (resolved by DEC-350).

**What was done**

- Gender: `StudentProfile.gender` (Male or Female). Registration asks it as a required Male | Female segmented control. A registered student with no gender is sent by `StudentRegistrationMiddleware` to a one-field Complete your profile card before any other student page; staff are never affected. The student sees their own gender read-only on Edit name.
- Owner's choice at the start of the session: Add student has no gender field, because it creates no profile; the student declares it at registration and the Super Admin can change it on Edit student.
- People: Gender on Edit student and on the student page, a Gender filter pill (Female, Male, Gender not set) and a Gender sort on Students. Every change goes through `services.set_student_gender` into `StudentProfileChange` and shows in Profile history; a gender can be changed but not cleared.
- GR rule in `accounts.representation`: any new GR must be female (appoint, replace, and the replacement when a GR is deactivated or moved); a CR can be anyone. Sitting GRs are not ended; a GR whose gender is blank or Male shows a "Check GR" pill. A Super Admin can't make a sitting GR Male ("Replace the GR first."); a student's own first answer is always recorded.
- Swap CR and GR removed: form, view branch, button, `swap_representatives` and the `swap=` path. History rows are kept and still read "CR and GR replaced". Deleted tests (the removed action): `test_representation` `ReplacementTests.test_replace_cr_gr_both_and_swap_keep_history` and `ManagementPageTests.test_appoint_replace_and_swap_through_the_pages`, and `test_polish_v2_p2b_pages` `test_cards_have_a_short_title_tiles_and_swap_is_kept`; swap-free versions of what else they covered are in `test_p4b_gender_picker.py`.
- CR/GR picker at `<cohort>/pick/<cr|gr>/` replaces the card's Appoint and Replace forms: the current holder, a search on the People trie (shared as `people.matching_students`; instant with JavaScript, a GET form without), selectable student cards, a "Current → New" strip and Confirm. The GR picker lists only female students and greys out "Gender not set". An empty class picks the CR, then the GR, and confirms both in one POST. It POSTs to the existing appoint and replace URLs, so services, locks and `expected_period` are unchanged.
- `seed_demo` gives every demo student a gender; demo GRs are female. It never makes a sitting GR Male: on the local database the DEMO-A GR is the demo account 12345678 (Male in the seed), so its gender is left unset and the card shows "Check GR".
- Test helper `make_student` now makes female students by default (pass `gender=""` for a pre-P4b student); older registration tests post a gender.
- `static/css/app.css`: 166,874 → 169,365 bytes (+2,491).

**Verified**

- Full test suite at `708d240`: MySQL 8.0, 1335 passed, 0 skipped; CI SQLite settings, 1300 passed, 35 skipped (run at `52160a1`; `708d240` changes only a MySQL-only test). `makemigrations --check` clean.
- Visual check in light at 1280 and 360 (headless Chrome on a throwaway SQLite copy of the seeded data, reduced motion, no horizontal overflow on any page): registration, Complete your profile, the picker (an empty class, steps 1 and 2; Replace GR; a search with no results), the CR/GR cards with the "Check GR" pill, and the Students page gender filter. Fixed from it: the card's Replace links and the picker's "Change CR" link were below 44px on phones, and Confirm looked ready when a search left no cards.
- Local database: migrated; `seed_demo` set the demo genders as above.

**Not verified**

- Dark mode and the full 360px pass are still postponed (the owner will send them).

---

## 2026-11-30 — Polish v2, Prompt 4a: staff sign-in by university email

Branch `feat/polish-v2-p4a`, created from `main` at `5c5820b`. No new dependencies. Migrations `academics` 0004 (Department, seeds `se` = Software Engineering) and `accounts` 0006 (`User.name_source`, `AccountNameChange`; existing students marked `self`). Decision DEC-350 (P4a choices under DEC-348); DEC-348 and O2 amended to say it is built.

**What was done**

- Departments: `academics.Department` (code 2 to 10 lowercase letters or digits, fixed once created; reserved `student`, `www`, `mail`), and a Departments page as the fourth Configuration item, built like Complaint Categories (Add dialog, Edit name, active toggle, email pattern on each row). Deactivation is refused while the department has active staff accounts, with the count.
- Staff email rule (strict DEC-348): `identity.department_for_email` for both `User.clean` and sign-in; plain `@uol.edu.pk` is no longer staff; `UOL_STAFF_EMAIL_DOMAINS` removed from settings, `.env.example` and `identity.py`.
- Sign-in: new refusal `department_inactive`; `staff_not_set_up` now reads "Your account isn't set up yet. Ask your department's Super Admin."; `hd` is accepted from the list or an active department's own domain.
- `bootstrap_super_admin`: `--email` falls back to `UOL_FIRST_SUPER_ADMIN_EMAIL`, `--full-name` is optional; the email must pass the new rule.
- Names: `suggest_name_from_email`; name priority admin → Google (first sign-in) → suggestion via `name_source`; Edit name page for every user (avatar menu); every change audited (`StudentProfileChange` for registered students, `AccountNameChange` otherwise, shown as Name history on the staff page). The Add staff dialog asks a Super Admin-only JSON endpoint for the department and the suggested name as the email is typed.
- Demo data and fixtures: demo staff moved to `@se.uol.edu.pk`; `seed_demo` renames the old `@uol.edu.pk` demo rows if they have no Google link. Test fixtures changed by a mechanical replace; four MySQL-only `TransactionTestCase` classes restore the seeded department after a flush. Tests asserting the old `staff_not_set_up` wording, the old staff-domain setting and the required `--full-name` were updated to the new behaviour; none were removed.
- `static/css/app.css`: 166,703 → 166,874 bytes (+171).

**Verified**

- Full test suite at `3f49a4f`: MySQL 8.0, 1307 passed, 0 skipped; CI SQLite settings, 1272 passed and 35 skipped. `makemigrations --check` clean.
- Visual check in light at 1280 and 360 (headless Chrome, no horizontal overflow): the Departments page and its Add dialog, the Add staff dialog with the live check (a valid and an unknown department), the Edit name page, the avatar menu, and the `staff_not_set_up` refusal card (rendered from the real template).
- Local database: migrated; `seed_demo` renamed the three `demo.*@uol.edu.pk` rows. The two `DEMO_STAFF_EMAILS` Gmail rows stay valid only while `DEBUG` is on.

**Not verified**

- No real UOL Google account has signed in. Which `hd` a real `@se.uol.edu.pk` account sends, and whether that domain exists on Google Workspace, are unknown (AUTHENTICATION.md, section 8).

---

## 2026-11-30 — Polish v2, Prompt 3a: public home page, auth family, error pages

Branch `feat/polish-v2-p3a`, created from `main` at `35e8fce`. No new dependencies and no migrations. Decisions DEC-347 (public home page; amends POLISH_V2 "Auth family"), DEC-348 (staff sign-in by university email; approved, built in P4a, nothing built here) and DEC-349 (P3a implementation choices).

**What was done**

- Teacher feedback after the 26 Nov demo recorded first (DEC-347, DEC-348) with the new session order: P3a → P4a → P4b → P4c → P3b → CSS consolidation → final QA.
- Public home page at `/` for signed-out visitors: sticky nav (phone menu is a native `<details>`; Sign in stays visible), hero with the Google-branded button and the first doodle (a student launching a paper plane, inline SVG, pastel tokens, idle motion), an animated How it works (plane along a dashed path, nodes fill, ✓ at Resolved, 6s loop, paused on hover, vertical on phones, resting at Resolved under reduced motion), Features, Who it's for, Privacy pills (each backed by `complaints/voice/meetings/issues` permissions, DEC-324 and DEC-341), About, FAQ and footer with the disclaimer and the GitHub link (contact left as a TODO for the owner).
- Sign-in page is the split screen (white form panel, pastel-Forest panel with the empty `auth-sign-in` slot, a short band on phones). Every other auth page uses one compact card with its empty doodle slot: wrong account, sign-in didn't finish (error and cancelled), account inactive, session timed out, sign-out and registration. Reasons, URLs, redirects and allauth hooks are unchanged; no gender field (P4b).
- Error pages 400, 403, 403 CSRF, 404 and 500 on the same card with "Go home"; `500.html` stands alone.
- `static/css/app.css`: 159,824 → 166,703 bytes (+6,879 bytes, of the 8 KB allowance); the old landing and auth rules and three unused display tokens are removed.

**Verified**

- Full test suite at `31f82d5`: MySQL 8.0, 1249 passed, 0 skipped; CI SQLite settings, 1214 passed and 35 skipped.
- Visual check in light at 1280: the public home page (also with reduced motion), the sign-in page, the account-inactive card and the 404 (with `DEBUG` off after `collectstatic`). Fixes: the plane now flies above the line so the ✓ at Resolved stays visible, and the progress line is animated with the plane. Phones: headless Chrome would not go below a CSS width of about 500px, so the phone layout was checked at that width only; 360 is still to be checked by hand.

---

## 2026-11-30 — Polish v2, Prompt 2b: pages (forms, meetings calendar, people, configuration)

Branch `feat/polish-v2-pages-b`, created from `main` at `62c1cbf`. No new dependencies. One labels-only migration (`accounts` 0005, no SQL). Decisions DEC-341 (analytics privacy after DEC-339; amends DEC-320 and DEC-322), DEC-342 (forms), DEC-343 (meetings calendar and Google Calendar option A), DEC-344 (People, CR/GR management and Configuration pages), DEC-345 (static cache-busting) and DEC-346 ("class" instead of "cohort").

**What was done**

- P2a's unchecked pages first: the Voice detail and meeting detail pages (student and advisor) at 1280×900 and 360×740 in light. Nothing was broken, so there was no fix commit.
- Cache-busting: hashed static file names with `DEBUG` off (`config.storage.HashedStaticFilesStorage`, a `ManifestStaticFilesStorage` that leaves the vendored Bootstrap source-map comments alone) and a `{% versioned %}` tag that adds the file's modification time in `DEBUG`.
- Forms: one pattern (`templates/layouts/form.html`) for New complaint, Raise a section issue (Write → Review), Student Voice submission, Request meeting and Schedule meeting: Tier 2 banner, centred card, sticky helper card, live counters, validation after the first blur, auto-growing text boxes, pill choices, grey-until-valid primary, ghost Cancel. Voice and meeting requests have their own pages (the Voice type comes from `?type=`); older `?new=1` links redirect. Sent: detail page, toast, success-moment slot.
- Live duplicate check: HTML-fragment GET endpoints for complaints and section issues on the existing `dsa/edit_distance.py` service, scoped like the existing warnings, with View / Support it instead and the tips card when nothing matches.
- Meetings: Month (default, remembered with Week and List) with status chips, dashed pending meetings, hidden Declined / Cancelled behind toggle pills, "+N more", today circled, day popovers, and a compact grid plus agenda on phones; Week with blocks sized by length, a live now line and overlaps side by side through the new `dsa.intervals.assign_lanes`. Google Calendar option A: an "Add to Google Calendar" link and an `.ics` download through permission-checked views.
- People: Students (stat tabs, filter bar, cards with pastel avatars, Add student dialog without gender), profile history as an old → new timeline, Staff (Batch Advisors | Super Admins, Google linked / Not linked and class pills).
- CR/GR management: filter pills instead of selects and Apply, class cards with CR and GR tiles, Replace CR / Replace GR, history timeline, dashed "+ Appoint" slot; Swap kept for P4.
- Configuration: Academic Structure (three equal-height cards, icon actions, tree with count pills), Academic Terms (term cards with progress bars, Add term dialog), Complaint Categories (Add dialog, colour dots, ↑ / ↓).
- Wording: "class" instead of "cohort" in all user-facing text for every role (added to scope during the session); a crawl test guards it.
- Docs debt: DEC-341 rewrites the analytics privacy position without suppression (DEC-320 and DEC-322 carry amendment notes). No permission changed.
- `static/css/app.css`: 155,383 bytes on `main` → 159,824 bytes (+4,441 bytes, about 4.3 KB of the 10 KB allowance). Unused month-calendar, CR/GR filter and history rules were removed as their markup was replaced; no consolidation pass.

**Verified**

- Full test suite at `76f76a0`: MySQL 8.0, 1228 passed, 0 skipped; CI SQLite settings, 1193 passed and 35 skipped (1228 tests).
- Visual check on a throwaway SQLite copy of the demo data: every changed page at 1280×900 and 360×740 in light; the five forms and the month and week calendars also in dark. One fix: long names in narrow week blocks now end with an ellipsis.

---

## 2026-11-30 — Polish v2, Prompt 2a: pages (homes, lists, detail pages)

Branch `feat/polish-v2-pages-a`, created from `main` at `11660e6`. No new dependencies and no migrations. Decisions DEC-339 (small-cohort suppression removed; amends DEC-315, DEC-318 and DEC-319) and DEC-340 (the P2a page model).

**What was done**

- New shared components: stat tabs, a list bar (status tabs, List / Cards toggle, “3 | 4 per row”, remembered), active filter pills with “Reset · N”, a detail hero with the stepper, a donut chart and a date block. `chart_grid`, `chart_stacked` and the greeting partial are retired.
- Homes for all four roles: a Tier 1 hero and a 12-column bento. Super Admin: stats, weekly complaints chart, resolved / open donut, category and section bars, anonymous recent activity. Batch Advisor: “Next complaint” hero (`dsa/heap.py`) or “All caught up”, per-cohort bars, meetings, activity, Voice and issues waiting. Student and CR/GR: hero actions replace Quick access; complaints, meetings, updates, Voice answers and Your section. Each shared stat has one function in `accounts/dashboards.py`.
- Lists for complaints, section issues, Student Voice, meetings and the staff workspaces: Tier 2 banner, stat cards as filter tabs, status tabs, filter bar, `list_row` / `card_item`, one empty state; a column every row shares is hidden.
- Detail pages for complaints, section issues, Student Voice and meetings on the section issue model: status-tinted hero with stepper, toned timeline, sticky action and details cards, “View only” for oversight roles.
- Page titles and breadcrumbs match the sidebar (the student “My submissions” page is “Complaints”).
- Super Admin Overview: the heatmap and all small-cohort suppression (planner, hidden and withheld states, legend, footer and their tests) are removed.
- `static/css/app.css`: 169 unreferenced selectors deleted (171.8 KB at its peak on the branch, 155.4 KB at the end; 153.8 KB on `main` before P2a). A full consolidation is recorded as known debt in `STATUS.md`.
- Visual-check fixes: the “Add to Google Calendar” pill wraps in narrow home cards; on phones the filter bar wraps (search on its own line) instead of scrolling, so opened dropdowns are no longer clipped, and the bar sits above the list; banner actions go under the title on phones.
- Docs: `POLISH_V2.md` now reads “Build: 28 Nov – final submission”; `STATUS.md` updated.

**Verified**

- Full test suite at `a62a358`: MySQL 8.0, 1175 passed; CI SQLite settings, 1140 passed and 35 skipped.
- Visual check on a throwaway SQLite copy of the demo data: every changed page at 1280×800, 1100×800 and 360×740 in light and dark before the session paused; after the fixes, the four homes, the advisor complaints list and a complaint detail at 1280×800 and 360×740 in light.

---

## 2026-11-28 — Polish v2, Prompt 1: foundation

Branch `feat/polish-v2-foundation`, created from `main` at `4ec60db`. No new dependencies and no migrations. Decisions DEC-332 to DEC-338 (amending DEC-301 and DEC-330; resolving O30 and O34).

**What was done**

- Added `docs/POLISH_V2.md`, the owner-approved spec for the four polish sessions.
- Rewrote the top of `static/css/app.css` as one token layer (light and a first dark pass); the old `--sa-*` names are aliases. Removed Newsreader.
- Added the status colour map (`accounts/tones.py`, `tone` filter) and pointed the four apps' presentation maps at it.
- Rebuilt the shell: floating sidebar with a sliding active pill, mini profile and Sign out; create-button rule; theme toggle; notifications panel (Today / Earlier, type chips, Mark all read, bottom sheet on phones); avatar menu without the Django admin link. Popovers are `<details>`, so they open without JavaScript.
- Built the shared components in `templates/includes/ui/` (buttons, pills, dropdown over a real select, segmented control, stat card, content card, list row, stepper, timeline, dialog, toasts, empty state, filter bar + Reset, hero, banner, lock pills) and a DEBUG-only gallery at `/dev/ui/`.
- Motion: View Transitions, on-load cascade, count-up, fills, hover life; all off under reduced motion.
- Messages are toasts; the signed-in message is silenced; “← Back to …” links are gone (the breadcrumb keeps the list's filters).

**Verified**

- Full test suite on MySQL 8.0 and on the CI SQLite settings.
- Visual check at 1280×800, 1100×800 and 360×740 in light and dark, on a throwaway SQLite copy of the demo data.

---

## 2026-11-23 — Meetings, finished

Branch `feat/meetings`, created from `main` at `4fe9c11`. Adds the `meetings` app with one migration and no new dependencies. Workflow decisions are recorded as DEC-328, which resolves O27 for meetings and O29 and amends DEC-061 and DEC-308.

**What was done**

- **Model and rules:** `Meeting` plus a write-once `MeetingEvent` history, with the five statuses and every transition enforced in `meetings.services`. The exact cohort is stored on the meeting.
- **Student:** a Meetings page with a request form, Upcoming grouped Today / Tomorrow / later dates, Past and closed, Accept/Decline, Cancel and the Google Calendar link.
- **Batch Advisor:** a workspace with Needs a decision, Waiting for the student, Upcoming confirmed, Past and closed, confirm / suggest / decline / cancel, and Schedule a meeting.
- **Month view:** for students and advisors, from Python's `calendar` module, with `?month=YYYY-MM`, previous/next links and a day list. It counts Confirmed meetings.
- **Super Admin:** a read-only list of all meetings with status and cohort filters.
- **DSA:** `dsa/intervals.py` merge-sorts intervals by start and sweeps once against the latest end. It powers the overlap warning, which never blocks.
- **Notifications and Student Home:** advisor actions notify the student, and Student Home merges meeting updates with merge sort, still at most five.
- **Demo data:** `seed_demo` adds 11 meetings across both demo cohorts in every status, with an overlapping pair for the demo advisor, and remains safe to run twice.
- **Tests:** two older tests no longer depend on the laptop's `.env`.
- **Checked:** 15 page states at 1280×590 and 360px in headless Chrome, with no horizontal scroll or clipped controls, and touch targets of at least 44px at 360px.

---

## 2026-11-23 — Sign-in, finished

Branch `feat/sign-in-finished`, created from `main` at `e9ffb77`. No migrations and no new dependencies. Decisions are recorded as DEC-327.

**What was done**

- A 30-minute idle timeout, with separate "timed out" and "signed out" messages.
- The user returns to the page they were opening after signing in, with only same-site paths accepted.
- A refused sign-in shows the email used, a specific reason and "Try another account".
- `DEMO_STAFF_EMAILS` allows listed staff accounts on the laptop while `DEBUG` is True, and `seed_demo` sets them up.

**Not verified**

- Real Google sign-in has not been run. All sign-in tests use simulated Google responses, and real UOL accounts are still to be verified (`AUTHENTICATION.md`, section 8).

---

## 2026-11-23 — Student Voice, finished

Branch `feat/student-voice`, created from `main` at `c9cd4e2`. Adds the `voice` app with one migration and no new dependencies. Workflow decisions are recorded as DEC-326, which resolves O27 for Student Voice.

**What was done**

- **Model and rules:** one `Submission` table for Idea, Question and Feedback (10 to 2000 characters), storing the exact cohort at submission. An answer or reply can be written once. Records cannot be deleted.
- **Student:** a Student Voice page with a short form and "My submissions", showing type, date, status and the answer beside the message.
- **Batch Advisor:** a workspace for assigned cohorts with type, cohort and status filters, merge-sorted newest first, with answer, reply and "Mark reviewed".
- **Super Admin:** the same list and filters, read-only, with no POST routes. The Django admin registration is also read-only.
- **Notifications and Student Home:** an answer or reply notifies the student and links to the submission. Student Home merges these with complaint updates using merge sort, still at most five.
- **Navigation and demo data:** Student Voice appears for all three roles and in Quick Access. `seed_demo` adds 8 submissions across both demo cohorts and remains safe to run twice.
- **Checked:** 12 Student Voice and Student Home page states at 1280×590 and 360px in headless Chrome, with no horizontal scroll or clipped text, and touch targets of at least 44px at 360px. The form's validation-error state was covered by tests, not by a screenshot.

---

## 2026-11-22 — Look and feel, finished (awaiting review)

Branch `feat/look-and-feel`, created from `main` at `25df230`. Prepares the portal to look finished and consistent for the teacher demo on 2026-11-26. No migrations, no dependencies, no change to any workflow or permission.

**What was done**

- **Landing page at `/`** for signed-out visitors (`templates/accounts/landing.html`). Signed-in users are still redirected to their role home. It has:
  - one display headline;
  - a "How it works" row (Submit → Track → Resolved) built on the status journey style;
  - three cards (Complaints, Student Voice, Meetings);
  - the single "Sign in with Google" button, which is the existing CSRF-protected POST;
  - the footer line "An independent student project, not an official University of Lahore system."
- **Sign-in and refusal pages** (sign in, sign out, account inactive, sign-in not allowed, Google error, cancelled) now share the landing page's header and footer (`layouts/public.html`). Their wording is friendlier, and each has a way back to the home page.
- **Unbuilt features are hidden.** The navigation and Quick Access no longer render items without a URL, and no "Soon" or "not available yet" text remains. The items stay in `accounts/navigation.py` and `QUICK_ACCESS` and reappear once their `url_name` is set.
- **Django admin in Forest style** (`templates/admin/base_site.html`, `static/css/admin-forest.css`):
  - the portal wordmark and a "Back to portal" link;
  - the admin's CSS variables mapped to Forest Light and Inter in every colour scheme;
  - below 1366px, the changelist filter moves above the table so no column is cut off.

  Admin behaviour is unchanged. The theme toggle is no longer shown.
- **Touch targets and overflow:**
  - at 360px, the Quick Access description wraps instead of ending in "…";
  - the skip link and every wordmark are at least 44px;
  - in the staff workspaces, a long cohort label no longer pushes the selected list row past its column (seen at 1100px).
- **Checked** every demo page (landing, sign-in pages, student home, My Submissions, complaint detail, new complaint, notifications, Batch Advisor overview, workspace and representatives, Super Admin overview, complaints, CR/GR management and categories, admin pages) at 1280×590, 1100×590 and 360px in headless Chrome: no horizontal scroll, no clipped text, and touch targets of at least 44px at 360px on portal pages.

**Not done**

- The Django admin's own controls at 360px keep the admin's sizes. They are not portal pages.
- The admin index still lists two "Accounts" apps (allauth's and the portal's). Renaming an app label was out of scope.

---

## 2026-11-22 — Complaints, finished: DSA in the complaint features (awaiting review)

Branch `feat/complaints-complete`, created from `main` at `efec6f2`. **It is not merged.** This is the DSA course-project slice for the teacher demo on 2026-11-26. It adds no migrations and no dependencies.

**What was done**

- **`dsa/` package** (plain Python, hand-written, rules and complexity table in `dsa/README.md`):
  - merge sort (stable, also in reverse);
  - a hash table with separate chaining (its own string hash, and a resize above load factor 0.75);
  - a trie;
  - a binary min-heap.

  Unit tests check edge cases and 200 random cases each against Python built-ins.
- **Wired into complaints** (`complaints/ordering.py`):
  - **Sorting (merge sort):** the Batch Advisor, Super Admin and My Submissions lists are filtered in the database, then merge-sorted, then paginated. The options are Latest activity (the default), Newest, Oldest, Status (in workflow order), Category, and Cohort (staff only). Ties fall back to latest activity, using stability. My Submissions previously defaulted to Newest; it now defaults to Latest activity.
  - **"Go to reference" (hash table):** in both staff workspaces. The table is built from the complaints the user can already see. A reference that isn't found gets a friendly message.
  - **Staff search (trie):** a trie of student full names, each word of a name, and SAP IDs, built from the students behind the visible complaints. Reference search, and title search for the Super Admin, are unchanged. Name matching is now by prefix (of the full name or of any word), not by substring.
  - **"Next complaint" (min-heap):** Batch Advisor only. It opens the oldest complaint still Received or Under Review in the advisor's cohorts, or says "All caught up". This is a factual ordering by submission time, not a "needs a response" label (DEC-312).
- **Student Home:** the student's 5 latest staff updates (status changes and responses), newest first. Each has a status pill, a time, a link, and a text "New" badge while its notification is unread. They feed the existing personal summary.
- **Batch Advisor Overview:** each cohort card shows the open complaints, the complaints resolved in the last 7 days and the total. The stale wording is fixed. "Last 7 days" was chosen over "this week" so the number doesn't reset on Monday.
- **`manage.py seed_demo`:**
  - DEBUG only, and safe to run again;
  - keeps the existing demo accounts and the demo batch, and restores the batch name's em dash, which had been saved as "?";
  - adds a current term, sections DEMO-A and DEMO-B with 6 students each, a second advisor, assignments, and 15 complaints across all categories and statuses.

  Every complaint action goes through `complaints.services`; only the clock is simulated, to spread the dates.

**Verification** (local runs)

- See PR for the test counts.
- The pages were checked in headless Chrome at six viewports, including 1280×590 and 360px.

Branch `feat/collective-issues-ci-1-representation`, created from `main` at `a0e2427`, submitted as PR #23. **It is awaiting independent review and is not merged.** CI-2 to CI-4 are not implemented. Specification: `COLLECTIVE_ISSUES_SPEC.md` sections 4.2, 5 and 9.2–9.3. Decisions: DEC-016, DEC-212, DEC-245, DEC-323 and DEC-324 (the approved Collective Issues V1 product rules). The one-post-per-student rule it enforces is DEC-240.

**What was done**

- **Model:** `accounts.CohortRepresentation`, with migration `accounts/0004_cohortrepresentation` (additive, reversible).
  - **Periods:** each row is one period naming **both** a CR and a GR (`NOT NULL`, different).
  - **Database constraints:** one current period per cohort; one current CR and one current GR post per student (nullable-marker unique indexes); a consistent current/ended state.
  - **Ended periods** are kept as history. The ORM refuses edits and deletes; raw SQL still meets the database constraints.
- **Services** (`accounts/representation.py`, re-exported from `accounts.services`):
  - **Appointing:** both posts together, for an active cohort Awaiting representatives.
  - **Replacing:** the CR, the GR, both, or a swap, ending the old period and starting the new one in one transaction with an `expected_period` stale guard.
  - **Removing:** there is no remove operation.
  - **Lifecycle:** `set_account_active` and `update_student_profile` replace in the same transaction, refuse, or (fewer than two active students) record a closure. In an inactive cohort the period simply ends. Reactivation never restores a post. The last-active-Super-Admin rule now also lives in the service (all active Super Admin rows locked).
  - **Registration:** `register_student` takes the cohort lock, refuses an inactive target, then locks and re-reads the User row: the account must still be active and a student, with no profile yet. The locked row is the one saved.
  - **Deactivating an unregistered student:** there is no known cohort, so `set_account_active` locks every Section row (still step 1, ascending) and re-reads the profile under that lock. Registration and this deactivation are therefore serialised in both orders.
  - **Academic entries:** `academics.services.set_entry_active` locks **all** Section rows first.
  - **Lock order** (spec 5.7): Section rows → Batch or Semester (academic changes only) → current periods → User and StudentProfile rows. Representation services only read Batch and Semester states, after their locks.
- **Authority checks:** `current_representative` (viewing) and `can_act_as_representative` (new actions; it also requires active academic entries) read the database. `representation_breaches()` lists represented, active cohorts naming an ineligible student.
- **Admin:**
  - user and student-profile saves go through the lifecycle services, with a conditional "New CR/GR" field limited to eligible students of the exact cohort;
  - a refusal raised under the locks is shown as a message, not a server error;
  - academic entry saves (change form and list-editable) go through `set_entry_active`.
- **Pages:** `/advisor/representatives/` (assigned cohorts only) and `/super-admin/representatives/` (all cohorts, with filters and the consistency panel). Each cohort card shows its state, and represented cohorts get Replace CR, Replace GR and Swap actions; there is no remove control. A combined appointment form explains when fewer than two eligible students exist. History lists who served, when, and why each period ended. The navigation entries "Representatives" and "CR/GR Management" are now live.
- **Behaviour changes to existing code (all required by spec 5.4 and 5.7):**
  - moving a student into an inactive cohort, or registering into one, is now refused;
  - registering an account that is no longer active is refused;
  - deactivating or moving a CR or GR of a represented, eligible cohort needs a replacement;
  - the admin save paths for accounts, profiles and academic entries now run through services.

**Verification** (local runs; no hosted CI)

- **Tests:**
  - 58 representation tests: database constraints via raw SQL, ORM guards, migration, services, lifecycle, registration re-checks, rollback, authority, consistency, admin and pages;
  - 19 multi-connection MySQL concurrency tests (details in the PR).
- **Mutation checks:** removing the appointment, registration, deactivation or academic-entry locks makes the concurrency tests fail.
- **Results:** MySQL 8.0.44: 77/77 focused (58 + 19), 0 skipped (all 19 concurrency tests ran); full suite 678/678, 0 skipped.
- **SQLite:** 678 run, 645 passed, 33 skipped (the 19 representation concurrency tests and 14 existing MySQL-only ones).
- **Checks:** `check`, `makemigrations --check --dry-run`, `compileall` and `git diff --check` are clean. `migrate --check` exits 1 only because `accounts.0004` is unapplied on the development database, deliberately not applied.
- **Browser:** headless Chrome, both pages at 1280×590, 1232×590, 1100×590, 1600×740, 1440×800 and 360px, across 6 states (represented with history, awaiting, too few students, inactive, a validation error with focus, the Super Admin breach panel and filters). 0 of 36 combinations flagged.

**Review corrections (PR #23)**

- **Registration against deactivation of an unregistered student:** previously the two operations shared no cohort lock, and registration did not re-read the User row, so an account deactivated concurrently could still be registered. Fixed as described under Services above, keeping the global lock order (no User lock before a Section lock). Two MySQL races cover it: deactivation first (registration waits and is refused; no profile, name unchanged) and registration first (deactivation waits, then deactivates the now-registered student).
- **Replacement candidates on the Batch Advisor page:** the "holds a post" set was built only from the periods of the advisor's own batches, so a student holding a post in a cohort the advisor can't see could be offered as a candidate. It is now one global query (`current_holder_ids`), keeping the page's query count constant. The services already refused such a submission; a test checks both the list and the refusal.
- **Decision references:** the CI-1 summaries now cite DEC-016, DEC-212, DEC-245, DEC-323 and DEC-324.

---

## 2026-11-18 — Collective Issues V1 product decisions approved

**What was done**

- The owner approved the recommended Collective Issues V1 defaults for O27 (collective issues only) and O36–O54, including the accepted no-moderation limitation (O50) and in-app notifications to current CR/GR after a BA response or resolution (O51).
- Recorded the approved collective-issue rules as DEC-324 and the additional representative notification event as DEC-325 in `DECISIONS.md`.
- O27 remains open only for BA routing in Student Voice and meeting requests; the collective-issue routing part is settled.
- Updated `COLLECTIVE_ISSUES_SPEC.md` to distinguish approved product requirements from the still-unimplemented technical design and to remove the former open-decision blockers from the implementation stages.

**Not done**

- No application code, models, migrations, templates or tests were changed or run. Collective Issues remains unimplemented.
- No Claude Code implementation task has started.

**Next**

- Begin CI-1 implementation planning against DEC-323 and DEC-324. Preserve the approved rules and the existing global cohort-lock order.

---

## Status at a glance (2026-11-18)

| Area | Status |
|---|---|
| V1 product workflows | Confirmed in `DECISIONS.md`. |
| Django foundation | Complete and verified locally. Merged into `main` through PR #1 (merge commit `a1ed704`). |
| Authentication and account foundation | Merged into `main` through PR #3 (merge commit `df47133`). Google sign-in is tested with simulated Google responses only; it has **not** been verified with a real UOL Google account. |
| Design | Forest palette (Light and Dark) and Design D approved (DEC-300 to DEC-308). Written specification: `docs/design/DESIGN_PLAN.md`. Open: O30 and O34; O25 is resolved by DEC-315. |
| Production frontend | Milestone 1 (application shell, role navigation, role home pages, sign-in pages) merged into `main` through PR #6 (merge commit `c9a4cd3`). Verified locally only; not deployed. "Look and feel, finished" (landing page, restyled sign-in pages, Forest admin, unbuilt items hidden) on branch `feat/look-and-feel`. |
| Complaints | "Complaints, finished" (DSA-backed sorting, Go to reference, trie search, Next complaint, Student Home updates, Overview counts, `seed_demo`) on branch `feat/complaints-complete`, awaiting review. Parts 1–3 merged into main through PRs #7–#11. Part 4 specification merged through PR #12 (`4348b15`); Stage 1 (Super Admin workspace and owner assignment) through PR #14 (`5bed61e`); Stage 2 (category management) through PR #15 (`b30d29d`); Stage 3 (in-app notifications) through PR #16 (`d857d27`). Stage 4a (academic terms and the Super Admin term filter) through PR #18 (`1809730`). Stage 4b (analytics) is specified (COMPLAINTS_PART4_SPEC.md section 6, DEC-316 to DEC-322; PR #19, `b7d48a9`) and merged through PR #20 (`0df6dd4`). Stage 5 (final acceptance) is not started. |
| Other product features | Collective issues: Stage CI-1 (CR/GR cohort representation) merged through PR #23 (`efec6f2`); CI-2 to CI-4 (issues, support, Batch Advisor workspace) not implemented. Student Voice is built (entry of 2026-11-23, DEC-326). Meetings are built (entry of 2026-11-23, DEC-328). |
| Deployment | Not done. Production static-file serving and HTTPS settings are not configured. |

---

## 2026-11-18 — Complaints Part 4 Stage 4b: Super Admin Overview analytics (awaiting review)

Branch `feat/super-admin-analytics`, created from `main` at `b7d48a9` (PR #19, the Stage 4b specification, merged on 2026-11-18 at 00:16 Asia/Karachi). **It is not merged.** Technical notes: `docs/technical/COMPLAINTS.md` section 9.

- **What it adds:** the three DEC-281 analytics on the existing Super Admin Overview, for the current academic term only:
  - cohort map, category share, and resolved versus not resolved;
  - a setup state when no term is current;
  - one withheld state for both DEC-319 cases.

  There is no new route, model, migration or dependency.
- **Privacy is decided in `complaints/analytics.py`:**
  - primary suppression under five active students;
  - complementary suppression judged against everything displayed, with `T` known through the category and status chapters;
  - a uniqueness check before display;
  - hidden cells reach the template with no count and no URL.
- **Operational access unchanged:** the Super Admin complaint list and its filters are untouched (DEC-320). The page does not describe the analytics as anonymous.
- **Overview test changed:** `accounts/tests/test_frontend.py` expected the old placeholder headline. It now expects the setup state.
- **Pre-existing issue fixed on this page:** the Overview's Manage buttons were 41px tall on phones; they are now at least 44px.
- **Verification:** recorded in the PR description. These are local runs; there is no hosted CI.

**Adversarial privacy review (before independent review)**

- **Defect found and fixed (medium):**
  - **How it leaked:** a cohort that is real only because complaints were submitted in it this term (no student profile, no advisor assignment) shows on the map that it has at least one complaint. Paired with a zero-complaint complement, the hidden pair's total of 1 then pinned both values. This was reproduced through the real Overview.
  - **Fix:** such cohorts carry a known lower bound of 1. The uniqueness test now works on the slack above the lower bounds. Complements are chosen to restore slack, and the analytics are withheld if none can.
- **Regression tests:** one page-level test (it fails on the earlier code) and two pure-function tests. The exhaustive check over generated grids now includes lower bounds.
- **Leak test hardened:** the HTML leak test could match a hidden count against a database id inside a link (ids keep growing on a kept MySQL test database), and failed once by chance. It now requires the page's links to be exactly the expected figure links, and searches every other text and attribute for hidden values.
- **Wording:**
  - the Overview's privacy note no longer reads as an absolute guarantee (DEC-322);
  - COMPLAINTS.md now says complaint counts can decide whether a preferred complement is usable.

---

## 2026-11-18 — Complaints Part 4 Stage 4b: analytics specification finalised (merged in PR #19)

Documentation only, on branch `docs/stage-4b-analytics-spec` from `main` at `1809730`. No application code, templates, CSS, migrations or dependencies changed. **The analytics are not implemented.** Implementation can start once this documentation PR is reviewed and merged.

- **Decisions:** the owner confirmed the remaining Stage 4b product decisions after a read-only audit. They are recorded as DEC-316 to DEC-322:
  - the current term only, with no selector or comparison;
  - the real-cohort universe, and active students counted at page generation;
  - a uniform hidden presentation, with no access to hidden values through the analytics interface;
  - withheld analytics for a zero total with a suppressed cohort, or when complementary suppression is impossible;
  - aggregate privacy separate from operational Super Admin access (option A);
  - category and order rules;
  - documented residual risks and a privacy review before any pilot.
- **Specification:** `COMPLAINTS_PART4_SPEC.md` section 6 is now the final Stage 4b specification, and the section 8 analytics acceptance criteria match it.
- **Operational access unchanged:** the Super Admin complaint list keeps its permissions and its cohort and term filters (DEC-320). This is documented as a limitation of the analytics privacy guarantee.
- **Corrected out-of-date records:**
  - Stage 4a status in `COMPLAINTS.md`, `ACADEMIC_TERMS.md` and this log;
  - O25, O27, O28 and O31–O33 in `DESIGN_PLAN.md`;
  - the status, roadmap and open-item lines in `MASTER_PROJECT_BRIEF.md` and `PROJECT_CONTEXT.md`.

---

## 2026-11-17 — Complaints Part 4 Stage 4a merged (PR #18)

- **Merge:** PR #18 (academic terms and the Super Admin term filter) was squash-merged into `main` on 2026-11-17 at 23:48 Asia/Karachi (18:48 UTC) as `18097301e185ed4ef1fce4568c0bf738cedbfd63`. Its final PR head was `8c47abb`, which includes the review fixes (`c3b6db1`) and migration `academics/0003_academicterm_dates_supported`.
- **Verification:** the final results are recorded in the Stage 4a entry below. They are local runs; there is no hosted CI.
- **Migrations:** this log doesn't record whether `academics` 0002 and 0003 have since been applied to the owner's development database.

---

## 2026-11-17 — Complaints Part 4 Stage 4a: academic terms (merged in PR #18)

Branch `feat/academic-term`, created from `main` at `290250a`. This entry records the work and its local verification during review; it was merged through PR #18 (see the entry above). Technical notes: `docs/technical/ACADEMIC_TERMS.md` and `COMPLAINTS.md` section 8.

- **Model:** `academics.AcademicTerm`, with a name, start and end dates and a current flag (`TRUE` or `NULL`).
  - **One current term:** a plain unique index on the nullable flag allows at most one current term on both MySQL and SQLite. A check constraint allows only `NULL` or `TRUE`. The check is written as an explicit `IN (TRUE)` comparison: SQLite compiled the first version to a bare truthiness test, which accepted `2` beside `1` (two current terms). The SQLite test run found this and it was fixed before commit; a regression test covers it.
  - **Dates:** a second check requires `end_date >= start_date`.
  - **Names:** duplicates are refused ignoring case and accents.
  - **Never deleted;** the ORM refuses writes to the current flag outside the services.
- **Migration** `academics/0002_academicterm`:
  - additive and reversible;
  - a test reverses and re-applies it on both databases;
  - **not applied** to the owner's development database.
- **Services:** `set_current_term`, `clear_current_term(expected=...)` and `current_term`.
  - Every term row is locked in primary-key order, and the current term is re-read under the locks.
  - The old term is cleared before the new one is set.
  - An `IntegrityError` is converted after the atomic block rolls back.
- **Reporting window:** `term_window()`, from the start date 00:00 Asia/Karachi (inclusive) to the day after the end date at 00:00 (exclusive). Validation keeps dates between 1900 and 9998 so the boundaries stay representable in UTC.
- **Admin:** term management under Academic Structure, with no deletion and a read-only current flag. The "Make current term" action requires exactly one term. The "Clear current term" action requires the current term alone and refuses if another Super Admin changed it in the meantime. Integrity errors are shown as messages, not server errors.
- **Complaint list:**
  - The Super Admin list gains an "Academic term" filter with a chip showing the name and exact dates; the chip's "Remove" link clears only the term.
  - `term` is carried in the Super Admin list state only.
  - The Batch Advisor list ignores a forged `term`, and its queries are unchanged.
  - Student pages are unchanged.
- **Not in this stage:** analytics, suppression or Overview changes. Those are Stage 4b, whose privacy plan is reviewed separately. The allauth W036 warning is untouched.
- **Mutation checks** (each change made temporarily, then restored), all caught by the tests:
  - an inclusive end boundary;
  - a missing term filter;
  - the term carried in Batch Advisor links;
  - the row lock removed;
  - the stored-row guard skipped for new instances.
- **Verification** (local runs; the repository has no hosted CI):
  - **Focused tests on MySQL 8.0.44:** academics 63/63; term filter 21/21.
  - **Full suite on MySQL:** 546/546 in two consecutive `--keepdb` runs.
  - **SQLite:** 546 with 10 MySQL-only skips (the 5 new term concurrency tests and 5 existing ones). Focused: 84, with 5 skips.
  - **Checks:** `check`: no issues. `makemigrations --check --dry-run`: no changes. `compileall` and `git diff --check`: clean.
  - **`migrate --check`:** exits 1, because `academics.0002_academicterm` is unapplied on the development database, as instructed.
- **Browser acceptance** (headless Chrome; 7 states × 6 viewports: 1280×590, 1232×590, 1100×590, 1600×740, 1440×800 and 360px):
  - No horizontal overflow, clipping or covered content.
  - Visible 2px focus on the chip's Remove link and on the term select.
  - The Remove target is at least 44px tall at 360px.
  - **Fix made during testing:** the chip first sat below the open filter panel, under the fold at 1280×590. It was moved above the panel.
  - **Pre-existing:** the only small targets at 360px are the skip link and the wordmark.

**Review follow-up: concurrency fixes (PR #18 review of `3ff03e0`)**

- **Lost update (reproduced with two MySQL connections):**
  - **Cause:** `AcademicTerm.save()` compared the in-memory flag with a fresh read of the row, then wrote every column.
  - **Effect:** an admin edit whose check ran before another Super Admin's "make current" committed wrote `is_current = NULL` back. Both actions reported success and no term was current.
  - **Fix:** ordinary saves of an existing term now never write `is_current`; they update every other field. An explicit change to the flag is refused by comparing with the value the instance was loaded with, not a fresh read, so there is no check-then-write window. A forged unsaved instance with an existing pk is inserted (and refused as a duplicate), never used to overwrite the row. The services remain the only writer, under their row locks.
- **HTTP 500 (reproduced through the admin):**
  - **Cause:** editing the old current term after a switch raised `ProtectedTermError`, which the admin did not handle.
  - **Fix:** with the save fix, that edit now saves normally and the new current term is kept. As a safeguard, the admin change form also turns `ProtectedTermError` (as well as `IntegrityError`) into an error message after its transaction rolls back. Other exceptions are not caught.
- **Unsupported dates:**
  - **Problem:** the 1900–9998 range was enforced only by validation. A term created through the ORM without validation could make the Super Admin list's `?term=` filter fail with a server error.
  - **Fix:** new migration `academics/0003_academicterm_dates_supported` adds a database check constraint. It is reversible, and 0002 is unchanged.
- **Duplicate names differing only in case or accents:** assessed and documented, not changed. Validation (the admin) refuses them; the database refuses exact duplicates on both databases and case or accent variants on MySQL. A portable database rule would need a normalised-name column. See `ACADEMIC_TERMS.md`.
- **Regression tests (proven to fail on `3ff03e0`):** 11 new tests, run against the old `save()` and admin handler: 6 failures and 5 errors.
  - **Real two-connection MySQL races:**
    - an edit paused inside `save()` while the service makes the term current;
    - an edit loaded before the service makes it current;
    - an edit of the old current term after a switch, both paused inside `save()` and loaded before;
    - an edit racing a clear.
  - **Admin:** a stale form saved after a switch (was HTTP 500), and after the term was made current; a refused flag change reported as a message; unrelated errors still raised.
  - **Model:** stale saves, explicit flag changes, `update_fields`, deferred loading, and that the `UPDATE` statement never names the flag.
  - **Dates:** database refusal of unsupported dates, and the widest supported term filtering without error.
- **Verification after the follow-up** (local runs; no hosted CI):
  - **Focused on MySQL 8.0.44:** academics 78/78 with 0 skipped, including all 9 `ConcurrencyTests` (5 of them new); term filter 22/22.
  - **Full suite on MySQL:** 562/562 in two consecutive `--keepdb` runs, 0 skipped.
  - **SQLite:** 562 run, 548 passed, 14 skipped. The skips are the MySQL-only concurrency tests: 9 academic-term ones and the 5 existing ones.
  - **Checks:** `check`: no issues. `makemigrations --check --dry-run`: no changes. `compileall` and `git diff --check`: clean.
  - **Migrations:** 0002 and 0003 were not applied to the development database during this work.

---

## 2026-11-17 — Complaints Part 4 Stage 3 merged (PR #16)

- PR #16 (in-app notification foundation and complaint producers) was squash-merged into `main` on 2026-11-17 at 15:19 Asia/Karachi (10:19 UTC) as merge commit `d857d276f94c38bc081e7b86bf9a3205ddc16dee`. Its final PR head was `fd046a1`.
- **Final change before merge:** the review's source-validation correction. `notify()` accepts only a persisted source record: a Django model instance of the type's declared model, not marked as new, with a pk and database alias, whose row exists on that alias. It has regression tests for:
  - an unsaved source with an unused explicit pk, and one with the pk of an existing row;
  - a stale source whose row was removed with raw SQL;
  - a normal persisted source;
  - `None` and non-model objects, an unsaved instance carrying an alias, a forged instance with no alias;
  - the alias used by the existence check.

  The details are in the Stage 3 entry below.
- **Final verification reported by Claude Code (local runs, not hosted CI; the repository has no CI workflow):**
  - 462/462 tests on MySQL 8.0.44 in two consecutive `--keepdb` runs;
  - 462 on SQLite with 5 MySQL-only skips;
  - the 64 focused notification tests passed on MySQL, and 61 ran successfully on SQLite with 3 MySQL-only skips.
- **After the merge,** the owner applied `notifications.0001_initial` to the local development database, confirmed it with `showmigrations notifications` (`[X] 0001_initial`), and ran `migrate --check` successfully, with no unapplied migrations.
- **Status:** Stage 3 is complete. Stage 4 (academic-term configuration and privacy-safe complaint analytics on the Super Admin Overview) is not implemented. Its implementation plan is being prepared for review.

---

## 2026-11-17 — Complaints Part 4 Stage 3: in-app notifications

**Context**

- Branch `feat/notification-foundation` from `main` at `b30d29d` (Stage 2 merged, PR #15). Implements COMPLAINTS_PART4_SPEC.md section 5 with the reviewed plan and its refinements:
  - write-once notifications on every ORM path;
  - producers allowed for inactive recipients, while user-facing access requires an active user;
  - role-only attribution in response previews;
  - a registry that declares each type's source model and destinations;
  - `change_status()` passing its exact `ComplaintEvent`.
- No product decision changed; no documentation drift was found.

**What was done**

- **New `notifications` app** (`docs/technical/NOTIFICATIONS.md`):
  - **Model:** `Notification` with the unique key (recipient, source_type, source_id), plus unread and recent indexes.
  - **Write-once content:** `update()` and `bulk_update()` accept only `read_at`; upserts are refused; instance `save()` only inserts or updates `read_at`; a newly built object with an existing primary key is refused.
  - **Registry:** source model and allowed destinations per type.
  - **`notify()`:** validated, deduplicated with `get_or_create`, and run inside the caller's transaction.
  - **User-facing services:** scoped to the active user.
  - **Pages:** `/notifications/` (list), POST `open` (marks read, then a 303 redirect to a registry-built destination) and POST `read-all`.
  - **Header entry point for every role:** a sidebar row, a rail bell and a phone-header bell, with an ink badge and a lazy count. It sits outside the role navigation.
- **Complaint producers** (`complaints/notifications.py`, `COMPLAINTS.md` section 7): `change_status()` and `respond()` notify the submitting student inside the same transaction, using that exact event. Status notifications carry the new status (never the note or reason); responses carry a role-only, truncated preview. No other event, and no other recipient.
- **Migration:** `notifications/0001_initial` only (reversible). No complaint migration.

**Verification**

- **Tests:** 56 new tests.
  - **`notifications/tests/test_foundation.py` (23):**
    - every protection path;
    - the database constraint;
    - `notify` validation (type, source model, saved source, destination) and deduplication;
    - inactive recipients receive notifications and keep them after reactivation;
    - user scoping, and tampered destinations;
    - migration reversal on both databases;
    - MySQL concurrency: duplicate `notify`, concurrent `mark_read`.
  - **`complaints/tests/test_notifications.py` (15):**
    - one notification per status change and response;
    - no notes or reasons in status notifications;
    - role-only attribution, with no account identity added and staff-written names kept;
    - exclusions, single recipient, the actor guard and idempotence;
    - rollback both ways, and the workspace flow;
    - the MySQL stale-status race giving exactly one notification.
  - **`notifications/tests/test_views.py` (18):**
    - anonymous, inactive and per-role access, and the registration redirect;
    - 405 on GET, CSRF, and cross-user 404s identical to missing ones;
    - open/read and the 303 redirect; tampered destinations (raw SQL); no access granted to the linked record;
    - the list, marking all read, empty states and pagination;
    - the header label, badge cap and `aria-current`, and the entry point absent from the bottom bar and Overview links;
    - the lazy context processor.
- **Mutation checks:**
  - removing the producer call from `change_status`, or attributing responses by name, fails the producer tests;
  - removing recipient scoping from `mark_read`, or removing the destination allowlist, fails the view and foundation tests.
- **Results:**
  - 454/454 on MySQL 8.0.44 in two consecutive `--keepdb` runs; the 56 Stage 3 tests pass on MySQL.
  - 454 on SQLite with 5 skipped (MySQL-only concurrency tests: `test_only_one_stale_status_change_succeeds`, `test_only_one_notification_for_the_successful_change`, `test_concurrent_submissions_get_distinct_references`, `test_concurrent_mark_read_keeps_one_timestamp`, `test_concurrent_notify_for_one_source_creates_one_row`).
  - `check`: no issues. `makemigrations --check --dry-run`: no changes. `compileall`: exit 0. `git diff --check`: clean.
  - `migrate --check` against the **development** database exits 1 only because `notifications.0001_initial` is not applied there yet; it is left for the owner's approval. The migration is applied by every test run and reversed and re-applied by `MigrationTests` on MySQL and SQLite.
- **Browser:** headless Chrome at 100% zoom, 9 notification states × 6 viewports (1280×590, 1232×590, 1100×590, 1600×740, 1440×800, 360px). States: the student home with a few and with 9+ unread, the list mixed, partly read and paged, keyboard focus, the staff empty state, and the advisor and Super Admin homes.
  - 52/54 clean. The 2 flags are the student home's Quick Access description truncated at 360px, which a render of `origin/main` confirms is pre-existing and unrelated.
  - Re-checked: student complaint pages 66/66, Batch Advisor workspace 60/60, Super Admin workspace 48/48, category pages 48/48.
  - Found and fixed: a duplicate hairline above the list.

**Review follow-up: source validation (PR #16 review)**

- **Found:** `notify()` treated a non-NULL pk plus a matching model label as proof that the source was saved. A probe on a test database created notifications for:
  - an unsaved `ComplaintEvent` with an explicit unused pk;
  - an unsaved one whose pk matched an existing row;
  - a saved one whose row had been removed with raw SQL.
- **Fixed** (`notifications/services._persisted_source_type`): the source must be a Django model instance of the declared model, not marked as new (`_state.adding`), with a pk and a database alias (`_state.db`), and its row must exist on that alias (`_base_manager.using(source._state.db)`). Producers, recipients, attribution, destinations, transactions, immutability and the UI are unchanged. No migration.
- **Tests:** 8 new tests in `NotifyValidationTests`:
  - the four requested cases (unused explicit pk, pk of an existing row, stale row removed by raw SQL inside the test transaction, normal persisted source);
  - `None` and non-model objects;
  - an unsaved instance that carries an alias;
  - a forged instance with no alias;
  - the existence query running on the source's own alias.

  Against the previous implementation, every new test fails except the persisted-source case.
- **Results after the follow-up:**
  - 462/462 on MySQL 8.0.44 in two consecutive `--keepdb` runs; 462 on SQLite with the same 5 MySQL-only skips; the 64 focused notification tests pass on MySQL (61 run and 3 skipped on SQLite).
  - `check`, `makemigrations --check --dry-run`, `compileall` and `git diff --check`: clean.
  - The development database still has `notifications.0001_initial` unapplied, as agreed.

**Not changed / limitations**

- The student home's "Your latest updates" (DEC-303) still awaits seen/unseen tracking.
- There is no retention or clean-up of notifications.
- No other DEC-270 producers yet.
- Notifications reference their source by model label and pk, not a database foreign key. `notify()` verifies that the source row exists when it creates the notification; complaint events are insert-only and cannot be deleted through the ORM.

---

## 2026-11-17 — Complaints Part 4 Stage 2: category and subcategory management

**Context**

- Branch `feat/complaint-category-management` from `main` at `5bed61e` (Stage 1 merged, PR #14). The investigation report's assumptions were confirmed against that commit.
- Owner decisions:
  - historical complaints show the current name, with no snapshots;
  - management lives on portal pages, not Django admin;
  - the last active category can't be deactivated;
  - subcategories may be created under an inactive category;
  - no audit history;
  - complaint usage counts on the index;
  - "(inactive)" shown to staff only;
  - no migration;
  - duplicates treated like MySQL's case- and accent-insensitive collation;
  - a subcategory's parent can't change;
  - no hard deletion of either model.
- **No migrations.**

**What was done**

- **Models:** `CategoryQuerySet` refuses queryset `delete()`, and both models refuse instance `delete()` (`ProtectedRecordError`), even when unreferenced; `update()` is unchanged. `ComplaintSubcategory.save()` refuses a parent change, checked against the stored row.
- **`complaints/category_services.py`:** create, rename, activate/deactivate and move for categories and subcategories. Each operation:
  - re-checks for an active Super Admin and runs in a transaction;
  - normalises names and checks duplicates ignoring case and accents, including inactive records, converting `IntegrityError` into the same field error;
  - appends new records, and for moves locks and renumbers siblings so ties can't block them;
  - never cascades deactivation to subcategory flags, and refuses to deactivate the last active category.
- **Pages:**
  - `/super-admin/complaint-categories/`: index and category pages, every change POST + CSRF with Post/Redirect/Get, subcategory lookups through their parent, no delete route.
  - The "Complaint Categories" navigation item now links here, which also adds it to the Overview's Manage links.
- **Staff labels:** "(inactive)" in staff case details, staff category filters and Super Admin rows; student pages are unchanged.
- **Accessibility fix (shared):** `AccessibleErrorsMixin` now also marks fields when an error is added later with `add_error()`. Service-raised field errors, such as duplicates, previously showed their message but left the input unmarked; this also covers the existing complaint forms. On the category pages, an invalid field is scrolled into view and focused.
- **Two existing tests adapted** to "no hard deletion":
  - the seed-migration test no longer clears the table with `delete()`;
  - category deletion now expects `ProtectedRecordError`.

**Verification**

- Tests: 44 in `complaints/tests/test_category_management.py`, covering:
  - model guards: delete refused, `update()` kept, parent fixed;
  - services: permissions for every operation, normalisation, duplicates (case, accents, inactive, per parent), `IntegrityError`, ordering (ties, boundaries, per parent, student-form order), activation (no cascade, last active, inactive parent, reactivation), historical integrity;
  - pages: access by role and state, 405 on GET, CSRF, 404 for unknown ids and forged pairings, forged values, no delete route, counts, order and disabled boundary moves, page flows, accessible errors including service-raised ones, navigation and the Overview link;
  - staff labels, filtering by an inactive category, and students seeing the current name without the marker.
- **Mutation checks:**
  - disabling the service permission check fails the permission test for every operation and actor;
  - disabling the last-active rule fails both last-active tests;
  - removing the `add_error()` marking fails the service-error assertion.
- **Review follow-up: subcategory parent bypasses.**
  - **Found:** `ComplaintSubcategory.save()` guarded only instance saves. A probe on a test database moved a subcategory to another category through seven paths:
    - `update(category=…)` and `update(category_id=…)`, including through `category.subcategories.update()`;
    - `bulk_update([...], ["category"])`;
    - `other.subcategories.add(sub)` and `.set([sub])`, which in bulk mode update through the base manager;
    - an upserting `bulk_create(update_conflicts=True, update_fields=["category"])`.
  - **Fixed:**
    - `SubcategoryQuerySet` refuses `update()` / `bulk_update()` naming `category` or `category_id`, and upserts that update `category`. Other fields, and inserts, are unaffected.
    - A guarded reverse descriptor on `ComplaintCategory.subcategories` refuses `add()` / `set()` when they would move an existing subcategory of another category. It is used instead of `Meta.base_manager_name`, which would need a migration.
    - **No migration.**
  - **Tests:** 6 new model tests covering each path, plus non-parent updates and legitimate creation still working, and historical complaints keeping their category and subcategory. Against the previous model, the 5 bypass tests fail.
- Results:
  - **After the follow-up:** 398/398 on MySQL 8.0.44 in two consecutive `--keepdb` runs; 398 on SQLite with the same 2 MySQL-only skips; the 50 Stage 2 tests pass on MySQL.
  - **Before the follow-up:** 392/392 on MySQL 8.0.44 in two consecutive `--keepdb` runs; the 44 Stage 2 tests passed on MySQL and SQLite.
  - 392 on SQLite with 2 skipped (MySQL-only: `test_only_one_stale_status_change_succeeds`, `test_concurrent_submissions_get_distinct_references`).
  - `check`: no issues. `makemigrations --check --dry-run`: no changes. `migrate --check`: exit 0. `compileall`: exit 0. `git diff --check`: clean.
- Browser: headless Chrome at 100% zoom, 8 category-page states × 6 viewports (1280×590, 1232×590, 1100×590, 1600×740, 1440×800, 360px) = 48/48 clean. The states were: the index, an active category, a long-named category, an inactive category, the last active category, a create error, a subcategory error and keyboard focus.
  - Re-checked: student complaint pages 66/66, Batch Advisor workspace 60/60, Super Admin workspace 48/48.
  - Found and fixed during the checks: name links under 44px on phones, inline buttons misaligned beside an error, errors below the fold not brought into view, and the unmarked service-raised field errors.

---

## 2026-11-17 — Complaints Part 4 Stage 1: Super Admin workspace and owner assignment

**Context**

- Issue #13; branch `feat/super-admin-complaints-workspace` from `main` at `4348b15` (Part 4 specification, PR #12). Stage 1 only: no categories, notifications, analytics or academic terms.
- **No migrations.** `Complaint.responsible`, the `RESPONSIBLE_CHANGED` event and `services.assign_responsible` already existed from Part 1.

**What was done**

- A department-wide Super Admin complaints workspace at `/super-admin/complaints/`, with Respond, Update status and owner actions. Details are in `docs/technical/COMPLAINTS.md` section 5.
- **List:**
  - search by reference, title, student name or SAP ID;
  - exact-cohort (every known cohort), status (the spec's list, All by default), category (including inactive) and owner (Any, Unassigned, current owners) filters;
  - a factual sort, pagination, and the list state kept across links and redirects;
  - three distinct empty states: no complaints, no matches and an empty selected cohort.
- **Case:** the Part 3 case pane, plus the responsible owner in the context, staff history including owner changes, and an owner panel. The panel offers the active Batch Advisors of the exact cohort or "Take it over yourself"; choosing the current owner is a no-op with a message.
- **Owner eligibility:** the rule is now one function, `services.is_eligible_owner`, used by `assign_responsible` (behaviour unchanged). `services.eligible_advisors` feeds the form.
- **Shared engine:** the Part 3 workspace was generalised into `complaints/workspace.py` (a `Workspace` configuration per role) with thin `advisor_views.py` and `admin_views.py`. Templates moved to `templates/complaints/workspace/`. Batch Advisor behaviour is unchanged, and all Part 3 tests pass without modification.
- The Super Admin "Complaints" navigation item links to the workspace.

**Interpretations to confirm (consistent with both the spec and Issue #13)**

- **Batch Advisor history:** owner-change history appears in the **Super Admin** workspace only. The spec says BAs "may" see it; the issue says existing BA behaviour stays intact. Enabling it for BAs is a one-line change.
- **Take-over:** the owner form offers eligible BAs and taking it over yourself (DEC-310 "a Super Admin taking it over"), not assignment to another Super Admin. The service still accepts any active Super Admin, as before.
- **Status filter:** All, Received, Under Review, Resolved and Rejected, as listed in spec section 3.1. The BA workspace keeps its additional "Open" option.

**Verification**

- Tests: 34 new tests in `complaints/tests/test_super_admin_workspace.py`, covering:
  - access by role and state, POST-only actions and unknown references;
  - navigation, department-wide listing, rows, search including title and SAP ID;
  - exact cohort filter and choices, forged values, the empty cohort and empty department;
  - status, inactive-category and owner filters; sort, pagination and list state;
  - full staff history with owner changes, unassigned state, Super Admin respond/status, stale status and untouched originals;
  - eligible choices, one event per real change, the same-owner no-op, reassign and take-over;
  - wrong-cohort, student, inactive and other-Super-Admin rejection, and the service-level rejection;
  - the no-longer-eligible label, non-owner advisors keeping their actions, owners gaining nothing outside their cohort, and BA and student views unchanged;
  - no queue or priority language.
- **Mutation check:** forcing owner changes into every staff history fails both the new BA-unchanged test and the existing Part 3 history test.
- Results:
  - 348/348 on MySQL 8.0.44 in two consecutive `--keepdb` runs; the 34 Stage 1 tests pass on MySQL and SQLite.
  - 348 on SQLite with 2 skipped (MySQL-only: `test_only_one_stale_status_change_succeeds`, `test_concurrent_submissions_get_distinct_references`).
  - `check`: no issues. `makemigrations --check --dry-run`: no changes. `migrate --check`: exit 0. `compileall`: exit 0. `git diff --check`: clean.
- Browser: headless Chrome at 100% zoom, 8 Super Admin states × 6 viewports (1280×590, 1232×590, 1100×590, 1600×740, 1440×800, 360px) = 48/48 clean. The states were: the list, filtered list, empty cohort, owned case, unassigned case, closed case, owner error and owner-select focus. The checks covered overflow, clipped or covered content, fonts, outside requests, touch targets and focus. The 10 Part 3 Batch Advisor states, re-run after the template move: 60/60 clean.

---

## 2026-11-17 — Complaints Part 4: scope and specification

**Owner-approved decisions**

- O27 (complaint owner): manual designation by a Super Admin; no automatic assignment. Eligible owners are active advisors assigned to the exact cohort, or a Super Admin taking over. Existing cohort-advisor access remains unchanged (DEC-310). The separate BA-routing question for collective issues, Student Voice and meetings remains open.
- O28: cancellation requests remain record-only; no status change or approval/decline workflow (DEC-311).
- O33: no response-required classification or “Waiting for you” queue (DEC-312).
- O31: resolved vs not resolved classification is fixed, with rejected complaints separately identified (DEC-313).
- O32: one academic-term reporting window, using submission date and explicit displayed dates (DEC-314).
- O25: suppress cohort breakdowns below five active students and apply complementary suppression (DEC-315).

**Specification**

- Added COMPLAINTS_PART4_SPEC.md covering Super Admin complaint oversight, category management, in-app notifications, privacy-safe analytics, permissions, tests and implementation sequence.
- Corrected the status at a glance: Part 3 was merged through PR #11; it is not awaiting review.
- No Part 4 implementation has started. The specification must be reviewed and merged before Claude Code receives the implementation task.

---

## 2026-11-17 — Complaints Part 3: Batch Advisor complaints workspace

**Context**

- Branch `feat/advisor-complaints-workspace` from `main` at `ca07b44`, which includes the registration fix (PR #9, `28bfd1e`) and the approved specification (PR #10, `ca07b44`).
- Implements `docs/technical/COMPLAINTS_PART3_SPEC.md` with the owner-approved decisions P3-1 to P3-8. There are no model or migration changes.

**What was done**

- One responsive workspace for Batch Advisors at `/advisor/complaints/` and `/advisor/complaints/<reference>/`, with POST routes for Respond and Update status. Details are in `docs/technical/COMPLAINTS.md` section 3.
- **Access:** `batch_advisor_required` on every view. The list starts from `visible_complaints` (exact cohorts); every case, on GET and POST, is loaded with `get_visible_complaint` (the same 404 for an out-of-cohort reference as for an unknown one). The cohort filter accepts only the advisor's own assignments.
- **List:**
  - a true-count headline;
  - search by reference, student name or SAP ID (P3-3);
  - cohort, status (All by default, P3-4) and category filters, and a sort by latest activity or newest submitted;
  - 20 per page, with the list state kept across links and redirects;
  - factual "Cancellation requested" and "Reopened by student" labels (P3-2).
- **Case:**
  - Header, status journey and the student's original complaint.
  - History newest first, with names and roles (P3-7; students keep oldest first). Owner changes are hidden (O27).
  - Context: name and SAP ID, no email (P3-1); the cohort at submission only (P3-5); and the active advisors of that exact cohort.
  - Separate Respond and Update status forms (DEC-305). The status form offers only the allowed transitions, requires a resolution note or rejection reason, and sends the status the advisor saw.
- **`services.change_status(..., expected_status=None)` (P3-6):** if given, it is compared under the existing row lock, and a stale change is refused with code `stale_status`. Existing callers are unchanged.
- **Navigation and overview:** the Batch Advisor "Complaints" rail and drawer item links to the workspace and stays current on its sub-pages. Each assigned-cohort card on the advisor overview opens the workspace filtered to that exact cohort (P3-8).
- **Presentation:** `student_timeline` and the new `staff_timeline` share one event mapping; the student output is unchanged.
- **Accessibility fixes found during this work:**
  - The shared field include rendered help text with an id that did not match the `aria-describedby="<id>_helptext"` Django adds, and on errors the mixin replaced that reference. Help text is now linked, and stays linked alongside the error.
  - Radio buttons had no visible keyboard focus, because Bootstrap's `.form-check-input:focus` removed the outline. Restored.
  - Two Part 2 assertions were updated to the stricter, correct `aria-describedby` value.

**Verification**

- Tests: 45 new tests in `complaints/tests/test_advisor_workspace.py`, covering:
  - access by role and state, and exact-cohort and cross-batch isolation;
  - shared cohorts, and out-of-cohort references returning the same 404 on GET and both POSTs;
  - forged cohort filters, search, filters, sorting, pagination and the list state;
  - responses, allowed transitions and mandatory notes;
  - stale `expected_status` in the view and the service;
  - history order, hidden owner changes and the context panel;
  - navigation and cohort links, and the absence of a queue, owner or cancellation controls;
  - a real two-connection stale-status race on MySQL.

  With the safeguard disabled, the four stale-status tests fail, including the MySQL race.
- Results:
  - 314/314 on MySQL 8.0.44 in two consecutive `--keepdb` runs; the focused advisor tests pass 45/45 on MySQL.
  - 314 on SQLite with 2 skipped (the MySQL-only concurrency tests); 45 advisor tests, with 1 skipped.
  - `check`: no issues. `makemigrations --check --dry-run`: no changes. `migrate --check`: exit 0. `compileall`: OK. `git diff --check`: clean.
- Browser: headless Chrome at 100% zoom, 10 workspace states × 6 viewports (1280×590, 1232×590, 1100×590, 1600×740, 1440×800, 360px) = 60/60 clean. The states were: the list, filters, case, cancellation case, closed case, both error states, keyboard focus, the advisor overview and no assignments. The checks covered overflow, clipped or covered content, fonts, outside requests, touch targets and focus.
  - Part 2 student pages re-checked: 66/66 clean.
  - Found and fixed: missing radio focus, truncated filter selects and search placeholder in the narrow list pane, the student name repeated in the header and context, and 41px buttons on phones.

**Limitations**

- O27, O28 and O33 remain open, as specified.
- No seen/unseen tracking and no notifications (DEC-270).
- Super Admin complaint oversight is Part 4.

---

## 2026-11-17 — Complaints Part 2: student pages

**Context**

- Branch `feat/student-complaints-frontend` from `main` at `06bbc2a` (PR #7 merged). Built on the PR #6 shell and the Part 1 services; no model or migration changes.
- The repository has no `AGENTS.md`; the decision register, design plan and this log were followed. DEC-031 names the student list "My Submissions", so the page uses that name; the navigation item stays "Complaints" (DEC-304).

**What was done**

- Three student pages under `/student/complaints/`: My Submissions (list), Submit a complaint, and Complaint details, plus POST actions for further information, "Still not resolved" and a cancellation request. Routes and behaviour are documented in `docs/technical/COMPLAINTS.md`.
- **Access:** `student_required` on every view, and `get_visible_complaint` for every complaint, so another student's reference returns the same 404 as an unknown one. Every change goes through `complaints.services`. The form has no student or cohort fields.
- **Submission:**
  - Active categories and their active subcategories only, grouped so the list works without JavaScript, with the cross-category check repeated in the form.
  - A non-blocking duplicate notice built from the student's own open complaints (`possible_duplicates`).
  - Post/Redirect/Get to the new complaint, a message giving its reference, and the button disabled after the first click.
- **Details:**
  - Reference, status, category, submission time, the cohort at submission, the status journey, and the original description shown read-only.
  - History in plain language, with staff shown by role only and owner changes hidden from students (O27).
  - Actions: further information is always available; "Still not resolved" appears only when Resolved; a cancellation request is offered for open complaints until one is recorded, and only records it (O28). If the service refuses an action because of the complaint's state, it is explained in a message and nothing changes.
- **Integration:** the student "Complaints" navigation item and the "Submit a complaint" Quick Access action now link to these pages; Complaints stays marked as current on its sub-pages. `AccessibleErrorsMixin` was extracted from the registration form so both forms share the ARIA error handling.
- **Styles:** new components in `static/css/app.css` built from the existing tokens: filter chips with the ink selection, hairline list rows, status journey, original-description block, timeline and action panels. `static/js/complaints.js` provides progressive enhancement only.

**Verification**

- Tests: 32 new tests in `complaints/tests/test_student_views.py`, covering:
  - access by role, anonymous, deactivated and unregistered users;
  - another student's reference, and POST-only actions;
  - submission, cohort from the profile, inactive categories, mismatched or unknown subcategories, an entirely empty POST, kept values and ARIA errors, overlong input, and the duplicate notice;
  - list, filter, pagination and empty states;
  - details, timeline privacy and the three actions, including refused actions;
  - navigation integration.
- Two PR #6 tests that asserted "Complaints" and "Submit a complaint" were not yet links were updated to the new behaviour; Student Voice and Meetings are still checked as unavailable.
- Review fix: an entirely empty POST to the submission page created an unbound form (an empty `QueryDict` is falsey), so the blank form came back without errors. The form is now bound on every POST, and a regression test covers it.
- Results: 268/268 on MySQL 8.0.44 in two consecutive `--keepdb` runs, and 268 on SQLite with 1 skipped (the MySQL-only concurrency test). `check`: no issues. `makemigrations --check --dry-run`: no changes. `migrate --check`: exit 0.
- Browser: headless Chrome at 100% zoom at 1280×590 (DEC-307), 1232×590, 1100×590, 1600×740, 1440×800 and 360px. 11 page states (empty, filtered and full lists; the form, its errors and the duplicate notice; received, resolved, cancellation-requested, error and keyboard-focus details) × 6 viewports = 66 combinations. All have no horizontal overflow, no clipped or covered content, local fonts, no outside requests, and touch targets of at least 44px on phones.
  - Found and fixed during the checks: status filter chips scrolling out of view at 360px (now wrap), dates breaking mid-date, a dangling journey connector on small phones, and controls under 44px on phones.

**Limitations**

- O27, O28 and O33 remain open; see `docs/technical/COMPLAINTS.md` section 3.
- The student home's "Your latest updates" does not yet list complaint activity (needs seen/unseen tracking, DEC-303).
- Batch Advisor and Super Admin complaint screens, category management, notifications and analytics are Parts 3–4.

---

## 2026-11-17 — Complaints Part 1: backend foundation

**Context**

- Branch `feat/complaints-foundation`, from `main` at `5b87417` (after PR #5). Backend only: no views, URLs, templates or admin screens.
- Implements DEC-030, DEC-031 and DEC-220 to DEC-230 within the exact-cohort rules of DEC-020, DEC-204, DEC-205 and DEC-210.

**What was done**

- New `complaints` app.
  - `ComplaintCategory` and `ComplaintSubcategory`: database-managed and deactivated rather than deleted (DEC-220). Migration `0002_initial_categories` adds Academic, Non-academic, Personal/Wellbeing and Other as ordinary rows; no code depends on those names.
  - `Complaint`:
    - the submitting student;
    - the exact cohort at submission (batch, semester and section foreign keys, kept if the student's profile later changes);
    - category, optional subcategory, title, original description and status;
    - an optional responsible owner;
    - timestamps.
  - Reference IDs such as `CMP-2026-00042` are derived from the primary key inside the submission transaction, so concurrent submissions cannot collide, and the column is unique.
  - Statuses: Received, Under Review, Resolved and Rejected (DEC-221), with a database check. There are no priority or overdue states (DEC-226).
  - `ComplaintEvent`: an immutable history entry for submission, status changes, "Still not resolved", responses, further information, cancellation requests and changes of responsible owner. Database checks require a rejection reason and a resolution note, text on responses and further information, and both ends of every status change.
  - Every foreign key uses PROTECT, and complaints and events refuse `save` edits and `delete`. Deactivating academic structure or a category keeps every complaint and its history (DEC-210).
- `complaints.services`: every state change runs in a transaction, locks the complaint row, checks permission and records an event.
  - Submission takes the cohort from the student's own registered profile, never from the request, and requires it to be active. The category and subcategory must be active.
  - Status changes by a cohort Batch Advisor or the Super Admin: Received → Under Review, Resolved or Rejected; Under Review → Resolved or Rejected.
  - Responses never change the status.
  - The student's "Still not resolved" returns a resolved complaint to Under Review (DEC-222).
  - Further information keeps the original description (DEC-223).
  - A cancellation request is recorded only (DEC-224, O28).
  - The Super Admin can assign, reassign or take over the responsible owner (DEC-227, DEC-228).
  - Possible duplicates are the student's own open complaints in the same category. They are a warning only and never block a submission (DEC-225).
- `complaints.permissions` (DEC-229, DEC-205):
  - **Students:** only the complaints they submitted.
  - **Batch Advisors:** only complaints whose stored cohort exactly matches one of their assignments, so shared cohorts work and partial matches grant nothing.
  - **Super Admins:** everything.
  - **Inactive users:** nothing.
  - `get_visible_complaint` returns 404 for anything outside the user's scope.
- `accounts.permissions`: the exact-cohort filter is now public (`assigned_cohort_filter`) so complaints reuse it rather than duplicate it.

**Tests**

- 46 new tests in `complaints/tests/`:
  - submission and validation;
  - reference uniqueness, including 8 concurrent submissions on separate MySQL connections;
  - exact-cohort access, including the same semester and section in another batch, partial matches, shared cohorts and unassigned advisors;
  - changing a reference to reach another student's complaint;
  - the status rules and mandatory notes, "Still not resolved", further information and immutable history;
  - cancellation requests, and the responsible owner;
  - deactivated structure and categories.
- Results: 216/216 on MySQL 8.0.44 (`manage.py test --keepdb`) and 216 on SQLite with 1 skipped (the concurrency test needs row locking, which SQLite lacks).
- `manage.py check`: no issues. `makemigrations --check --dry-run`: no changes. `migrate --check`: exit 0, with only the known allauth W036 warning.

**Review follow-up: bulk ORM operations (2026-11-17)**

- Found: the instance-level `save()`/`delete()` guards did not cover Django's bulk paths. A probe on a test database confirmed that these went through:
  - `QuerySet.update()`, including through `complaint.events`;
  - `bulk_update()`;
  - `QuerySet.delete()`;
  - an upserting `bulk_create(update_conflicts=True)`.

  Together they could rewrite or delete history, change a complaint's status or description, or delete a complaint that had no events yet.
- Fixed: `Complaint` and `ComplaintEvent` now use a `ProtectedQuerySet` that refuses `update()`, `bulk_update()`, `delete()` and upserting `bulk_create()`, raising `ProtectedRecordError` (a `ValidationError`).
  - Plain inserts still work.
  - The services are unaffected because `Model.save()` updates rows through Django's internal `_update()`.
  - No migration was needed.
- Scope: this covers the application's ordinary ORM paths. It does not stop raw SQL, direct database access or Django's private `_base_manager` / `_update()` APIs.
- Tests: 16 new tests in `complaints/tests/test_immutability.py` run each real operation and check that the database is unchanged. Two existing tests were updated to the new mechanism with the same assertions: the duplicate-reference test now collides through `save()`, and complaint deletion now expects `ProtectedRecordError`. Run against the previous models, 12 of the 16 new tests fail; the other 4 cover paths that were already protected.
- Results: 232/232 on MySQL 8.0.44 in two consecutive `--keepdb` runs, and 232 on SQLite with 1 skipped. `check`: no issues. `makemigrations --check --dry-run`: no changes. `migrate --check`: exit 0, with only the known allauth W036 warning.

**Review follow-up: detached instances (2026-11-17)**

- Found: the instance guards trusted in-memory state. A newly constructed object given an existing primary key has `_state.adding=True` and none of the description captured on load, so `save()` updated the stored row. Reproduced on a test database:
  - `ComplaintEvent(pk=existing, ..., created_at=...).save()` rewrote an event's kind and message;
  - `ComplaintEvent(pk=existing, message=...).save(update_fields=["message"])` rewrote a message;
  - `Complaint(pk=existing, ...).save()` and `Complaint(pk=existing, description=...).save(update_fields=["description"])` replaced the original description.

  A bare detached event save was stopped only incidentally, by the NOT NULL check on `created_at`.
- Fixed:
  - `ComplaintEvent.save()` refuses `update_fields` and any primary key that already exists, and always inserts (`force_insert=True`), so it can never update a row. A duplicate key racing in between fails in the database.
  - `Complaint.save()` compares the description with the stored row whenever the save could write it, instead of relying on the value captured on load (the `from_db` hook was removed). The services save with `update_fields` that exclude `description`, so they make no extra query.
  - No migration was needed.
- Scope: the `Complaint` guard protects the original description only, as specified. A detached `save()` can still change other complaint fields; status and owner changes are meant to go through `complaints.services`. Raw SQL and Django's private APIs remain outside what the ORM can protect.
- Tests: 4 new tests in `complaints/tests/test_immutability.py` check that the database is unchanged after each refused attempt. Run against the previous models (`b344091`), the 3 detached-instance tests fail; the fourth (saving with an unchanged description is allowed) passes on both, as intended. No test was removed or skipped.
- Results: 236/236 on MySQL 8.0.44 in two consecutive `--keepdb` runs, and 236 on SQLite with 1 skipped (the MySQL-only concurrency test). `check`: no issues. `makemigrations --check --dry-run`: no changes. `migrate --check`: exit 0.

**Limitations from open decisions**

- O27: no responsible owner is assigned automatically; only the Super Admin sets it. Every Batch Advisor of the cohort can act on a complaint until O27 decides whether actions are limited to the owner.
- O28: a cancellation request is only recorded. It does not change the status, and nobody approves or rejects it.
- O33: no event is classified as needing an advisor response, and there is no "Waiting for you" queue.

**Not done (later parts)**

- Student screens (submit, My Submissions, history), Batch Advisor and Super Admin complaint screens, category management for the Super Admin, in-app notifications for status changes and responses (DEC-070, DEC-270), and the DEC-281 analytics.

---

## 2026-11-17 — Production frontend milestone 1 (PR #6)

**Context**

- Built from the approved Design D direction (DEC-300 to DEC-307) on the existing Django views. The backend, permissions and product scope were not changed.

**What was done**

- Self-hosted Inter and Newsreader (variable woff2, with their OFL licences) and vendored Bootstrap 5.3.3. Pages make no requests to outside sites.
- Base, sign-in and application layouts using the Forest Light tokens, a skip link and the ink active-navigation indicator (DEC-301).
- Role navigation from one context processor (`accounts/navigation.py`):
  - Student: sidebar; on phones, a bottom bar with exactly four destinations and no "More" (DEC-304).
  - Batch Advisor: 72px icon rail; drawer on phones.
  - Super Admin: grouped sidebar with no Statistics destination (DEC-306); drawer on phones.
  - Destinations whose module is not built yet are shown as unavailable ("Soon") and are not links.
- Student Dashboard: date, exact cohort, greeting, a personal summary calculated from the student's own updates (`accounts/presentation.py`; "Nothing needs your attention today." when there are none, DEC-303), three Quick Access actions shown as unavailable until their modules exist, and empty states.
- Batch Advisor and Super Admin overviews with empty states and no invented figures. The Super Admin page links to the existing admin pages for Students, Batch Advisors and Academic Structure. The DEC-281 analytics are not built yet.
- Sign-in, sign-in denied and registration restyled. Registration shows the SAP ID taken from the email, and invalid fields carry `aria-invalid` and `aria-describedby`.
- The django-allauth pages a user can reach (sign-out confirmation, sign-in cancelled, sign-in error, account inactive) use the portal layout; Django messages are shown on every page.
- Newsreader + Inter follow the preferred direction in O30, which remains open. Only the Light theme is implemented (O34 open).

**Review and merge**

- A final review before merging found and fixed: messages missing on the sign-in pages, unstyled allauth pages, navigation landmarks and decorative icons, phone touch targets below 44px, the phone bottom bar floating on short pages, and two visual defects.
- Merged into `main` by the owner on 2026-11-17 (00:35 Asia/Karachi) as merge commit `c9a4cd3972b238aa21a00b0e9f07b332d3b10129`, bringing in `7355fb4`, `fa3c240` and `4dc7efa`.

**Verification (local, on the merged `main`)**

- Tests: 170/170 passing on MySQL 8.0.44 (`manage.py test --keepdb`) and 170/170 on SQLite. These include 34 frontend tests.
- `manage.py check`: no issues. `makemigrations --check --dry-run`: no changes. `migrate --check`: clean. `findstatic` finds the stylesheet, Bootstrap and the fonts.
- Before merging, every page state was checked in headless Chrome at 100% zoom at 1280×590 (HP EliteBook 840 G8 in Opera, DEC-307), 1232×590, 1100×590, 1600×740, 1440×800 and 360px wide: no horizontal overflow, local fonts loaded, no outside network requests. Headless viewports approximate the device; the physical laptop was not used.

**Not done / still unverified**

- Sign-in with a real UOL Google account has not been tested; all OAuth tests use simulated Google responses.
- Production deployment: static files need `collectstatic` and a serving setup, and `check --deploy` still reports the HTTPS settings (HSTS, SSL redirect, secure cookies) and `DEBUG` as unset for production. Nothing has been deployed.

---

## 2026-11-16 — Design phase: Forest palette and Design D

**Context**

- The owner reviewed the Frontend Design Research Report (kept outside the repository) and asked for rendered comparisons before choosing a palette or page designs.

**What was done**

- Palette: Forest and Indigo, light and dark, were compared in a development-only preview (PR #4). The comparison found that the Forest current-navigation tint and the Resolved badge are nearly identical in Forest Light, which led to the ink active-navigation indicator. The owner approved Forest (Light and Dark). PR #4 was later closed as obsolete without merging; its preview page is not in `main`.
- Key pages: low-fidelity explorations and then Design D were prepared for the Student Dashboard, the Batch Advisor Complaints workspace and the Super Admin Overview (PR #5). The owner approved Design D as the visual reference for production.
- Laptop zoom investigation: the earlier "too enlarged" feel at 100% zoom came from fixed pixel sizes composed for about 1440×900. The fix is fluid, height-bounded display sizes and container queries, and the HP EliteBook 840 G8 in Opera at 100% (about 1280×590) became the acceptance target.
- Recorded DEC-300 to DEC-308 in `DECISIONS.md` (section 1.13) and the open items O30 to O34, with notes on O18 and O25. Written specification: `docs/design/DESIGN_PLAN.md`.

**Documentation cleanup (2026-11-17, PR #5)**

- On the owner's instruction, the design-phase HTML, CSS and JavaScript prototypes were removed from PR #5 and not replaced. `DESIGN_PLAN.md` is kept as the written production specification, with the Forest Dark values copied in from the palette comparison so DEC-301's fixed values stay recorded.
- PR #5 was brought up to date with `main` by merging `main` into it (no rebase or force-push).

**Not decided**

- O25 (small-cohort privacy threshold), O30 (final typography), O31 (resolved vs not resolved), O32 (reporting window), O33 ("Waiting for you" events) and O34 (System theme option) remain open. Their recommendations are not decisions.

---

## 2026-11-16 — Authentication and account foundation

**Context**

- PR #2 (development log update) was merged into `main` as merge commit `6fc52b7`. This work branches from that commit as `feat/auth-account-foundation`.
- The full design is documented in `docs/technical/AUTHENTICATION.md`.

**What was done**

- Google sign-in for every role through one shared page, using django-allauth 65.22.1 (DEC-010, DEC-200). This is a proposed resolution of O3 and needs the owner's approval as a new dependency.
  - Sign-in starts with a CSRF-protected POST and uses `state` and PKCE.
  - ID tokens are checked for issuer, audience and expiry.
  - Google's email must be verified, and its hosted-domain (`hd`) claim must be present and allowed by default.
  - Password login, sign-up and reset are disabled. The Django admin's password login page redirects to Google sign-in.
- Identity rules (DEC-011, DEC-012, DEC-013):
  - Only valid student emails (eight-digit SAP ID at `@student.uol.edu.pk`) can sign up.
  - Super Admin-created accounts are activated by linking on first sign-in.
  - Unknown staff emails and personal Google accounts are refused.
  - Each account is bound to one Google identity. A different identity, or a changed Google email, is refused.
- Student registration after first sign-in (DEC-201): full name, batch, semester and section. The SAP ID is taken from the email and the department defaults to Software Engineering. Registration is one-time (DEC-202). Unregistered students are kept on the registration page whatever URL they request.
- New `academics` app: database-managed batches, semesters and sections that are deactivated rather than deleted (DEC-020, DEC-210).
- Account model:
  - Review M1: the role is the single source of truth. Only the Super Admin holds `is_staff`/`is_superuser`, enforced on every save.
  - Review M2: `create_user()` validates the email format, the role, the role's email rule and uniqueness.
  - New `User.full_name`, a `StudentProfile` with a unique SAP ID, and an `AdvisorAssignment` linking a Batch Advisor to a semester and section, later scoped to batch + semester + section (see the follow-up below). One advisor can hold several assignments, and several advisors can share a section (DEC-204).
  - `StudentProfileChange` audits the Super Admin's corrections (DEC-211).
  - Accounts are deactivated, not deleted (DEC-212).
- Staff provisioning in the Django admin: the Super Admin creates Batch Advisor accounts from name and official email, with no password, and assigns semesters and sections (DEC-013). There is no Batch Advisor self-registration.
- `manage.py bootstrap_super_admin` creates the initial Super Admin (DEC-203). It runs only when none exists, requires a staff email and sets no password. This is a proposed resolution of O26.
- Reusable access control in `accounts.permissions`: role decorators, plus `visible_student_profiles()` and `can_access_section()` scoped by assignments. `can_access_section()` was renamed to `can_access_cohort()` in the follow-up below.
- Session hardening: 8-hour sessions, HttpOnly and SameSite=Lax cookies, and secure cookies whenever `DEBUG` is off.
- Placeholder role pages only. No dashboard interfaces were built (DEC-120).
- Migrations `academics/0001_initial` and `accounts/0002_account_foundation`, both additive, applied to the development database.

**Tests**

- The test suite was reorganized into `accounts/tests/` and has 118 tests. It covers: email normalization, student email validation, account creation and duplicate prevention, the Google sign-in callback (the real flow with only the token exchange stubbed), role consistency, staff provisioning, the Super Admin bootstrap, registration, and access-control boundaries.
- The original 32 tests were carried over. Their sample data was updated where M2 validation now rejects it, for example student emails without a SAP ID, and duplicates now raise `ValidationError` before reaching the database. The removed admin email-change test was replaced by a test that email and role are fixed after creation.
- A mutation check switched off each protection in memory: the identity rules, role sync, manager validation, the registration gate, the sign-up guard and the hosted-domain check. In every case the relevant tests failed, and with nothing switched off none failed.

**Verified (2026-11-16)**

- All 118 tests passed on MySQL 8.0.44 (`--keepdb`).
- All 118 tests passed on SQLite.
- `manage.py check`: no issues.
- `manage.py makemigrations --check --dry-run`: no changes detected.
- `manage.py migrate --check`: all migrations applied.

**Follow-up: assignments scoped to the exact cohort (owner decision, 2026-11-16)**

- Owner decision: Batch Advisor assignments are scoped to the exact combination of batch, semester and section. Recorded in `DECISIONS.md` as DEC-205.
- `AdvisorAssignment` now requires a batch. Uniqueness changed from advisor + semester + section to advisor + batch + semester + section. Several advisors can still share a cohort, and one advisor can hold several cohorts.
- `visible_student_profiles()` and `can_access_cohort()` (renamed from `can_access_section()`) grant access only when batch, semester and section all match. The admin assignment forms and lists include the batch.
- New migration `accounts/0003_advisor_assignment_batch`. `0002` was already applied to the development and test databases, so it was not edited.
  - Its first step refuses to continue if any assignments exist, because a batch cannot be inferred safely. It does this before any schema change, since MySQL cannot roll back schema changes, and lists the assignments so they can be re-created with a batch.
  - The first version of this guard ran after the column was added, which would have left the documented recovery steps unworkable on both databases. It was moved before shipping.
  - The development database had no assignments, and `0003` was applied to it.
- Tests: 125 in total, up from 118.
  - New: exact-cohort scoping, including the same semester and section in another batch and every partial match; several cohorts per advisor; a shared cohort; batch required; duplicate cohort rejected; admin cohort assignment.
  - Two migration tests run against the real test database: the refusal leaves the schema and data unchanged, and the normal path produces the new constraint.
- A mutation check made the scope helpers ignore the batch. The 4 batch-specific tests failed, and with nothing changed none failed.

**Verified after the follow-up (2026-11-16)**

- All 125 tests passed on MySQL 8.0.44 (`--keepdb`). A second consecutive run also passed, confirming the test database is consistent after the migration tests.
- All 125 tests passed on SQLite.
- `manage.py check`: no issues.
- `makemigrations --check --dry-run`: no changes detected.
- `migrate --check`: all migrations applied.

**Final review of PR #3 (2026-11-16)**

- Decision references: the docstrings of `AdvisorAssignment`, the cohort scope helpers and migration `0003` now cite DEC-205. Only comments changed; `makemigrations --check` confirmed the migration's operations are unchanged.
- Session edge cases reviewed and covered by 11 new tests:
  - A user signed in through the real Google flow, whose session uses allauth's backend, loses access on the next request after deactivation. allauth's backend inherits Django's active-user check.
  - A student deactivated during registration cannot complete it, and no profile is created.
  - A reactivated student signs in again with the same Google identity.
- Two defects found and fixed. Both were confirmed by failing tests before the fix.
  - Two simultaneous registration submissions caused a server error. The one-profile-per-student constraint already prevented a duplicate profile, so no data was affected. The view now treats the constraint violation as "already registered".
  - The last active Super Admin could be deactivated in the admin. That would have left no one able to manage the portal, and `bootstrap_super_admin` refuses while any Super Admin account exists. The admin now refuses to deactivate the last active Super Admin. This is a safeguard, not a product change.
- Multiple Super Admins verified:
  - After bootstrap, an existing Super Admin can create further Super Admins in the admin. They get a staff email, no password and the admin flags, and are activated by their first Google sign-in.
  - Bootstrap still refuses once any Super Admin exists.
  - A Super Admin can be deactivated while another active one remains.
- Full diff reviewed for security, data integrity, migration safety and consistency with `DECISIONS.md`. No blocking code issues were found. The remaining blockers are external or approvals, listed in the PR.
- Migration note: reversing `0003` drops the batch column, losing the batch of every assignment. The reversal also fails if one advisor holds the same semester and section in two batches, because the old unique constraint cannot be restored. Do not reverse it once cohorts are in use.
- Verified: 136 of 136 tests passed on MySQL 8.0.44 (`--keepdb`) and on SQLite. `check`, `makemigrations --check` and `migrate --check` were clean.

**Owner approvals (2026-11-16)**

- django-allauth is approved as a dependency. This settles the library choice for O3. O3 remains open for the OAuth client setup and credential handling, which need a real Google Cloud client.
- Multiple Super Admins are approved, provided at least one remains active. Recorded as DEC-206. The implementation already enforces this: the admin refuses to deactivate the last active Super Admin.
- The owner authorized merging PR #3. UOL's organizational verification is not a precondition for merging.

**Not verified**

- Google sign-in with a real UOL account. No OAuth client is configured, and no external verification has been done. See `AUTHENTICATION.md` section 8.

**Open questions for the owner**

- O2: confirm the official staff email domain or domains. `uol.edu.pk` is assumed.
- O2: confirm that UOL uses Google Workspace for both domains, that UOL permits the app, and the actual `hd` claim values.
- ~~Advisor assignments are recorded per semester and section, without the batch.~~ Resolved: the owner confirmed that assignments are scoped to batch + semester + section (follow-up below).
- ~~Can more than one Super Admin exist?~~ Resolved: the owner approved multiple Super Admins, provided at least one remains active. Recorded as DEC-206.
- Email and role are fixed after an account is created. Confirm that the Super Admin should not change them, or define a procedure for email changes.
- Session length of 8 hours: confirm or change.
- MySQL warning W036: MySQL cannot enforce two conditional unique constraints on allauth's `EmailAddress` table. The portal's identity checks do not depend on that table.

---

## 2026-11-16 — Django foundation completed and verified

**Task 01 — Foundation review, admin, requirements and tests**

- Reviewed the existing foundation. The custom `accounts.User` model (email login, no username field, roles Student, Batch Advisor and Super Admin), its initial migration and `AUTH_USER_MODEL = "accounts.User"` were consistent with each other and with `DECISIONS.md`. CR/GR are not roles in the model, consistent with DEC-016.
- Registered the custom User model in the Django admin (`accounts/admin.py`). Because the model has no username field, the admin uses creation and change forms based on email. The list shows email, name, role, active, staff and date joined; filters cover role, active, staff and superuser; search covers email, first name and last name. Accounts can be created without a usable password.
- Added `requirements.txt` with the exact packages installed in the project environment: Django, mysqlclient and python-dotenv, plus their dependencies asgiref, sqlparse and tzdata.
- Added 19 initial tests for `PortalUserManager`, email-based user creation, superuser creation, role defaults and the User admin.

**Task 02 — Full lowercase email normalization**

- Rule: every email address is normalized to lowercase in full, with surrounding whitespace stripped, before account creation, validation and lookup. Example: `Ali.Khan@Student.UOL.edu.pk` becomes `ali.khan@student.uol.edu.pk`. Django's default lowercases only the domain.
- Implemented once, in `PortalUserManager.normalize_email()`. It applies to:
  - account creation through `create_user()` and `create_superuser()`;
  - model validation, because Django's `AbstractUser.clean()` calls the manager's `normalize_email()`;
  - the admin add and change forms, which normalize the email before the uniqueness check;
  - synchronous authentication lookups, through a `get_by_natural_key()` override;
  - asynchronous authentication lookups, through an `aget_by_natural_key()` override. A code review found that Django 5.2's async lookup does not call the synchronous method, so it needed its own override.
- `create_user()` now checks for an empty email after normalization, so an address made only of whitespace is rejected.
- Email format validation and uniqueness checks are unchanged. No model fields, roles, permissions or migrations changed.
- The rule is enforced in the application and does not depend on MySQL's case-insensitive collation.
- Tests: removed the one test that asserted the old domain-only behaviour and added 14, bringing the total to 32. They cover uppercase and mixed-case addresses through the manager, model validation, the admin add and change forms, and the sync and async lookups. A check that removed the async override confirmed that the async tests fail without it.

**Task 03 — MySQL test database**

- Django's tests need a separate test database, `test_uol_student_affairs`. The application user `uol_app` previously had privileges only on `uol_student_affairs`, so the test database could not be created.
- The owner, acting as MySQL administrator, granted `uol_app` these privileges on `test_uol_student_affairs` only: SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, ALTER, INDEX and REFERENCES. The database name in the grant is escaped (`test\_uol\_student\_affairs`) so that `_` is not treated as a wildcard.
- Verified with `SHOW GRANTS`: `uol_app` has no global privileges beyond `USAGE`, and its existing privileges on `uol_student_affairs` were left as they were.
- The test database exists with `utf8mb4` / `utf8mb4_0900_ai_ci`, the same as the development database.
- Tests are run with `manage.py test accounts --keepdb`, which reuses the test database. Do not use `--parallel`, which would need further databases that this grant does not cover.

**MySQL collation test correction**

- The first MySQL run passed 31 of 32 tests. `test_add_user_lowercases_mixed_case_email` failed because it used a database filter to assert that no row matched the mixed-case address. Under the case-insensitive collation `utf8mb4_0900_ai_ci`, that filter also matches the correctly stored lowercase row.
- Corrected the test to select the newly created user without filtering by email and to compare the stored email exactly in Python. No application code changed.

**Verified (2026-11-16)**

- Account tests on MySQL 8.0.44: 32 of 32 passed.
- Account tests on SQLite (in-memory, using a temporary settings file kept outside the repository): 32 of 32 passed.
- `manage.py check`: no issues.
- `manage.py makemigrations --check --dry-run`: no changes detected.
- `manage.py migrate --check`: all migrations applied to the development database.
- Committed as `99b1ba2` ("feat: establish Django foundation and account system") on branch `chore/django-foundation` and pushed successfully to `origin/chore/django-foundation`. The working tree was clean immediately after the push.
- Pull request #1 (`chore/django-foundation` into `main`) was reviewed, with no blocking findings, and merged on 2026-11-16 as merge commit `a1ed704`. The source branch was kept.

**Not done**

- No authentication pages or Google OAuth (O3), and no product features.

**Notes for later work**

- Future code that queries users by email directly, such as the Google OAuth callback, must normalize the email first or use `get_by_natural_key()`/`aget_by_natural_key()` (O2, O3).
- Consistency between the `role` field and `is_staff`/`is_superuser` is to be settled with the Super Admin bootstrap (O26).
- The manager does not validate email format. Model validation and the admin forms do.

---

## 2026-11-16 — Documentation reconciliation

**What was done**

- Reviewed `MASTER_PROJECT_BRIEF.md`, `PROJECT_CONTEXT.md` and `README.md` against the decisions made in later discussions.
- First reconciliation: recorded 17 decisions supplied by the owner and created `DECISIONS.md` and this log. Six older decisions were left needing confirmation and the open list was long, because the later discussions were not yet reflected.
- Second reconciliation: the owner supplied the full set of confirmed decisions and the actual state of local development. All four documents were revised together.

**Decisions recorded in the second reconciliation**

- Authentication and accounts: one shared Google login, no role selector, registration fields, immediate activation, Super Admin corrections, bootstrap of the initial Super Admin, BA account creation and assignments (DEC-010 to DEC-016 revised; DEC-200 to DEC-204).
- Academic structure and student records: managed entries, deactivation rules, manual semester updates, audited profile changes (DEC-020, DEC-021 revised; DEC-210 to DEC-212).
- Complaints: categories, statuses, mandatory notes, "Still not resolved", further information, cancellation requests, duplicate warning, routing and ownership, Super Admin powers, visibility (DEC-031 revised; DEC-220 to DEC-231).
- Collective issues: raising, support, privacy of responses, statuses, representative assignments (DEC-040 revised; DEC-240 to DEC-247).
- Student Voice: replaces Suggestions and Appreciation; privacy and answering rules (DEC-051 revised; DEC-250 to DEC-254).
- Meetings: requests, BA actions, calendar, visibility, oversight (DEC-060, DEC-061 revised; DEC-260 to DEC-263).
- Notifications, analytics and dashboards (DEC-070, DEC-090 revised; DEC-270, DEC-280 to DEC-284, DEC-083).
- Environment: project database and secrets handling (DEC-100 revised; DEC-290, DEC-291).

**Superseded**

- Email OTP, anonymous complaints, advisor approval after request, one CR per section, Suggestions and Appreciation, the rule on complaints about the Administrator or HOD, the three priority queues, the overdue indicator, and the requirement for further advisor research. See `DECISIONS.md`, section 3.

**Questions closed**

- Q1 to Q6 and most of O1 to O17. See `DECISIONS.md`, section 4.

**Still open**

- Technical implementation choices: O2, O3, O18 to O23, O25, O26.
- Workflow details needing a short answer from the owner: O27, O28, O29.

**Corrections to earlier documentation**

- The earlier documents stated that application implementation had not started. That was inaccurate: the Django foundation already existed locally. See the foundation entry below.
- The earlier documents presented MySQL 8.4 as the database target without stating that development runs on the existing MySQL 8.0.44 server. MySQL 8.4 is not installed and no upgrade is approved.

**Next**

- Confirm the commit and push status of the foundation work and record it here.
- Copy the committed documents to the Claude Project knowledge and share them with ChatGPT.
- Update `README.md`, whose objectives and stack list predate this reconciliation.

---

## Django foundation — created and tested locally

The date or dates of this work are not recorded here. Add them from the local history.

**What was done**

- Set up the development environment on Windows 11 with Python 3.13.15 and Django 5.2.19.
- Created the MySQL database `uol_student_affairs` with utf8mb4 on the existing MySQL Server 8.0.44.
- Configured an application database user with privileges limited to the project database.
- Created the Django project structure with `manage.py` and `config`.
- Created a custom `accounts.User` model.
- Generated and applied the initial accounts migration.
- Configured Django settings to load secrets from `.env` using python-dotenv.
- Added `.env.example` with placeholders.

**Verified**

- Django system check passed.
- Database connection and migrations verified.

**Not done**

- No business workflow or user-facing feature has been implemented.

**Preserved**

- The existing MySQL 8.0.44 installation and the databases `db_final_group_project_working` and `db_final_group_project` belonging to another academic project.

---

## 2026-11-15 — Master brief and independent review requested

**What was done**

- Wrote the initial `MASTER_PROJECT_BRIEF.md` as a consolidated introduction for all collaborators.
- Set up a Claude Project with `MASTER_PROJECT_BRIEF.md`, `PROJECT_CONTEXT.md` and `README.md`.
- Requested an independent strategic assessment of the product from Claude, with no code or file changes.

---

## On or before 2026-11-15 — Repository initialised

The exact date is in the Git history.

**What was done**

- Created the local project directory.
- Initialised the Git repository on `main` and configured the GitHub remote.
- Added `.gitignore`, `README.md` and `PROJECT_CONTEXT.md`.
- Pushed the initial documentation commit.
