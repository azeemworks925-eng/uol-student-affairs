# UOL Student Affairs — Decision Register

**Purpose:** The authoritative record of what has been decided, what has been replaced, and what is still open.
**Last reconciled:** 2026-11-30
**Canonical location:** This file in the GitHub repository. If any other document or copy disagrees with this file, this file wins.

## How to read this file

| Status | Meaning |
|---|---|
| CONFIRMED | Agreed by the project owner. Do not change without the owner's approval. |
| SUPERSEDED | An older decision that has been replaced. Kept for history only. |
| OUT OF SCOPE | Deliberately left outside V1 or outside current requirements. Do not reopen without the owner. |
| OPEN | Not decided. Do not assume an answer. |

Rules for every collaborator (human or AI):

- Only the project owner can approve a product decision.
- Never resolve an OPEN item by assumption.
- When a decision changes, mark the old entry SUPERSEDED, add or revise the new entry, and record the change in `DEVELOPMENT_LOG.md`.
- IDs are permanent labels. They are never reused or renumbered. IDs DEC-001 to DEC-120 date from the first reconciliation; IDs from DEC-200 were added in the second; IDs from DEC-300 record design decisions. "(revised)" marks an earlier entry whose wording was extended.

---

## 1. CONFIRMED decisions

### 1.1 Product and governance

| ID | Decision |
|---|---|
| DEC-001 | UOL Student Affairs is an independently developed academic project. It is not commissioned, approved or deployed by The University of Lahore, and must never be described as such. |
| DEC-002 | The initial target is the Software Engineering Department. |
| DEC-003 | The project owner makes all final product and architecture decisions. AI collaborators propose, challenge and explain; they do not approve. |
| DEC-004 | The GitHub repository is the canonical source of truth for project context. Copies used by Claude Desktop, Claude Code and ChatGPT must mirror the committed versions. |
| DEC-005 | No further stakeholder interviews or surveys are planned at this stage. |

### 1.2 Authentication and accounts

| ID | Decision |
|---|---|
| DEC-010 (revised) | Authentication is Google OAuth. All roles use one shared Google login page. |
| DEC-200 | There is no role selector. Django checks the authenticated Google identity against the user records in MySQL and directs the user to the correct dashboard. |
| DEC-011 (revised) | Student emails follow the exact format of an eight-digit SAP ID followed by `@student.uol.edu.pk`. The SAP ID is extracted from the verified student email. |
| DEC-201 | Student registration collects full name, batch, semester and section. Department defaults to Software Engineering. There is no Morning/Evening field. |
| DEC-012 (revised) | Students self-register after Google login and become active immediately. There is no individual Super Admin approval. |
| DEC-202 | Students cannot submit profile correction requests. The Super Admin can correct student information. |
| DEC-014 | The Super Admin is the Head of Batch Advisors and has department-wide oversight. |
| DEC-203 | The initial Super Admin account must be configured securely through a bootstrap process. |
| DEC-206 | Multiple Super Admin accounts are permitted. The bootstrap process creates only the first (DEC-203); further Super Admins are created by an existing Super Admin, using an official UOL staff email. At least one Super Admin must remain active at all times: the last active Super Admin cannot be deactivated. Confirmed by the owner on 2026-11-16. |
| DEC-013 (revised) | The Super Admin creates Batch Advisor (BA) accounts by entering the teacher's name and official UOL email, then assigning semesters and sections. There is no BA self-registration or application process. BAs use the same Google login page. |
| DEC-204 | A BA can have multiple sections and semesters. Sections can be split among BAs. Multiple BAs can be assigned to one section. Assignments can change. The existing BA structure must not be hardcoded. |
| DEC-015 (revised) | BA access is determined by explicit assignments. BAs see only their assigned sections. |
| DEC-205 | Every BA assignment is tied to one cohort: the exact batch + semester + section combination. A BA may hold multiple cohort assignments, and multiple BAs may share the same cohort. All access-control checks, now and in future modules, must match all three fields; a partial match (for example, the same semester and section in another batch) grants no access. Confirmed by the owner on 2026-11-16. |
| DEC-327 | Sign-in behaviour. (1) A session ends after 30 minutes without activity; every request extends it (`DJANGO_SESSION_COOKIE_AGE`, default 1800). (2) Someone whose session expired sees "Your session timed out. Please sign in again."; a normal sign-out shows "You have signed out." instead. A small marker cookie with the fixed value `1` and no personal data tells the two apart. (3) After signing in, the user returns to the page they were opening. Only same-site paths are accepted, and a page in another role's area goes Home. A new student still completes registration first. (4) Google's account chooser is always shown (`prompt=select_account`). (5) A refused sign-in shows the email used, a message for the reason, a "Try another account" button and a link to the landing page. (6) `DEMO_STAFF_EMAILS` lets exactly those addresses sign in as staff without a UOL domain or hosted-domain claim, only while `DEBUG` is True. The email must still be verified and the account must already exist; there is no self sign-up as staff. With `DEBUG` False the setting is ignored. (7) `seed_demo` makes the first listed email a Super Admin and the second a Batch Advisor of both demo cohorts. Confirmed by the owner on 2026-11-23. |
| DEC-016 (revised) | Every section has exactly one CR and one GR. GR means Girls Representative. They are existing student accounts with additional permissions, not separate account types or login systems. **Amended by DEC-351 (2026-12-01):** a GR must be a female student, enforced by the services for every new GR; a CR can be any student. A sitting GR whose gender is blank or Male is not ended automatically. |

### 1.3 Academic structure and student records

| ID | Decision |
|---|---|
| DEC-020 (revised) | Batches, semesters and sections are database-managed. The Super Admin can add, edit and deactivate academic structure entries. |
| DEC-210 | Deactivating an academic structure entry preserves its associated students and historical records. |
| DEC-021 (revised) | There is no automatic semester promotion. The Super Admin manually updates students' semester and section. |
| DEC-211 | Student profile changes are audited. |
| DEC-212 | Deactivating a student is a soft delete. It preserves historical records and revokes representative permissions. |

### 1.4 Complaints

| ID | Decision |
|---|---|
| DEC-030 | Complaints are identified and linked to student accounts. There are no anonymous complaints and no secret access codes. |
| DEC-031 (revised) | Each complaint receives a unique reference ID. Students have an authenticated "My Submissions" view with status history and advisor responses. |
| DEC-220 | The main categories initially include Academic, Non-academic, Personal/Wellbeing and Other. Categories and subcategories are dynamically managed by the Super Admin. |
| DEC-221 | Statuses are Received, Under Review, Resolved and Rejected. A rejection reason is mandatory and visible to the student. A resolution note is mandatory. |
| DEC-222 | After resolution, a student can indicate "Still not resolved", which returns the complaint to Under Review. |
| DEC-223 | Students can add further information without losing the original description or history. |
| DEC-224 | Students can request cancellation but cannot delete complaints. |
| DEC-225 | A duplicate complaint warning is allowed. Duplicate submissions are not blocked. |
| DEC-226 | There are no complaint priority levels, no three priority queues and no 15-day overdue indicator. |
| DEC-227 | Complaints are routed to BAs based on section assignments. All BAs assigned to a section can see its complaints, but one designated BA is the responsible owner of each individual complaint. |
| DEC-228 | The Super Admin can open, review, reassign, take over and respond to any complaint. |
| DEC-310 | A Super Admin manually designates the responsible owner of a complaint. Eligible owners are active Batch Advisors assigned to the complaint's exact batch + semester + section, or an active Super Admin taking it over. There is no automatic assignment. An unassigned complaint remains unassigned. Owner designation is for accountability; all advisors assigned to that exact cohort retain their existing visibility and action permissions. |
| DEC-229 | Students see only their own complaints. BAs see only complaints from their assigned sections. |
| DEC-230 | There is no special complaint-routing hierarchy for complaints against administrators or the Super Admin in V1. |

### 1.5 CR/GR collective issues

| ID | Decision |
|---|---|
| DEC-040 (revised) | CR/GR have a separate collective issue workflow. Either representative can independently raise a collective issue for their own section. |
| DEC-240 | CR and GR have identical permissions and responsibilities and retain normal student permissions. A student can hold only one representative assignment, for one section. |
| DEC-245 | BAs can assign and replace the CR and GR of their assigned sections. The Super Admin can also manage these assignments. **Amended by DEC-351 (2026-12-01):** Swap CR and GR is removed; a post changes only by replacement (or the DEC-323 departure rules), through the CR/GR picker page. |
| DEC-241 | A collective issue appears on the home page of students in that section. A student can support an issue once. Support cannot be withdrawn or changed. CR/GR can support their own issue. There are no student comments. |
| DEC-242 | Published issues cannot be edited or deleted by CR/GR in V1. |
| DEC-243 | The BA receives the issue and responds privately to the CR/GR. Other students cannot see the advisor's response. After the advisor responds, the issue disappears from student home pages. CR/GR retain the issue and the private response in their dashboard. The underlying record and support count are preserved. |
| DEC-244 | Statuses are Received, Under Review and Resolved. The BA can update the status and provide a short official response. A resolution note is mandatory and private to CR/GR. |
| DEC-246 | CR/GR cannot see individual complaints, private Student Voice submissions or other students' meeting details. |
| DEC-247 | The Super Admin has department-wide oversight of collective issues. |
| DEC-323 | How DEC-016's exactly one CR and one GR applies to cohorts (resolves O35 and O55). A cohort awaiting its first appointment may temporarily have no CR or GR. Both representatives are appointed together, which needs at least two eligible active students; until then the cohort is labelled "Awaiting representatives" and collective issues cannot be raised in it. Once both are appointed, the cohort can never have a vacant post while it remains eligible (its batch, semester and section active, with at least two active students): any representative's departure results in an atomic replacement, refusal of the underlying change, or closure. Closure is permitted only when a represented cohort falls below two active students; it is recorded, and the cohort returns to Awaiting representatives. Inactive cohorts remain historical (O45). Confirmed by the owner on 2026-11-18. |
| DEC-324 | Collective Issues V1 product rules (owner-approved 2026-11-18; resolves O27 for collective issues and O36–O50, O52–O54). All BAs assigned to the exact cohort can see and act on collective issues, with no designated owner; O27 remains open for Student Voice and meeting requests. The first official BA response or resolution note closes support and removes the issue from the student Home noticeboard; marking Under Review alone does not. Support then stops and its count freezes. Non-representative students see only the support state (Open for support / Support closed), not detailed status or private responses. Supporter identities are never exposed in the interface. Current CR and GR can see the cohort's complete issue and private-response history, including predecessor issues; former representatives lose representative-only access. Issue publication has no saved drafts: it requires a review step and explicit lock confirmation, then publishes immediately. There are no categories; duplicate warnings are non-blocking; references use CI-<year>-<5 digits>; no V1 raising limit applies. Super Admin oversight is read-only. In inactive cohorts, no new appointments, issues or support are allowed; records remain historically accessible and BAs may still mark under review, respond and resolve existing issues. Representative workflows are reached from Home and section issue pages, without a new phone destination. Resolved is final; there is no Rejected status or reopening. No moderation or withdrawal-from-view action exists in V1; this limitation and the risk of abusive or incorrect published content remaining visible are accepted. BA actions are separate: Mark Under Review; Send Official Response (status unchanged, repeatable until resolved); Resolve (mandatory note, which counts as a response). No role may edit or delete a published issue. The interface uses Girls Representative for GR, per DEC-016; no gender data is recorded or checked. Confirmed by the owner on 2026-11-18. |

### 1.6 Student Voice

| ID | Decision |
|---|---|
| DEC-050 | Student Voice has exactly three types: Ideas, Questions and Feedback. |
| DEC-250 | Student Voice replaces the previous Suggestions and Appreciation submission types. |
| DEC-251 | Submissions are typed text. There is no tracking ID. |
| DEC-252 | Ideas and Feedback are reviewed by the relevant BA. An individual response is not mandatory. |
| DEC-051 (revised) | A Question receives one official BA answer, visible beside the question. |
| DEC-052 | There is no chat or follow-up messaging. |
| DEC-253 | Submissions are private to the submitting student, the relevant BA and the Super Admin. Other students and CR/GR cannot see them. |
| DEC-254 | The Super Admin has oversight of all submissions. There is no dedicated Student Voice section on the Super Admin dashboard; it is handled through the relevant BA workflow. |
| DEC-326 | Student Voice workflow (resolves O27 for Student Voice, and O13). Every BA assigned to the student's exact cohort at submission (batch + semester + section) can see and act, with no designated owner. Statuses are Waiting, Reviewed (Ideas and Feedback) and Answered (Questions). An Idea or Feedback can have one optional written reply; like a Question's official answer, it cannot be changed once sent. An answer or reply notifies the student in-app; marking as reviewed does not. The Super Admin has a read-only list with filters, reached from the navigation; there is still no section on the dashboard (DEC-254). Confirmed by the owner on 2026-11-23. |

### 1.7 Meetings

| ID | Decision |
|---|---|
| DEC-060 (revised) | Students can request a meeting with their assigned BA, giving a reason and preferred availability. The BA can accept/confirm, suggest another time, or decline with a reason. |
| DEC-260 | A BA can also invite students. A BA can view and manage meetings involving assigned students, and can schedule, reschedule and cancel meetings. |
| DEC-061 (revised) | The BA calendar has month, week and day views. It is an internal portal calendar, not a Google Calendar integration. *Amended by DEC-328: a month view with a day list.* |
| DEC-261 | Students see only their own meetings: date, time, location and status. |
| DEC-262 | The Super Admin has department-wide meeting oversight. |
| DEC-263 | There is no chat in the meeting workflow. |
| DEC-328 | Meetings workflow (resolves O27 for meetings and O29; amends DEC-061 and DEC-308). **Routing:** a student requests a meeting with a reason (10 to 500 characters) and a preferred future date and time (Asia/Karachi). Every BA assigned to the student's exact cohort can act; the BA who confirms becomes the meeting's advisor. **Statuses:** Requested, Time suggested, Confirmed, Declined, Cancelled. **BA:** Confirm (date, start time, 15/30/45/60 minutes, location), Suggest another time (the same, with an optional note), or Decline (reason required), and can schedule a meeting directly with a student of an assigned cohort (created as Confirmed). **Student:** Accept (to Confirmed) or Decline (to Declined) a suggested time. **Cancel:** either side can cancel a Confirmed meeting with a reason. Rescheduling is a cancellation plus a new request. Declined and Cancelled are final. **Privacy:** a student sees only their own meetings, BAs only those of their exact assigned cohorts, the Super Admin all meetings read-only; CR/GR get no extra access. No chat or meeting messages. **Notifications:** in-app to the student when a BA confirms or schedules, suggests a time, declines or cancels. **Calendar (amends DEC-061, DEC-308):** a server-rendered month view with a day list replaces the month, week and day views. Confirmed meetings offer the prefilled "Add to Google Calendar" link, which now also carries the location; no Google API or new scopes, and the portal stays the source of truth. **Overlap:** a BA is warned, not blocked, before confirming or scheduling a time that overlaps another of their Confirmed meetings that day. **Implementation defaults:** a meeting that has started can no longer be cancelled, a suggested time that has passed can only be declined, and the private reason is left out of the Google Calendar link. *Week view restored by DEC-329.* |

### 1.8 Notifications

| ID | Decision |
|---|---|
| DEC-070 (revised) | Notifications are in-app only. There are no email notifications in V1. |
| DEC-270 | Notification events include: complaint status changes and advisor responses; official answers to Student Voice questions; meeting confirmation, rescheduling and cancellation; new CR/GR issues in the student's section; and (DEC-325) BA responses or resolution of a collective issue for its current CR and GR. Notifications link to the relevant record. |
| DEC-325 | Collective Issues notification (resolves O51). When a BA records an official response or resolves an issue, notify the cohort's current CR and GR in-app with a link to the issue. The notification is sent to the representatives current at the time of the BA action; a resolution creates one notification for that action, not a duplicate response notification. Confirmed by the owner on 2026-11-18. |
| DEC-311 | A student's complaint cancellation request is recorded only. It does not change status, cancel or delete the complaint, or trigger an approval/decline workflow. |

### 1.9 Analytics and dashboards

| ID | Decision |
|---|---|
| DEC-090 (revised) | Analytics must be useful, not decorative. Aggregate reporting must not expose individual student identities; no individual student names appear in aggregate charts. |
| DEC-280 | BAs see statistics for their assigned sections. The Super Admin sees department-wide statistics. |
| DEC-281 | Useful analytics include complaint categories and percentages, section-wise complaint distribution, and resolved versus unresolved complaints. |
| DEC-312 | No complaint event is given a response-required classification or a "Waiting for you" queue. Workspaces show factual statuses and recorded history only; they do not imply urgency through an unapproved queue. |
| DEC-313 | For complaint analytics, Resolved means status Resolved. Not resolved means Received + Under Review + Rejected. Rejected complaints must be separately identified and never described as awaiting action. |
| DEC-314 | All three Super Admin complaint analytics use one explicitly named academic-term reporting window, based on complaint submission date. The term name and exact start/end dates are displayed. Missing current-term configuration produces a setup state, not an implicit all-time report. |
| DEC-315 | Aggregate analytics suppress cohort-level breakdowns for cohorts with fewer than five active students. Complementary suppression must prevent hidden values being derived from displayed totals or other cells; when this cannot be guaranteed, suppress the affected total or aggregate. Analytics never expose individual student identities. *Amended by DEC-339: small-cohort suppression is removed.* |
| DEC-316 | Stage 4b reporting period (extends DEC-314). The Super Admin complaint analytics use the **current** academic term only. The window is the existing academic-term rule (`term_window()`, also `AcademicTerm.window()`): the term's start date at 00:00 Asia/Karachi, inclusive, to the day after its end date at 00:00 Asia/Karachi, exclusive. It is applied to each complaint's submission time (`created_at`). With no current term, the Overview shows a setup state and never falls back to all-time figures. There is no historical term selector or term comparison. Confirmed by the owner on 2026-11-18. |
| DEC-317 | Cohort universe and active students for complaint analytics (with DEC-205 and DEC-306). Cohorts are exact batch + semester + section combinations. The real cohorts are the union of the cohorts of existing advisor assignments, of existing student profiles, and of complaints submitted in the reporting window. Active students are counted when the analytics page is generated: active user accounts with the student role and a student profile in that exact cohort. A real cohort with zero complaints is shown differently from a cohort that does not exist. Confirmed by the owner on 2026-11-18. |
| DEC-318 | Presentation of suppressed analytics values (extends DEC-315). Primary suppression (fewer than five active students) and complementary suppression use the same neutral hidden-value presentation. A suppressed value is never exposed through the analytics interface: not in links or drill-downs, URLs or query parameters, tooltips, HTML attributes, hidden fields or embedded data, takeaways or any other text derived from the analytics. A visible cohort value may link to the Super Admin complaint list filtered to that cohort and the reporting term. Analytics never include student names, SAP IDs or complaint titles. The suppression algorithm and how complementary cells are chosen are engineering decisions, provided that no hidden value can be reconstructed from displayed values and that hidden values are never passed to templates. Confirmed by the owner on 2026-11-18. *Amended by DEC-339: there are no suppressed values any more.* |
| DEC-319 | Withheld analytics (extends DEC-315). All three analytics, the department totals and the takeaways are withheld when either (a) the department complaint total for the reporting window is zero and at least one real cohort requires suppression, or (b) complementary suppression cannot be achieved safely for a non-zero total. Both cases use the same withheld state: the reporting period and a neutral privacy explanation. Confirmed by the owner on 2026-11-18. *Amended by DEC-339: there is no withheld state any more.* |
| DEC-320 | Aggregate analytics privacy is separate from operational complaint access. DEC-315, DEC-318 and DEC-319 apply to the analytics output only. They do not restrict the Super Admin's authorised access to individual complaints (DEC-228), including the existing complaint-list cohort and term filters, so a Super Admin can still count records there, including for cohorts that the analytics suppress. This is a documented limitation of the analytics privacy guarantee; the analytics are not described as anonymous. Confirmed by the owner on 2026-11-18. *Amended by DEC-341: there is no suppression any more; the Overview analytics are Super Admin only, never name a student and show small classes as they are.* |
| DEC-321 | Analytics content and placement (with DEC-281, DEC-306 and DEC-313). The cohort distribution keeps the existing academic order (Semester 1 to 8), with no new database field for ordering. The category distribution lists every active category, including those with zero complaints in the reporting window, and lists an inactive category only when it has complaints in the window, labelled as inactive. Resolved versus not resolved follows DEC-313. The analytics stay on the existing Super Admin Overview: there is no separate dashboard, and Batch Advisor statistics (DEC-280) are not part of this stage. Confirmed by the owner on 2026-11-18. |
| DEC-322 | Residual privacy risks of the complaint analytics are documented, for example comparing figures across visits or after the current term or its dates change, and cohorts crossing the five-student threshold. Deterministic complement selection is not claimed to remove every inference risk. The analytics are not described as completely anonymous, and a privacy review is required before any pilot use. Confirmed by the owner on 2026-11-18. *Amended by DEC-341: the suppression-related risks no longer apply; the remaining risk is that small classes are shown as they are.* |
| DEC-282 | Student dashboard: (1) Your Actions: pending complaint updates, unanswered questions, meeting requests. (2) Section Updates: active CR/GR issues awaiting student support. (3) Quick Access: Submit Complaint, Student Voice and My Meetings. |
| DEC-283 | BA dashboard: compact overview, actionable complaint inbox, search and filters, complaint details, CR/GR issues, meeting calendar and useful section statistics. The section filter defaults to All Assigned Sections. |
| DEC-284 | Super Admin dashboard: overview, students, Batch Advisors, CR/GR management, configuration, calendar and department-wide oversight. |

### 1.10 V1 exclusions

| ID | Decision |
|---|---|
| DEC-080 | No attachments in V1. |
| DEC-081 | No public social feed in V1. |
| DEC-082 | No separate department-admin, Administrator or HOD portal in V1. |
| DEC-083 | No general university or department announcements in V1. |

Other exclusions are stated where they belong: anonymous complaints (DEC-030), priority levels, queues and overdue indicator (DEC-226), chat (DEC-052, DEC-263), email notifications (DEC-070), automatic promotion (DEC-021), Google Calendar integration (DEC-061), student comments on collective issues (DEC-241).

### 1.11 Technology and environment

| ID | Decision |
|---|---|
| DEC-100 (revised) | Stack: Python 3.13, Django 5.2 LTS, MySQL, Django Templates, HTML, CSS, vanilla JavaScript, Bootstrap 5.3, HTMX only where genuinely useful, Django testing framework and pytest, Git and GitHub. Development currently runs on the existing MySQL Server 8.0.44. MySQL 8.4 LTS remains a future evaluation and target question (O19); it is not installed, and upgrading the existing server is not approved. |
| DEC-101 | No React, Next.js, separate Node.js backend, microservices, Kubernetes, Redis or similar infrastructure without a justified proposal and owner approval. |
| DEC-102 | The existing MySQL Server 8.0.44 installation must be preserved. The other academic project's databases, `db_final_group_project_working` and `db_final_group_project`, must never be modified or deleted. |
| DEC-290 | The project uses its own database, `uol_student_affairs` (utf8mb4), with an application database user whose privileges are limited to that database. |
| DEC-103 | Secrets (passwords, API keys, OAuth client secrets, the Django secret key, `.env` contents) are never committed and never written into documentation. |
| DEC-291 | Django settings load secrets from `.env` using python-dotenv. `.env.example` contains placeholders only. |

### 1.12 Process and design

| ID | Decision |
|---|---|
| DEC-110 | Git workflow: `main` stays stable and tested, feature branches for substantial features, logical conventional commits, review before commit, no artificial commits. |
| DEC-111 | Development cycle: Understand → Research → Design → Discuss → Approve → Document → Implement → Test → Review. |
| DEC-120 | Design is a core product concern: mobile-first, responsive, consistent components, clear hierarchy, accessible, connected to UOL's visual identity. No generic dashboard templates, excessive gradients or unnecessary animation. |

### 1.13 Design system and key pages

Confirmed by the owner on 2026-11-16. Details in `docs/design/DESIGN_PLAN.md`, the written specification of Design D (the design-phase HTML prototypes were not kept in the repository).

| ID | Decision |
|---|---|
| DEC-300 | Design philosophy: "Confident type. Quiet colour. Meaningful information." Seven principles: type carries the hierarchy; say it before you show it; quiet colour, loud meaning; every case shows where it is; the cohort is the unit; staff get workspaces, not dashboards; private by default, calm in tone. *Amended by DEC-329.* |
| DEC-301 | The Forest palette (Forest Light and Forest Dark) is approved; its values and the four semantic status colours are fixed. Active navigation uses an ink indicator and font weight, not the Forest tint, so it is never confused with the Resolved badge. *Amended by DEC-333 (Polish v2).* |
| DEC-302 | Design D is the approved visual reference for production: the Student Dashboard (premium welcome), the Batch Advisor Complaints workspace (split pane with a focused case) and the Super Admin Overview (cohort map with a written briefing). *Amended by DEC-329.* |
| DEC-303 | Student Dashboard: the personal summary is calculated from the student's own records only, never generated by AI ("Nothing needs your attention today." for none; one update described directly; several led by the most important/recent with a count of the others) and never invents urgency. The DEC-282 "Your Actions" section is shown as "Your latest updates". A complaint journey card appears only for relevant new activity and stays while relevant, with seen and unseen updates distinguished. Collective section issues are not part of the personal summary. Support wording: "Support this issue", then "You support this", with "Support can't be withdrawn" shown before the action. Representatives are shown by name and role only. |
| DEC-304 | Student phone navigation has four destinations (Home, Complaints, Student Voice, Meetings) and no "More"; notifications and the account menu are in the header. |
| DEC-305 | Batch Advisor Complaints: Respond and Update status are separate actions, and sending a response never changes a complaint's status. "Other complaints from this student" is not shown in V1. |
| DEC-306 | The Super Admin Overview carries the three DEC-281 analytics with written takeaways; there is no separate Statistics destination for the Super Admin. Cohort map cells are exact batch + semester + section cohorts in academic order, and a section with zero complaints is shown differently from a section that does not exist. |
| DEC-307 | Laptop acceptance target: HP EliteBook 840 G8 (1920×1080 at 150% Windows scaling) in Opera at 100% zoom, a viewport of about 1280×590. Every page must also work at 360px wide. Both are checked throughout implementation. |
| DEC-308 | Meetings: an in-app calendar with month, week and day views, with visibility per DEC-246, DEC-260, DEC-261 and DEC-262. Confirmed meetings offer "Add to Google Calendar" as a prefilled event link (title, date, start and end time, description); no Google Calendar API, extra OAuth scopes or new sign-in flow. The portal remains the source of truth, and adding to Google Calendar never changes a meeting's status. This is a link, not the integration excluded by DEC-061. *Amended by DEC-328: a month view with a day list, and the link also carries the location.* |
| DEC-329 | New visual direction for the whole signed-in app, confirmed by the owner on 2026-11-23: a top bar (breadcrumb, quick search, + New, notifications bell, avatar menu); a collapsible sidebar for every role (a 64px icon rail, a drawer on phones); card dashboards with stat tiles and hand-drawn SVG charts for every role (no charts for students); a Gmail-style list then full-width detail; a list/cards toggle; a sticky detail panel; a week view for meetings; and one subtle motion system that switches off under reduced motion. Amends DEC-300 and DEC-302 (stat tiles, several charts, the fixed advisor rail) and the part of DEC-328 that removed the week view. Every permission, privacy and workflow rule is unchanged: staff still do not see a student's email on a case (P3-1), the responsible owner stays Super Admin only (DEC-310), students keep their history oldest first (P3-7), and the Overview keeps small-cohort suppression (DEC-315, DEC-318, DEC-319), so its activity card covers visible cohorts only and names no student. The Super Admin's meeting detail, month and week pages are read-only (DEC-262). *DEC-339: the Overview no longer suppresses.* |
| DEC-330 | Confirmed by the owner on 2026-11-24: all Super Admin people and structure management moves to portal pages: Students, Staff (Batch Advisors and Super Admins), Academic Structure with the DSA department tree, and Academic Terms. The Django admin remains only as an emergency fallback, reached from a small "Advanced: Django admin" link in the Super Admin's avatar menu. This amends the earlier decision that kept Academic Structure and Terms in the Django admin. Every page is a 404 for other roles, and every change goes through the existing services and rules: exact cohorts, audited profile changes, soft deactivation, the last active Super Admin, the staff email rule, and DEC-323/324. Deactivating a batch, semester or section makes its cohorts inactive and closes nothing (DEC-323, DEC-324), so it is not refused. The department tree and advisor pages show per-cohort counts as operational Super Admin figures under DEC-320; the Overview analytics keep their suppression (DEC-315, DEC-318, DEC-319). *Amended by DEC-336: the Django admin link is removed.* *DEC-339: the Overview no longer suppresses.* |
| DEC-331 | Confirmed by the owner on 2026-11-24: Section Issues V1 (Collective Issues CI-2, CI-3 and CI-4) is implemented per DEC-324 and DEC-325, in a Django app named `issues`. The Super Admin's read-only Collective Issues oversight page, cut earlier, is restored in the Oversight group with no action routes (DEC-247, DEC-324). Duplicate warnings use a hand-written edit distance (`dsa/edit_distance.py`) in two places: open issues in the same cohort when a CR or GR reviews a new issue, and the student's own open complaints on the New complaint form, where title similarity replaces the earlier same-category check. Both warnings stay non-blocking (DEC-225, DEC-324). Students keep their four phone tabs; the current CR and GR reach Section issues from Home and the sidebar drawer (DEC-304, DEC-324). |
| DEC-332 | Polish v2 (docs/POLISH_V2.md), approved by the owner on 2026-11-24, is the source of truth for the four polish sessions. Foundation (P1): **all Inter** — Newsreader is removed (files, `@font-face`, every use), resolving O30. |
| DEC-333 | One token layer in `static/css/app.css` (surfaces, text, lines, Forest brand, a fixed pastel palette, radii, soft shadows, an 8px spacing grid with a 24px card gap, motion tokens) and no colour value anywhere below it. One **status colour map** in `accounts/tones.py`, used through the `tone` template filter: complaints, Student Voice, section issues, meetings, accounts and representation map to the tones received (sky), review (amber), resolved (mint), rejected (rose) and neutral (sand); Voice types and categories have fixed pastels. Amends DEC-301: the active sidebar item is a Forest-tinted pill with a small accent bar (hover is a lighter neutral tint without the bar) and the unread badge is Forest. |
| DEC-334 | Cross-page motion uses the View Transitions API (`@view-transition { navigation: auto; }`), with no SPA: the top bar and sidebar stay still, the active nav pill slides between items and only the page content cross-fades. Browsers without support navigate normally; `prefers-reduced-motion` turns every animation off. |
| DEC-335 | Create-button rule (`accounts.navigation.create_control`): a role with exactly one create action gets a labelled button (Batch Advisor “+ Schedule meeting”, Super Admin “+ Add Batch Advisor”); two or more become the “+ New” menu (students: New complaint, Voice submission, Request meeting, plus Raise a section issue for the current CR or GR of an active cohort). |
| DEC-336 | The “Advanced: Django admin” link is removed from the Super Admin’s avatar menu. Amends DEC-330: the Django admin stays reachable by URL, for superusers only. |
| DEC-337 | No “Successfully signed in as …” message for any role on any page: it is silenced at the allauth account adapter. Every Django message is a toast (bottom-right, top on phones, about 4s, paused on hover). Sign-out shows “You’ve signed out” on the sign-in page. No user-facing message says “successfully” (tested). The breadcrumb is the only “back” on signed-in pages. |
| DEC-338 | Theme: a sun / moon toggle in the top bar (Light and Dark), remembered in the browser and applied before first paint; the first visit follows the device. This resolves O34 (no separate System option). Dark mode is a first pass; the setting `SHOW_THEME_TOGGLE` (default True) hides the toggle for the demo with one change. |
| DEC-339 | Polish v2 P2a (moved here from P4): small-cohort suppression is removed entirely. The Super Admin Overview shows every cohort with its real count; the suppression planner, the hidden and withheld states, the heatmap, the privacy legend, the suppression footer and their tests are gone. Students stay anonymous on the Overview (recent activity says “A student”), and every figure is still the current term only (DEC-316). Amends DEC-315, DEC-318 and DEC-319. |
| DEC-340 | Polish v2 P2a pages. Every home is a Tier 1 hero plus a 12-column bento; the Batch Advisor hero leads with “Next complaint” (`dsa/heap.py`) or “All caught up”, and the student hero actions replace the Quick access card. Every list (complaints, section issues, Student Voice, meetings, staff workspaces) has a Tier 2 banner, stat cards that work as filter tabs, status segmented tabs (with “Open” = Received + Under review), a filter bar with removable pills and “Reset · N”, a remembered List / Cards toggle and “3 | 4 per row”, and one empty-state component; students default to cards. A column (the student, the cohort) is hidden when every row shares it. Every detail page uses the section issue detail model: a status-tinted hero with the stepper, a toned timeline, and a sticky action card and details card with short labels; oversight roles get a “View only” pill. Page titles and breadcrumbs match the sidebar labels (the student “My submissions” page is “Complaints”). Each shared home stat has one function in `accounts/dashboards.py`. The Super Admin term filter keeps its exact dates as the term pill’s tooltip. |
| DEC-341 | Analytics privacy after DEC-339 (amends DEC-320 and DEC-322; owner decision recorded in DEC-339). The Overview analytics are shown to the Super Admin only. They never name a student: no names, SAP IDs or complaint titles, and recent activity says "A student". Small classes are shown as they are, with their real counts; nothing is suppressed, withheld or hidden. The figures are therefore not anonymous for a class of one or two students, which is accepted. Operational access is unchanged (DEC-228, DEC-320): a Super Admin can still open the complaint lists filtered by class and term. A privacy review is still required before any pilot use. No permission changes. |
| DEC-342 | Polish v2 P2b forms. New complaint, Raise a section issue, Student Voice submission, Request meeting and Schedule meeting use one pattern (`templates/layouts/form.html`): a Tier 2 banner, a centred card of about 720px and a sticky helper card. Live character counters replace helper sentences (amber at 90% of the limit, rose over it); a field is validated after it is first left, then live; text boxes grow; small choices are pills (Voice type, category when there are 6 or fewer, meeting length); the primary button is grey until the form is valid; Cancel is a ghost button and there are no back links; the issue form keeps Write → Review. Sent: the item's detail page, a toast and an empty success-moment slot for P3. Student Voice and Request meeting move from dialogs to their own pages (`/student/voice/new/?type=…`, `/student/meetings/request/`); older `?new=1` links redirect. The live duplicate check reuses `dsa/edit_distance.py` (0.6) through two GET endpoints that return an HTML fragment, scoped exactly like the existing warnings: the student's own open complaints, and the open issues of the CR's or GR's own class (with "Support it instead" while support is open). They change nothing; the issue endpoint is a 404 for anyone who may not raise an issue. |
| DEC-343 | Polish v2 P2b meetings calendar. Month is the default view (remembered with Week and List in the browser; without JavaScript the list is shown). Month: status-coloured chips, dashed while not agreed (Requested at the preferred time, Time suggested), Declined and Cancelled hidden by default behind status toggle pills with Reset, at most three chips then "+N more", today circled, a day popover, and on phones a compact grid with dots plus the month's agenda. Week: blocks sized by length, requests as 30-minute dashed blocks, today tinted with a live "now" line, overlaps side by side through the new `dsa.intervals.assign_lanes` (same sort-and-sweep as `find_overlaps`). Still Python's `calendar` module, no calendar library (owner decision). Amends DEC-328's "month counts Confirmed meetings". Google Calendar option A: confirmed meetings offer a prefilled "Add to Google Calendar" link and an `.ics` download through two GET views (`/meetings/<id>/google-calendar/`, `/meetings/<id>/calendar.ics`) loaded through `get_visible_meeting`: the meeting's student, the Batch Advisors of its class and the Super Admin; anyone else gets a 404, and the private reason is never included. No Calendar API. |
| DEC-344 | Polish v2 P2b People, CR/GR management and Configuration pages, on the P2a list model. Students: stat cards as filter tabs (counted within the other filters), filter bar with Reset, status tabs, cards with pastel avatars by default, the Add student dialog without gender and with a live email format check. Profile history (global and per student) is an old → new timeline. Staff: Batch Advisors \| Super Admins tabs, Google linked / Not linked pills and class pills. CR/GR management: filter pills (no selects, no Apply), class cards titled "DEMO-A · Semester 4" with CR and GR tiles, Replace CR / Replace GR, a history timeline and a dashed "+ Appoint" slot; Swap stays until P4. Academic Structure: three equal-height cards with count pills and icon actions, the department tree (`dsa/tree.py`) with count pills and its rule as a pill with a tooltip. Academic Terms: "Overview uses …" chip, term cards with Current pill and term-progress bar, Add term dialog. Complaint Categories: Add category dialog, colour dot, Active and count pills, ↑ / ↓ icons. Every permission and service is unchanged. |
| DEC-345 | Static cache-busting. With `DEBUG` off the portal uses `config.storage.HashedStaticFilesStorage`, Django's `ManifestStaticFilesStorage` without the rewriting of `sourceMappingURL` comments (the vendored Bootstrap files ship without their `.map` files), so `collectstatic` writes hashed names. In `DEBUG`, the `{% versioned %}` tag (`accounts/templatetags/assets.py`) adds the file's modification time (`app.css?v=…`) to the portal's own CSS and JavaScript. The CI settings keep plain storage because CI runs with `DEBUG` off and never runs `collectstatic`. |
| DEC-346 | Wording: every role sees "class" instead of "cohort" in all user-facing text (labels, headings, tooltips, toasts, empty states, filters, dialogs and messages). Models, fields, URLs, query parameters, variables, CSS classes and migrations keep their names; the only migration is a labels-only change to two representation end reasons (no SQL). A test seeds the demo data and opens every distinct page per role, failing if any shown text or read-out attribute says "cohort". Older entries in this register keep the word as written. |
| DEC-347 | Public home page (teacher feedback after the 26 Nov demo; confirmed by the owner on 2026-11-30). `/` for a signed-out visitor is one scrolling page: a sticky top nav (logo · How it works · Features · About · Sign in), hero, How it works, Features, Who it's for, Privacy, About, a short FAQ and a footer. "Sign in" opens the secondary sign-in page, which now uses the split-screen layout of POLISH_V2 "Auth family". This amends that section: the split screen moves from `/` to the sign-in page. Signed-in users are still redirected to their role's home, and a timed-out session still goes to the sign-in page (DEC-327). The page claims only what is built and permission-checked, and says it is an independent student project, not an official UOL system. |
| DEC-348 | Staff sign-in by university email (teacher feedback after the 26 Nov demo; approved by the owner on 2026-11-30; built in P4a on 2026-11-30, see DEC-350). Staff emails are `<name>@<code>.uol.edu.pk` (for example `rizwan.amin@se.uol.edu.pk`), where `<code>` must match an active Department row that the Super Admin manages in Configuration; department codes are never hard-coded. Seed: `se` = Software Engineering, active. Students stay on `@student.uol.edu.pk` (DEC-011). Staff are invite-only: a staff email signs in only if the Super Admin added it first (DEC-013); the first Super Admin is set up through a management command or `.env`. Personal Gmail is blocked outside `DEBUG`; `DEMO_STAFF_EMAILS` stays `DEBUG`-only (DEC-327). Display names: a suggested name is parsed from the email (split on `.` `_` `-`, digits removed, Title Case); priority is the name the admin typed, then the Google profile name, then the parsed name. Every user can edit their own display name, and each change is audited. Built: this replaces the staff-domain rule (`UOL_STAFF_EMAIL_DOMAINS` is removed; O2). |
| DEC-349 | Polish v2 P3a choices the spec left open (implementation decisions under DEC-347). **Doodle slots:** account inactive reuses `auth-wrong-account` (a refusal, the plane at the gate); the sign-out confirmation gets a new `auth-signed-out` slot; 400 reuses `error-404` and the CSRF 403 reuses `error-403`; every slot is sized and empty until P3b. **Timed out:** the sign-in page shows the compact card instead of the split screen, and keeps DEC-327's exact message. **Cancelled:** a cancelled Google sign-in shows the same "Sign-in didn't finish" card as a Google error; "Try again" stays a link to the sign-in page, and "Back to the home page" becomes "← Home". **Google button:** Google's colours are tokens (`--google-*`, `--g-*`, the only exception to themed colours); the label is set in Roboto where the device has it and Inter otherwise (no new font file); the refusal card keeps "Try another account" on the Google button. **Motion:** two loops are allowed and nothing else repeats: the public home's How it works (`--dur-loop`, 6s) and a doodle's idle motion (`--dur-idle`, 4s); both stop under reduced motion, where the plane rests at Resolved. The older "no infinite animation" test now enforces exactly that. **Errors:** `500.html` stands alone with inline styles copied from the token values; the 404 text is the same for a missing page and a hidden one. **Disclaimer:** one include (`includes/disclaimer.html`) on every public page, replacing the earlier footer wording. **Department head:** the public home's audience card reads "Department head" for the Super Admin, as the owner asked; signed-in pages keep "Super Admin". |
| DEC-350 | Polish v2 P4a choices the spec left open (implementation decisions under DEC-348; built on 2026-11-30). **Departments:** `academics.Department` has a unique code (2 to 10 lowercase letters or digits, fixed once created), a name and an active flag; nothing is deleted. The codes `student` (it would collide with `student.uol.edu.pk`), `www` and `mail` are always refused, and a reserved code never counts as a department even if such a row were forced in. Migration `academics` 0004 seeds `se` = Software Engineering, active; apart from that seed, the demo data and the tests, no department code appears in Python. **Deactivation guard:** a department can't be deactivated while it has active staff accounts (an active Batch Advisor or Super Admin whose email is at its domain); the page shows the count and refuses with a message, so a Super Admin can't lock themselves out. **Staff rule:** one function, `accounts.identity.department_for_email`, serves both `User.clean` and sign-in. Plain `@uol.edu.pk` is no longer a staff address, and `UOL_STAFF_EMAIL_DOMAINS` is removed. An invited account whose department is inactive is refused as `department_inactive`. An invited account whose email is no department email (an old `@uol.edu.pk` row), and every uninvited `@uol.edu.pk` or `@<code>.uol.edu.pk` email, get `staff_not_set_up` ("Your account isn't set up yet. Ask your department's Super Admin."). Both use the existing refusal card. **Hosted domain:** accepted when it is listed in `UOL_GOOGLE_ALLOWED_HOSTED_DOMAINS` or is an active department's own domain; when it is a deactivated department's own domain, the refusal is `department_inactive`. Nothing else is loosened. Which `hd` a real department account sends is unverified (AUTHENTICATION.md, section 8). **Bootstrap (O26):** `bootstrap_super_admin` stays the only way to create the first Super Admin, from the server shell after `migrate`. `--email` falls back to `UOL_FIRST_SUPER_ADMIN_EMAIL` in `.env`; `--full-name` is optional (the suggested name is used). The email must pass the staff rule, and a second run is refused once any Super Admin exists. No web path creates a Super Admin without one. **Names:** `User.name_source` is one of suggested, admin, google or self. A new staff name that is the suggestion (left empty, or typed exactly as suggested) is `suggested`; on the first Google sign-in a suggested name is replaced by Google's `name` claim if there is one, and later sign-ins never change a name. Edit name (`/account/name/`, in the avatar menu) is for every signed-in user and only ever changes their own account; there is no id in the URL. Every change goes through `services.set_account_name`: a registered student's goes in `StudentProfileChange` as before, any other account's in the new `AccountNameChange` (`changed_by` is empty for Google's name), shown as Name history on the staff page. **Live check:** the Add staff dialog asks `/super-admin/people/staff/check-email/` (Super Admin only, JSON, changes nothing) for the department name or the problem, and the suggested name; the name box is filled only while it is empty or still holds the last suggestion. P2b's Add student check turned out to be client-side only (a `pattern`), so this follows P2b's similar-items fetch instead. **Demo data:** the demo staff are `demo.admin@se.uol.edu.pk`, `demo.advisor@se.uol.edu.pk` and `demo.advisor2@se.uol.edu.pk`; `seed_demo` renames the old `@uol.edu.pk` rows only when they exist and have no Google link, and touches no other account. |
| DEC-351 | Polish v2 P4b choices (gender, the GR rule, Swap removal and the CR/GR picker; built on 2026-12-01). **Field:** `StudentProfile.gender` is Male or Female, blank only for students registered before P4b (migration `accounts` 0007). Registration asks it as a required Male | Female segmented control. A registered student with no gender is sent by `StudentRegistrationMiddleware` to a one-field Complete your profile page before any other student page; staff are never affected. **Who sees it:** the student (registration, Complete your profile, and read-only on their Edit name page), the Super Admin (People), and the Batch Advisors of the student's exact class (only through the CR/GR picker of that class: the GR picker lists female students and greys out "Gender not set"). It never appears on complaint, Student Voice, meeting or section issue pages. The spec named only the Super Admin and the advisors; the prompt added the student. **Add student:** no gender field, because Add student creates no profile; the student declares it at registration and the Super Admin can change it on Edit student (owner's choice, 2026-12-01). **Audit:** every set or change goes through `services.set_student_gender` into `StudentProfileChange` (field `gender`, stored as "Male" / "Female") and shows in Profile history. A gender can be changed but not cleared; on Edit student an empty value means unchanged. **GR rule (amends DEC-016):** `accounts.representation` refuses any new GR who isn't female (appoint, replace, and the replacement in a GR's deactivation or move); a CR can be anyone. Existing GRs are not ended: a sitting GR whose gender is blank or Male shows a soft "Check GR" pill on the CR/GR card, and replacing only the CR still works. A Super Admin can't change a sitting GR's gender to Male ("Replace the GR first.", like DEC-323). A student's own first answer on Complete your profile is always recorded, even a sitting GR's, so nobody is locked out; the pill then shows. **Swap removed (amends DEC-245):** the Swap form, view branch, button, `swap_representatives` and the `swap=` path are gone; `.../replace/swap/` is a 404. Stored history rows are kept unchanged, so a past swap still reads "CR and GR replaced". **Picker:** one page per post at `<cohort>/pick/<cr|gr>/` for the Batch Advisors of that class and the Super Admin, a 404 for everyone else and for other classes: "Appoint CR — DEMO-A · S4" or "Replace GR — ...", the current holder, a search using the People trie (`people.matching_students`, names and SAP IDs; instant with JavaScript through `?format=json`, a GET form without it), selectable student cards, a "Current → New" strip and Confirm, grey until a student is picked. Only active students of that exact class who hold no post anywhere are listed, so never the other post's holder (DEC-240). A class with no CR and no GR picks the CR, then the GR, and confirms both in one POST. Changes still POST to the existing appoint and replace URLs, so the services, locks and `expected_period` check are unchanged and a GET on them stays a 405. **Seed:** `seed_demo` gives every demo student a gender and never makes a sitting GR Male; such a gender is left unset (the local DEMO-A GR) for "Check GR". **Chosen in the session without the owner (the owner asked for the recommended option, to be listed here):** the student's own first answer is recorded even for a sitting GR; an empty gender on Edit student means unchanged; the GR rule also covers the replacement in a GR's deactivation or move; the student sees their gender read-only on Edit name; the picker has its own GET URL because the existing appoint URL must stay POST-only; the seed leaves a sitting GR's gender unset rather than setting it to Male. **Amended by DEC-352 (2026-12-01):** the seed now replaces a demo class's sitting GR who isn't female by a free female classmate before it sets the genders; it still never makes a sitting GR Male. |
| DEC-352 | Polish v2 P4c (owner and Claude review of the running site, 1 Dec; built on 2026-12-01). **Cards, approved:** the unlabelled thin bar on complaint and collective-issue cards is removed everywhere. A complaint card shows one line of plain grey text instead: "Waiting N days" while Received or Under review (from submission to today), "Resolved in N days" or "Rejected after N days" once closed (from submission to the latest status change to the current closing status). Days are calendar days in Asia/Karachi; 0 days reads "Waiting since today" / "Resolved the same day" / "Rejected the same day", 1 reads "1 day". No colours or thresholds (DEC-226 stands). A collective-issue card shows "4 of 7 classmates" and a bar filled to that share; the denominator is the active students of the issue's exact class, not counting the student who raised it (only if they are still an active member of it); counts only, never names. With 0 classmates, or more supporters than classmates (supporters who have since left), it shows only "N supporters" with no bar. The numerator is the existing support count, which can include the raiser's own support: counting classmates only would reveal whether the raiser supported (DEC-324). On cards the "N supporters" pill is dropped because the share line gives the count; list rows keep it. Complaint cards' details line is the reference and the category, plus "Owner: …" on Super Admin lists only when there is an owner (no "Unassigned"); list rows are unchanged. Detail pages already have the labelled stepper, so they are unchanged. Student Voice cards keep their bar (not in the P4c scope). **Filter bars:** a public-home doodle rule (`.sa-dd`, P3a) also matched every dropdown and set it to 264px; it is scoped to `svg.sa-dd`, so the controls pack left in one wrapping row. **CR/GR picker:** the card is as wide as the page, the cards no longer touch the strip, CR/GR Management (an advisor's Representatives) is highlighted and the top bar reads "CR/GR Management › Replace GR · DEMO-A · S4". A search only hides cards, so a chosen student it hides stays chosen; the strip shows "Hidden by search" and Confirm stays active. The empty search state says "Clear search", which keeps the selection (`?selected=` without JavaScript). **Names:** the greeting is just "Good morning" when the name only names a role or a placeholder ("Super Admin", "Demo Student", "Test Advisor"). **Search typeahead:** `?format=json` on the quick search answers with at most eight grouped suggestions (Go to, Students, Complaints, Student Voice) built only from `accounts.search.quick_search`, so the students come from the same trie and nothing is suggested that the results page would not show; a combobox with ↑ / ↓, Enter and Esc, 44px rows, and "See all results" keeping the query; an empty search is not sent. No recent searches are stored. **Role switcher:** not built; a user has one role, `AdvisorAssignment` accepts only Batch Advisors and the advisor pages require that role, so it would need permission changes. **Seed (amends DEC-351's seed clause):** a demo account whose name is only a role or a placeholder gets a realistic demo name through the audited rename (demo Super Admin "Prof. Tariq Mahmood", demo staff "Dr. Saima Akhtar" and "Mr. Imran Javed"); real names are kept. A demo class's sitting GR who isn't female is replaced by a free female classmate (the listed GR if free) before the genders are set; without one the GR is kept and her gender stays unset. Every Resolved or Rejected complaint of the demo batch gets its section's demo advisor as owner (before the first step for new data; a minute before the closing change for older data). Running the seed again changes nothing. **Chosen in the session without the owner (to approve):** the 0-day wording; the share line's rule for more supporters than classmates; dropping the supporters pill on cards; the owner shown only on Super Admin cards; the "Hidden by search" pill wording; renaming the DEMO_STAFF_EMAILS Super Admin's self-entered "Super Admin" name; the realistic demo names. |

---

## 2. OUT OF SCOPE by decision

| ID | Item |
|---|---|
| DEC-231 | How a complaint about a student's own Batch Advisor is handled. This edge case has deliberately been left outside current requirements and is not to be reopened. |
| DEC-230 | Special routing for complaints against administrators or the Super Admin (see 1.4). |

---

## 3. SUPERSEDED decisions

| ID | Old decision | Replaced by |
|---|---|---|
| SUP-01 | Students verify their UOL email using an OTP. | DEC-010 |
| SUP-02 | Withdrawn from this list. The original decision, that SAP ID is not used to assign a student's section automatically, still holds: section is declared at registration (DEC-201). What changed is that the SAP ID is now extracted from the email (DEC-011). | — |
| SUP-03 | Students can submit complaints anonymously, accessed by reference number and secret access code, not linked to student accounts. | DEC-030, DEC-031 |
| SUP-04 | Advisor accounts are approved by the Super Admin after an advisor requests one. | DEC-013 |
| SUP-05 | The Super Admin assigns sections to advisors. | DEC-013, DEC-204 (semesters and sections) |
| SUP-06 | The Super Admin role is not tied to a specific position. | DEC-014 |
| SUP-07 | One active CR per section, responsibilities undefined. | DEC-016, DEC-040, DEC-240 |
| SUP-08 | Attachments undecided. | DEC-080 |
| SUP-09 | Further advisor research is required before requirements are finalised. | DEC-005 |
| SUP-10 | The role name "Academic Advisor". | "Batch Advisor (BA)" |
| SUP-11 | FastAPI backend (from the earlier Student Voice Portal concept). | DEC-100 |
| SUP-12 | Suggestions and Appreciation are separate submission types, each with a simple status workflow. | DEC-250 |
| SUP-13 | Students declare their name, department, batch and section. | DEC-201 (full name, batch, semester and section; department defaults) |
| SUP-14 | Complaints concerning the Administrator or HOD are directed to the appropriate official university channel. | DEC-230 |
| SUP-15 | The advisor dashboard has three priority queues under "Needs Attention". | DEC-226, DEC-283 |
| SUP-16 | A 15-day overdue indicator (from the earlier Student Voice Portal concept). | DEC-226 |

---

## 4. Resolution of previously open items

Kept for traceability. These items appeared as NEEDS CONFIRMATION (Q) or OPEN (O) in the first reconciliation.

| Old ID | Question | Outcome |
|---|---|---|
| Q1 | Does Student Voice replace Suggestions and Appreciation? | Yes. DEC-250 |
| Q2 | What do students declare at registration? | DEC-201, DEC-011 |
| Q3 | Rule on complaints about the Administrator or HOD | Out of scope for V1. DEC-230 |
| Q4 | Multiple advisors per section | Yes. DEC-204, DEC-227 |
| Q5 | Three priority queues | Not included. DEC-226 |
| Q6 | 15-day overdue indicator | Not included. DEC-226 |
| O1 | Sign-in for BAs and the Super Admin; first Super Admin | DEC-010, DEC-200, DEC-013, DEC-203. The bootstrap mechanism (O26) is resolved by DEC-350. |
| O2 | Domain enforcement | Email-format enforcement built (DEC-348, DEC-350). Verification with real UOL accounts is still open; see section 5. |
| O3 | OAuth implementation | Library chosen: `django-allauth` is approved. The rest is still open (technical). See section 5. |
| O4 | How students change semester or section | DEC-021 |
| O5 | CR/GR lifecycle and the meaning of GR | DEC-016, DEC-240, DEC-245 |
| O6 | Collective issue visibility and support | DEC-241, DEC-243 |
| O7 | Student Voice visibility and answers | DEC-051, DEC-252, DEC-253, DEC-254 |
| O8 | The "did not solve" mechanism | DEC-222, DEC-223 |
| O9 | Complaint ownership with several advisors | DEC-227, DEC-228, DEC-310. Complaint owner designation is settled. Collective issues: DEC-324. Student Voice: DEC-326. Meetings: DEC-328. |
| O10 | Complaints about a student's own BA | Out of scope. DEC-231 |
| O11 | Calendar scope | DEC-061, DEC-261 |
| O12 | Complaint categories and statuses | DEC-220, DEC-221 |
| O13 | Statuses for collective issues and Student Voice | Collective issues: DEC-244. Student Voice: DEC-326. |
| O14 | Meeting rules | DEC-060, DEC-260, DEC-328. |
| O15 | Notification events | DEC-270 |
| O16 | Analytics | DEC-090, DEC-280, DEC-281, DEC-313 to DEC-322. Small-cohort privacy, classification and reporting window are settled. |
| O17 | Role and permission matrix | Settled at the product level by DEC-015, DEC-228, DEC-229, DEC-240, DEC-245, DEC-246, DEC-253, DEC-261 and DEC-262. |
| O24 | What the early prototype was | Not a blocker. A minor gap in the historical record only. |

---

## 5. OPEN items

Product workflows are settled by section 1. What remains falls into two groups.

### 5.1 Technical implementation choices

These do not change what the product does. They are resolved during design and implementation, with the owner's approval where a new dependency or risk is involved.

| ID | Open item |
|---|---|
| O2 | Technical verification and domain enforcement for students and staff. The email format and staff verification are built: students `@student.uol.edu.pk` (DEC-011), staff `<name>@<code>.uol.edu.pk` for an active department, invite-only (DEC-348, DEC-350). Still open: confirmation that real UOL accounts work with Google sign-in, including which `hd` a department account sends (AUTHENTICATION.md, section 8). |
| O3 | Google OAuth implementation beyond the approved library (`django-allauth`): OAuth client setup and secure handling of the client credentials. Real sign-in with UOL accounts is not yet configured or verified (see also O2). |
| O26 | Resolved by DEC-350: `manage.py bootstrap_super_admin`, run from the server shell after `migrate`, is the only way to create the first Super Admin; it is refused once any Super Admin exists. |
| O20 | Final Django app structure and database schema. |
| O18 | Final design system, official UOL brand assets and validated visual references. Partly settled by DEC-300 to DEC-302; official UOL brand assets remain open. |
| O30 | Resolved by DEC-332: Inter only.
| O34 | Resolved by DEC-338: Light and Dark, following the device on the first visit.
| O22 | Detailed threat model and security testing plan. |
| O21 | Deployment, hosting, backups and recovery. |
| O19 | Whether and how to move to MySQL 8.4 in future, without touching the existing 8.0.44 installation (DEC-102). |
| O23 | Project licence. |
| O25 | Resolved by DEC-315. |

### 5.2 Workflow details not covered by the confirmed decisions

These are gaps found while reconciling, not reopened decisions. Each needs a short answer from the owner before the related feature is built.

| ID | Open item |
|---|---|
| O27 | Complaint owner designation is resolved by DEC-310. Collective-issue routing is resolved by DEC-324: all BAs assigned to the exact cohort can see and act, with no designated owner. Student Voice routing is resolved by DEC-326 on the same rule. Meeting routing is resolved by DEC-328 on the same rule. |
| O28 | Resolved by DEC-311: cancellation requests are record-only, with no status change or approval/decline workflow. |
| O29 | Resolved by DEC-328: Requested, Time suggested, Confirmed, Declined, Cancelled. Either side can cancel a Confirmed meeting; rescheduling is a cancellation plus a new request. |
| O31 | Resolved by DEC-313. |
| O32 | Resolved by DEC-314. |
| O33 | Resolved by DEC-312: no response-required classification or "Waiting for you" queue is added. |
| O35 | Resolved by DEC-323: a represented, eligible cohort can never have a vacant CR or GR post; any departure results in an atomic replacement, refusal or the recorded closure case. |
| O36 | Resolved by DEC-324: first official response or resolution note closes support; Under Review alone does not. |
| O37 | Resolved by DEC-324: current CR/GR see all cohort issues and private responses, including predecessor issues; former representatives lose representative-only access. |
| O38 | Resolved by DEC-324: support stops after closure and the count freezes. |
| O39 | Resolved by DEC-324: non-representative students see only Open for support / Support closed. |
| O40 | Resolved by DEC-324: supporter identities are never exposed in the interface; counts only. |
| O41 | Resolved by DEC-324: no saved drafts; mandatory review and lock confirmation before immediate publication. |
| O42 | Resolved by DEC-324: no categories in V1. |
| O43 | Resolved by DEC-324: duplicate warning is non-blocking. |
| O44 | Resolved by DEC-324: Super Admin collective-issue oversight is read-only in V1. |
| O45 | Resolved by DEC-324: inactive cohorts accept no new appointments, issues or support; existing records remain historically accessible and BAs may still act on existing issues. |
| O46 | Resolved by DEC-324: representative workflows are reached from Home and section issue pages; no new phone destination. |
| O47 | Resolved by DEC-324: references use CI-<year>-<5 digits>. |
| O48 | Resolved by DEC-324: no issue-raising limit applies in V1. |
| O49 | Resolved by DEC-324: no Rejected status or reopening; Resolved is final. |
| O50 | Resolved by DEC-324: no moderation or withdrawal-from-view action in V1; the risk is accepted. |
| O51 | Resolved by DEC-325: notify current CR and GR when a BA sends an official response or resolves an issue. |
| O52 | Resolved by DEC-324: GR means Girls Representative per DEC-016; no gender data is recorded or checked. Superseded by DEC-351: `StudentProfile.gender` is now recorded and a GR must be female. |
| O53 | Resolved by DEC-324: BA actions are separate—Mark Under Review; Send Official Response (status unchanged, repeatable until resolved); Resolve (mandatory note, counts as a response). |
| O54 | Resolved by DEC-324: no role may edit or delete a published issue in V1. |
| O55 | Resolved by DEC-323: the "Awaiting representatives" exception before the first appointment, and recorded closure when a represented cohort falls below two active students, are approved. |
