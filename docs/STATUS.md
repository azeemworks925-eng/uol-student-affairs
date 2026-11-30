# Project status

**As of:** 2026-11-30 · **Course demo:** held on 2026-11-26 · **Now:** building toward the final submission

An independent BS Software Engineering student project. It is not an official University of
Lahore system. For the full history, see [`DEVELOPMENT_LOG.md`](DEVELOPMENT_LOG.md); for every
decision, see [`decisions/DECISIONS.md`](decisions/DECISIONS.md).

## What is built

Every V1 module is merged into `main`:

| Module | App | What it covers |
|---|---|---|
| Sign-in and accounts | `accounts` | Google sign-in for every role, student self-registration, a 30-minute idle timeout, role home pages, and CR/GR assignment |
| Super Admin management | `accounts`, `academics` | Portal pages for Students, Staff, Academic Structure (the DSA department tree) and Academic Terms. The Django admin is kept only as a fallback. |
| Complaints | `complaints` | Submission, workflow and history; the Batch Advisor and Super Admin workspaces; categories; owner assignment; DSA sorting, search, "Go to reference", "Next complaint" and duplicate warnings |
| Analytics | `complaints` | Super Admin Overview for the current term; every cohort is shown with its real count (suppression removed, DEC-339) |
| Notifications | `notifications` | In-app notifications and the bell |
| Student Voice | `voice` | Ideas, Questions and Feedback, with advisor answers and replies |
| Meetings | `meetings` | Requests, confirm / suggest / decline / cancel, month and week views, and overlap warnings |
| Section issues | `issues` | CR/GR-raised collective issues, anonymous support counts, advisor review / respond / resolve, and Super Admin oversight |
| DSA | `dsa` | Seven hand-written structures and algorithms, each used in a feature (see [`../dsa/README.md`](../dsa/README.md)) |

## Polish v2 (docs/POLISH_V2.md)

| Session | Scope | State |
|---|---|---|
| P1 Foundation | Tokens and dark mode first pass, all Inter, status colour map, shell, motion system, shared components, toasts, theme toggle, `/dev/ui/` gallery (DEBUG only) | Done (DEC-332 to DEC-338) |
| P2a Pages | Homes for all four roles (Tier 1 hero + bento), every list page, every detail page, page naming, Overview heatmap and small-cohort suppression removed | Done (DEC-339, DEC-340) |
| P2b Pages | Forms, meetings calendar, People, CR/GR management and Configuration pages | Next |
| P3 Doodles + auth | Doodle set into the slots P1 left, auth page family | Not started |
| P4 Logic | Global search typeahead, role switcher (if safe), gender field, CR/GR picker, demo-data cleanup (suppression removal moved to P2a) | Not started |

Notes for P2b from the P2a visual check: the phone drawer still needs Bootstrap's JavaScript;
on phones the status tabs scroll sideways when they do not fit, which is intended.

## Last verified commit

`a62a358` on `feat/polish-v2-pages-a` (the last code commit of P2a; later commits change docs
only). The full suite of 1175 tests was run on it:

- locally on MySQL 8.0: 1175 passed, 0 skipped;
- with the CI SQLite settings: 1140 passed, 35 skipped (the MySQL row-lock concurrency tests).

GitHub Actions runs the SQLite suite again on the pull request.

## Known limitations

- **Real UOL staff sign-in is not yet tested.** All sign-in tests use simulated Google
  responses. Sign-in with real `@uol.edu.pk` and `@student.uol.edu.pk` Google Workspace
  accounts, including the hosted-domain (`hd`) claim, still has to be verified
  ([`technical/AUTHENTICATION.md`](technical/AUTHENTICATION.md), section 8). For the laptop
  demo, `DEMO_STAFF_EMAILS` (`DEBUG` only) stands in for staff accounts.
- **The Overview shows small cohorts.** Small-cohort suppression was removed (DEC-339), so a
  cohort with one or two students shows its real complaint count. Students are never named on
  the Overview, but the figures are not anonymous (DEC-322).
- **`static/css/app.css` is still about 155 KB.** P2a deleted the rules nothing references, but
  the file still stacks three layers (original, redesign, Polish v2). Consolidating it into one
  layer is known debt for a separate, later task.
- **No production deployment yet.** The portal runs only on a local laptop. Production
  static-file serving, HTTPS settings, hosting and backups are not configured, and a privacy
  review is required before any pilot use (DEC-322).
- **CI does not cover MySQL-only behaviour.** The row-lock concurrency tests run only
  locally on MySQL.
