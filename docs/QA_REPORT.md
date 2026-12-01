# QA audit report

**Date:** 2026-12-02 · **Build:** `main` at `b73b0dc` · **Scope:** report only, nothing fixed

## How it was checked

- A fresh server on port 8765 with `DEBUG` off (so the real 400 / 403 / 404 / 500 pages render),
  on a throwaway SQLite copy of the local data with `seed_demo` run. The local MySQL database was
  only read (one `dumpdata`), never written.
- Roles: Super Admin (Prof. Tariq Mahmood), Batch Advisor (Dr. Ayesha Rahman, both DEMO sections),
  Student (Ali Khan, no post), CR (Muhammad Azeem), GR (Fatima Noor), plus signed out. Two
  throwaway students were added to the copy to reach Registration and Complete your profile. A
  second advisor (Dr. Kamran Siddiqui, DEMO-B only) was used for the class-scoping check.
- Every page each role can reach was found by following links from its home: 1,636 URLs. One
  instance of each page and filter state was opened in headless Chrome, 534 in all, each at
  **1536×864 light** and **390×844 dark** (1,068 screenshots, reduced motion on). Pages that need a
  live Google sign-in (the refusal card) or a forced error (400 / 403 / 500) were rendered through
  scratch-only routes outside the repository.
- Automated on every screenshot: horizontal overflow, inner scroll areas (double scrollbars),
  WCAG text contrast, console errors and failed requests, broken images, leftover wording ("Collective
  Issues", "Representatives", "CR/GR Management", "None", "undefined", template tags), and tap
  targets under 32px on phones. Then a by-eye review of the homes, lists, details, forms, calendars,
  the picker, People, the public home, sign-in, every auth card and every error page.
- Permissions: every URL that returned 200 for one role was requested as every other role and
  signed out (6,186 requests).

## What passed

- **No permission leaks.** Each role's area answers 403 or 404 to the other roles. Signed-out
  visitors are sent to sign-in. No student opened another student's complaint, Student Voice item
  or meeting. The second advisor opened only DEMO-B items and got 404 on DEMO-A ones. The only
  cross-student 200s are section issues of the student's own class, which DEC-324 allows. A plain
  student gets 404 on the Section issues list and New issue (CR and GR only, DEC-331).
- **No broken links** among the 1,636 URLs, and **no server errors**.
- **No layout overflow** at either width, and **no double scrollbars**. The only sideways scroller
  is the status tab strip on phones, which is intended.
- **No JavaScript errors.** The only console errors are the missing favicon (below) and the
  expected status lines on the error pages themselves.
- **No leftover wording or broken images.** Every list checked has an empty state when it is
  empty.
- **Dark mode reads well.** Only one text pair fails contrast in dark mode (the meeting date
  tiles, below).

## Issues

No blockers were found. 2 major, 19 minor, sorted by severity.

| # | Severity | Page | Role | Viewport | What's wrong |
|---|---|---|---|---|---|
| 1 | major | Site-wide: list and home timestamps ("7d ago", "10 Nov 2026"), complaint references on Student Home, dropdown placeholders ("Choose a batch") | All | 1536 light | Muted text `rgb(107,122,115)` on the grey card surface `rgb(239,243,239)` is 4.0:1, under WCAG AA's 4.5:1 for small text. Found on 9+ pages (advisor home, every detail page, Student Home, Registration, Schedule meeting, staff detail). Dark mode passes. |
| 2 | major | Lists with filters (Complaints, Section issues, Student Voice, Meetings), meetings Month / Week, every detail page | All | 390 dark | Tap targets under the 44px phone rule (DEC-358): the "Reset filters" and "remove filter" pills and the meeting status legend pills are 26px tall, and the reference copy button is 28×28. Found on 14 pages. |
| 3 | minor | Meetings list (date tiles) | Batch Advisor, Super Admin | 1536 light | The month and weekday text on the coloured date tiles is 3.7 to 3.95:1. |
| 4 | minor | Meetings list (date tiles) | Batch Advisor, Super Admin | 390 dark | The same tile text is 4.25:1 on the dark green tile, the only dark-mode contrast failure found. |
| 5 | minor | Meetings Month and Week | All | 390 dark | The Month / Week / List switch wraps onto its own row, right-aligned, leaving an empty gap beside it on the left under Today and the arrows. |
| 6 | minor | Meetings Week | Student (also staff) | 390 dark | With no meetings, the full empty 08:00 to 17:30 grid shows and then "No meetings this week" below it. The day is also repeated ("Wed 2") under the day strip. |
| 7 | minor | Staff detail | Super Admin | 1536 light | The email in the side card breaks mid-word ("demo.advisor@se.uol.edu.p" / "k"), and the Coverage labels wrap ("Open / complaints", "Upcoming / meetings") because the label column is narrow. |
| 8 | minor | Registration (`/register/`) | Student (not yet registered) | Both | The card heading reads "Complete your profile", the same as the gender-only Complete your profile page. The browser tab says "Complete registration" and the button says "Complete registration". |
| 9 | minor | Sign-in page | Signed out | Both | "Welcome back" is shown to everyone, including first-time students. |
| 10 | minor | Sign-in page and public home | Signed out | Both | The one-line pitch differs: sign-in says "Complaints, questions and meetings with your Batch Advisor", the public home says "Complaints, questions, meetings and class issues with your Batch Advisor", and the feature cards say "your class's Batch Advisors". |
| 11 | minor | Sign-in page | Signed out | 1536 light | The right panel leaves a large empty band between the two lines of text and the building. |
| 12 | minor | Every page (first load) | All | Both | There is no favicon: the browser's request for `/favicon.ico` is a 404 and logs a console error. No template has a `<link rel="icon">`. |
| 13 | minor | 500 page | Signed out | 390 dark | The tree trunk is a light peach in dark mode, unlike the brown trunk on the 400 / 403 / 404 pages. The 500 page also has no "Source on GitHub" link in its footer (it stands alone by design, DEC-349). |
| 14 | minor | Super Admin pages opened by other roles | Student, CR, GR, Batch Advisor | Both | Responses are mixed: oversight pages (`/super-admin/`, Complaints, Voice, Meetings) answer 403 "No access", while People and Configuration pages answer 404 "Page not found". The 403 confirms that the page exists. Nothing leaks, but it is inconsistent. |
| 15 | minor | Section issue detail | Student (no post) | 390 dark | "Open for support" appears twice (hero and Support card), and the hero's "Locked" pill isn't explained to a student. |
| 16 | minor | Student Voice cards | Student, CR, GR | Both | The card says "Waiting 11 days" and, under it, "Sent 11 days ago": the same fact twice. |
| 17 | minor | Students list (cards) | Super Admin | 390 dark | A student who hasn't registered shows "Registered —" under a "Not registered" pill. |
| 18 | minor | Batch Advisor home, "Issues waiting" | Batch Advisor | 1536 light | Each issue shows a hand icon and a bare number (1, 3, 3) with no label. P4c removed unlabelled indicators from cards (DEC-352). |
| 19 | minor | Batch Advisor home | Batch Advisor | 1536 light | "Recent activity" stretches to the height of the right column, leaving about 300px of empty card under six rows. |
| 20 | minor | Quick search (top bar and results page) | All | Both | Known search gap 1: section issues can be found only by their exact reference. A title word ("projector") returns nothing for an advisor who can see that issue. |
| 21 | minor | Quick search (top bar and results page) | All | Both | Known search gap 2: meetings can't be searched at all. Neither the typeahead nor the results page has a Meetings group. |

## Notes for the fixes

- Issues 1, 3 and 4 are one token: the muted text colour on grey surfaces. Darkening it by one
  step should clear all three. That belongs in the CSS consolidation session.
- Issue 2 is mostly one component (`sa-pill` used as a link) plus the copy button.
- The automated contrast check skips text on gradient or image backgrounds (the home heroes and
  the campus panel). Those were checked by eye and read clearly in both themes.
- Not covered: the physical laptop in Opera, real Google sign-in, and screen-reader behaviour.
  The by-eye review used one screenshot per page and filter state. Filtered variants were checked
  by the automated checks only.
