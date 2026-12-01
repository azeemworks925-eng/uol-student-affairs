"""Polish v2 P4c (DEC-352): the card time line and share of class, the greeting fallback, the
picker's hidden selection, the search typeahead's permission scoping and the demo-data clean-up.
"""

from datetime import date, datetime, timedelta
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts import representation as rep
from accounts.models import AccountNameChange, CohortRepresentation, StudentProfile, User
from accounts.presentation import hello, is_placeholder_name
from accounts.representation import Cohort
from complaints import services as complaint_services
from complaints.models import OWNER_KINDS, Complaint, ComplaintEvent
from complaints.presentation import list_display, time_line
from complaints.tests.helpers import make_categories, submit
from issues import services as issue_services
from issues.permissions import visible_issues
from issues.presentation import add_display, class_sizes, support_share

from .helpers import make_academics, make_advisor, make_student, make_super_admin

FEMALE, MALE = StudentProfile.Gender.FEMALE, StudentProfile.Gender.MALE
Status = Complaint.Status


def local(year, month, day, hour=12):
    return timezone.make_aware(datetime(year, month, day, hour))


class P4cTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = make_academics()
        cls.here = (cls.a["batch"], cls.a["semester"], cls.a["section"])
        cls.there = (cls.a["batch"], cls.a["semester"], cls.a["other_section"])
        cls.cohort = Cohort(*(entry.pk for entry in cls.here))
        cls.admin = make_super_admin()
        cls.advisor = make_advisor(cohorts=[cls.here])
        cls.next_sap = iter(range(70130001, 70139999))

    def student(self, name, gender=FEMALE, where=None, active=True):
        user = make_student(f"{next(self.next_sap)}@student.uol.edu.pk", academics=self.a, cohort=where or self.here,
                            full_name=name, gender=gender)
        if not active:
            User.objects.filter(pk=user.pk).update(is_active=False)
        return user


# ---------------------------------------------------------------------------------------------
# 1a. The complaint card's time line
# ---------------------------------------------------------------------------------------------

class TimeLineTextTests(TestCase):
    submitted = local(2026, 11, 20, 9)

    def test_open_complaints_count_days_from_submission_to_today(self):
        for status in (Status.RECEIVED, Status.UNDER_REVIEW):
            with self.subTest(status=status):
                self.assertEqual(time_line(status, self.submitted, today=date(2026, 11, 20)), "Waiting since today")
                self.assertEqual(time_line(status, self.submitted, today=date(2026, 11, 21)), "Waiting 1 day")
                self.assertEqual(time_line(status, self.submitted, today=date(2026, 12, 1)), "Waiting 11 days")

    def test_resolved_counts_to_the_closing_change(self):
        self.assertEqual(time_line(Status.RESOLVED, self.submitted, local(2026, 11, 20, 17)), "Resolved the same day")
        self.assertEqual(time_line(Status.RESOLVED, self.submitted, local(2026, 11, 21, 8)), "Resolved in 1 day")
        self.assertEqual(time_line(Status.RESOLVED, self.submitted, local(2026, 11, 25)), "Resolved in 5 days")

    def test_rejected_counts_to_the_closing_change(self):
        self.assertEqual(time_line(Status.REJECTED, self.submitted, local(2026, 11, 20, 18)), "Rejected the same day")
        self.assertEqual(time_line(Status.REJECTED, self.submitted, local(2026, 11, 21)), "Rejected after 1 day")
        self.assertEqual(time_line(Status.REJECTED, self.submitted, local(2026, 11, 23)), "Rejected after 3 days")

    def test_days_are_calendar_days_in_the_portal_time_zone(self):
        # 23:30 one day and 00:30 the next are one calendar day apart in Asia/Karachi.
        late = local(2026, 11, 20, 23).replace(minute=30)
        self.assertEqual(time_line(Status.RESOLVED, late, late + timedelta(hours=1)), "Resolved in 1 day")

    def test_a_closed_complaint_without_a_closing_time_shows_nothing(self):
        self.assertEqual(time_line(Status.RESOLVED, self.submitted, None), "")

    def test_no_overdue_wording_or_tone(self):
        text = time_line(Status.RECEIVED, self.submitted, today=date(2027, 3, 1))
        self.assertEqual(text, "Waiting 101 days")


class TimeLineOnCardsTests(P4cTestCase):
    def setUp(self):
        self.categories = make_categories()
        self.owner = self.student("Ayesha Siddiqa")

    def test_closed_complaints_count_to_their_latest_closing_change(self):
        start = local(2026, 11, 1)
        with mock.patch("django.utils.timezone.now", return_value=start):
            complaint = submit(self.owner, self.categories["academic"])
        with mock.patch("django.utils.timezone.now", return_value=start + timedelta(days=2)):
            complaint_services.change_status(self.advisor, complaint, Status.RESOLVED, "Fixed.")
        with mock.patch("django.utils.timezone.now", return_value=start + timedelta(days=3)):
            complaint_services.mark_still_not_resolved(self.owner, complaint, "Not yet.")
        with mock.patch("django.utils.timezone.now", return_value=start + timedelta(days=6)):
            complaint_services.change_status(self.advisor, complaint, Status.REJECTED, "Out of scope.")
        [shown] = list_display([Complaint.objects.get(pk=complaint.pk)])
        self.assertEqual(shown.time_line, "Rejected after 6 days")

    def test_cards_show_the_time_line_and_no_progress_bar(self):
        submit(self.owner, self.categories["academic"], title="Projector in Room 204")
        self.client.force_login(self.owner)
        response = self.client.get(reverse("student_complaints"))
        self.assertContains(response, '<p class="sa-citem-note">Waiting since today</p>', html=True)
        self.assertNotContains(response, "sa-progress")

    def test_staff_cards_show_reference_and_category_and_the_owner_only_when_set(self):
        complaint = submit(self.owner, self.categories["academic"], title="Projector in Room 204")
        self.client.force_login(self.admin)
        cards = self.client.get(reverse("super_admin_complaints")).content.decode().split('<ul class="sa-cgrid"')[1].split("</ul>")[0]
        self.assertIn(f'<span class="sa-ref">{complaint.reference}</span> · Test Academic</p>', cards)
        self.assertNotIn("Unassigned", cards)
        self.assertNotIn("sa-progress", cards)
        complaint_services.assign_responsible(self.admin, complaint, self.advisor)
        cards = self.client.get(reverse("super_admin_complaints")).content.decode().split('<ul class="sa-cgrid"')[1].split("</ul>")[0]
        self.assertIn("Test Academic · Owner: Test Advisor", cards)


# ---------------------------------------------------------------------------------------------
# 1b. The collective-issue card's share of the class
# ---------------------------------------------------------------------------------------------

class ShareOfClassTests(P4cTestCase):
    def setUp(self):
        self.cr = self.student("Bilal Ahmad", MALE)
        self.gr = self.student("Sana Iqbal")
        rep.appoint_representatives(self.advisor, self.cohort, cr=self.cr, gr=self.gr)

    def publish(self):
        return issue_services.publish_issue(self.cr, title="Projector in Room 204 needs replacing",
                                            description="The projector has been too dim to read for two weeks now.")

    def shown(self, issue):
        [row] = add_display([visible_issues(self.advisor).get(pk=issue.pk)], share=True)
        return row

    def test_the_denominator_is_the_active_class_with_the_raiser(self):
        for name in ("One", "Two", "Three"):
            self.student(name)
        self.student("Left", active=False)  # inactive: not counted
        self.student("Elsewhere", where=self.there)  # another section: not counted
        issue = self.publish()
        # DEC-353: active in the class, the raiser included: CR, GR, One, Two, Three = 5.
        self.assertEqual(class_sizes([issue])[issue.pk], 5)
        issue_services.support_issue(self.gr, issue)
        self.assertEqual(self.shown(issue).share["label"], "1 of 5 in the class")
        self.assertEqual(self.shown(issue).share["fill"], "0.200")

    def test_a_raiser_who_left_is_no_longer_counted(self):
        issue = self.publish()
        self.assertEqual(class_sizes([issue])[issue.pk], 2)  # the CR (the raiser) and the GR
        User.objects.filter(pk=self.cr.pk).update(is_active=False)
        self.assertEqual(class_sizes([issue])[issue.pk], 1)

    def test_no_classmates_shows_only_the_supporter_count_with_no_bar(self):
        self.assertEqual(support_share(1, 0), {"label": "1 supporter", "fill": None})
        self.assertEqual(support_share(3, 0), {"label": "3 supporters", "fill": None})
        issue = self.publish()
        User.objects.filter(pk__in=(self.cr.pk, self.gr.pk)).update(is_active=False)
        self.assertEqual(self.shown(issue).share, {"label": "0 supporters", "fill": None})

    def test_more_supporters_than_classmates_shows_only_the_count(self):
        self.assertEqual(support_share(5, 4), {"label": "5 supporters", "fill": None})
        self.assertEqual(support_share(1, 1)["label"], "1 of 1 in the class")

    def test_the_card_shows_counts_only_and_no_status_bar(self):
        for name in ("One", "Two"):
            self.student(name)
        issue = self.publish()
        issue_services.support_issue(self.gr, issue)
        self.client.force_login(self.gr)
        response = self.client.get(reverse("student_section_issues"))
        cards = response.content.decode().split('<ul class="sa-cgrid"')[1].split("</ul>")[0]
        self.assertIn('<p class="sa-citem-note">1 of 4 in the class</p>', cards)
        self.assertIn('role="progressbar" aria-label="1 of 4 in the class" aria-valuemin="0" aria-valuemax="4" aria-valuenow="1"', cards)
        for name in ("Bilal Ahmad", "Sana Iqbal", "One", "Two"):
            if name != "Bilal Ahmad":  # the raiser's name is on the card, never a supporter's
                self.assertNotIn(name, cards)
        self.assertEqual(cards.count("sa-progress"), 1)


# ---------------------------------------------------------------------------------------------
# 4. The greeting falls back to plain "Good morning" for a role-like name
# ---------------------------------------------------------------------------------------------

class GreetingFallbackTests(TestCase):
    morning = local(2026, 12, 1, 9)

    def hello_for(self, name):
        return hello(User(full_name=name), self.morning)

    def test_a_real_name_is_greeted_by_first_name(self):
        self.assertEqual(self.hello_for("Prof. Tariq Mahmood"), "Good morning, Tariq")
        self.assertEqual(self.hello_for("Ayesha Siddiqa"), "Good morning, Ayesha")

    def test_role_like_or_placeholder_names_get_the_plain_greeting(self):
        for name in ("Super Admin", "super  admin", "Demo Super Admin", "Batch Advisor", "Demo Student",
                     "Student", "Test Advisor", "Demo Staff Admin", ""):
            with self.subTest(name=name):
                self.assertTrue(is_placeholder_name(name))
                self.assertEqual(self.hello_for(name), "Good morning")

    def test_names_that_only_start_like_a_role_are_real(self):
        for name in ("Adminah Khan", "Student Affairs Office Ali", "Superb Admiral"):
            with self.subTest(name=name):
                self.assertNotEqual(self.hello_for(name), "Good morning")

    def test_super_admin_home_uses_it(self):
        admin = make_super_admin("owner@se.uol.edu.pk")
        User.objects.filter(pk=admin.pk).update(full_name="Super Admin")
        self.client.force_login(admin)
        response = self.client.get(reverse("super_admin_home"))
        self.assertIn(response.context["hello"], ("Good morning", "Good afternoon", "Good evening"))
        self.assertNotContains(response, "Good morning, Super")


# ---------------------------------------------------------------------------------------------
# 3. The picker keeps a selection that a search hides
# ---------------------------------------------------------------------------------------------

class PickerHiddenSelectionTests(P4cTestCase):
    def setUp(self):
        self.cr, self.gr = self.student("Current Cr", MALE), self.student("Current Gr")
        rep.appoint_representatives(self.admin, self.cohort, cr=self.cr, gr=self.gr)
        self.ayesha = self.student("Ayesha Siddiqa")
        self.zainab = self.student("Zainab Ahmed")
        self.url = reverse("advisor_representatives_pick", args=[self.cohort.key, "gr"])
        self.client.force_login(self.advisor)

    def test_a_selection_hidden_by_the_search_stays_selected_and_says_so(self):
        page = self.client.get(self.url, {"q": "zain", "selected": self.ayesha.pk})
        self.assertEqual([c["student"].pk for c in page.context["choices"]], [self.zainab.pk])  # the matches
        self.assertTrue(page.context["hidden_selected"])
        html = page.content.decode()
        # Her card is still in the form, checked, only hidden; the strip names her and says why.
        card = html.split(f'data-id="{self.ayesha.pk}"')[1].split("</li>")[0]
        self.assertTrue(card.startswith(" hidden>"))
        self.assertIn("checked", card)
        self.assertIn(f"<b data-pick-new>{self.ayesha.full_name}</b>", html)
        self.assertIn('<span class="sa-pill sa-tone--amber" data-pick-hidden>Hidden by search</span>', html)
        self.assertNotIn("data-pick-empty", html)  # never "Choose a student" while one is chosen
        self.assertNotIn("disabled data-submit-label", html)  # Confirm stays available

    def test_a_visible_selection_shows_no_hidden_note(self):
        page = self.client.get(self.url, {"q": "ayes", "selected": self.ayesha.pk})
        self.assertFalse(page.context["hidden_selected"])
        self.assertContains(page, "data-pick-hidden hidden>Hidden by search")

    def test_clear_search_keeps_the_selection(self):
        page = self.client.get(self.url, {"q": "nobody", "selected": self.ayesha.pk})
        self.assertContains(page, "Clear search")
        self.assertNotContains(page, "Reset filters")
        clear = page.context["clear_url"]
        self.assertEqual(clear, f"{self.url}?selected={self.ayesha.pk}")
        cleared = self.client.get(clear)
        self.assertEqual(cleared.context["selected"]["student"].pk, self.ayesha.pk)
        self.assertFalse(cleared.context["hidden_selected"])

    def test_an_ineligible_selected_id_is_ignored(self):
        boy = self.student("Free Boy", MALE)
        elsewhere = self.student("Elsewhere", where=self.there)
        for pk in (boy.pk, elsewhere.pk, self.cr.pk, "x"):
            with self.subTest(pk=pk):
                page = self.client.get(self.url, {"selected": pk})
                self.assertIsNone(page.context["selected"])
                self.assertContains(page, "data-pick-empty")

    def test_the_picker_highlights_its_nav_item_and_titles_the_top_bar(self):
        page = self.client.get(self.url)
        self.assertEqual(page.context["sa_nav_current"]["label"], "CR/GR")  # was "Representatives" (DEC-353)
        self.assertContains(page, "<li>Replace GR · A · S4</li>", html=True)
        self.client.force_login(self.admin)
        page = self.client.get(reverse("super_admin_representatives_pick", args=[self.cohort.key, "gr"]))
        self.assertEqual(page.context["sa_nav_current"]["label"], "CR/GR")  # was "CR/GR Management" (DEC-353)


# ---------------------------------------------------------------------------------------------
# 6. The search typeahead suggests only what the user may see
# ---------------------------------------------------------------------------------------------

class TypeaheadScopingTests(P4cTestCase):
    def setUp(self):
        self.categories = make_categories()
        self.mine = self.student("Ali Khan", MALE)
        self.classmate = self.student("Alina Raza")
        self.elsewhere = self.student("Alishba Noor", where=self.there)
        self.mine_complaint = submit(self.mine, self.categories["academic"], title="Projector in Room 204 is dim")
        self.their_complaint = submit(self.classmate, self.categories["academic"], title="Projector in the lab is broken")
        self.far_complaint = submit(self.elsewhere, self.categories["academic"], title="Projector in Block C")

    def suggest(self, user, query):
        self.client.force_login(user)
        response = self.client.get(reverse("quick_search"), {"q": query, "format": "json"})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def labels(self, data, group):
        return [item["label"] for g in data["groups"] if g["label"] == group for item in g["items"]]

    def everything(self, data):
        return " ".join(f'{item["label"]} {item["meta"]} {item["url"]}' for g in data["groups"] for item in g["items"])

    def test_a_student_gets_only_their_own_records_and_never_people(self):
        data = self.suggest(self.mine, "projector")
        self.assertEqual(self.labels(data, "Complaints"), ["Projector in Room 204 is dim"])
        self.assertEqual(self.labels(data, "Students"), [])
        text = self.everything(data)
        for other in (self.their_complaint, self.far_complaint):
            self.assertNotIn(other.reference, text)
        self.assertNotIn("Alina", text)

    def test_a_student_cannot_jump_to_another_students_reference(self):
        data = self.suggest(self.mine, self.their_complaint.reference)
        self.assertNotIn(self.their_complaint.reference, self.everything(data))
        data = self.suggest(self.mine, self.mine_complaint.reference)
        self.assertEqual(data["groups"][0]["label"], "Go to")
        self.assertEqual(data["groups"][0]["items"][0]["url"],
                         reverse("student_complaint_detail", args=[self.mine_complaint.reference]))

    def test_an_advisor_gets_only_students_of_assigned_classes(self):
        data = self.suggest(self.advisor, "ali")
        self.assertEqual(sorted(self.labels(data, "Students")), ["Ali Khan", "Alina Raza"])  # the trie
        text = self.everything(data)
        self.assertNotIn("Alishba", text)
        self.assertNotIn(self.far_complaint.reference, text)
        far = self.suggest(self.advisor, self.far_complaint.reference)
        self.assertNotIn(self.far_complaint.reference, self.everything(far))

    def test_an_unassigned_advisor_gets_nothing(self):
        lonely = make_advisor("lonely@se.uol.edu.pk")
        self.assertEqual(self.suggest(lonely, "ali")["groups"], [])
        self.assertEqual(self.suggest(lonely, self.mine_complaint.reference)["groups"], [])

    def test_the_super_admin_sees_every_class(self):
        data = self.suggest(self.admin, "ali")
        self.assertEqual(sorted(self.labels(data, "Students")), ["Ali Khan", "Alina Raza", "Alishba Noor"])

    def test_at_most_eight_suggestions_and_see_all_keeps_the_query(self):
        for number in range(12):
            submit(self.mine, self.categories["academic"], title=f"Projector problem number {number}")
        data = self.suggest(self.admin, "projector")
        self.assertEqual(sum(len(g["items"]) for g in data["groups"]), 8)
        self.assertEqual(data["all_url"], reverse("quick_search") + "?q=projector")

    def test_an_empty_query_suggests_nothing(self):
        self.assertEqual(self.suggest(self.admin, "   "), {"query": "", "groups": [], "all_url": ""})

    def test_signed_out_gets_no_suggestions(self):
        response = self.client.get(reverse("quick_search"), {"q": "ali", "format": "json"})
        self.assertEqual(response.status_code, 302)

    def test_the_top_bar_is_a_combobox(self):
        self.client.force_login(self.admin)
        html = self.client.get(reverse("super_admin_home")).content.decode()
        self.assertIn('role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="sa-suggest"', html)
        self.assertIn('id="sa-suggest" role="listbox"', html)


# ---------------------------------------------------------------------------------------------
# 6. Demo data clean-up
# ---------------------------------------------------------------------------------------------

@override_settings(DEBUG=True, DEMO_STAFF_EMAILS=[])
class SeedCleanUpTests(TestCase):
    def seed(self):
        out = StringIO()
        call_command("seed_demo", stdout=out)
        return out.getvalue()

    def test_fresh_seed_closed_complaints_have_owners_and_names_are_real(self):
        self.seed()
        closed = Complaint.objects.filter(status__in=(Status.RESOLVED, Status.REJECTED))
        self.assertTrue(closed.exists())
        self.assertFalse(closed.filter(responsible__isnull=True).exists())
        for user in User.objects.all():
            with self.subTest(email=user.email):
                self.assertFalse(is_placeholder_name(user.full_name))
        for period in CohortRepresentation.objects.current():
            self.assertEqual(period.gr.student_profile.gender, FEMALE)
        # DEC-353 (replaces "the owner is set before the complaint closes"): the owner is the
        # advisor who closed it, and the history records how they became the owner.
        for complaint in closed:
            closing = (complaint.events.filter(kind=ComplaintEvent.Kind.STATUS_CHANGED, to_status=complaint.status)
                       .latest("created_at", "pk"))
            self.assertEqual(complaint.responsible_id, closing.actor_id)
            self.assertTrue(complaint.events.filter(kind__in=OWNER_KINDS, responsible=closing.actor).exists())

    def test_older_demo_data_is_cleaned_up_once(self):
        self.seed()
        admin = User.objects.get(email="demo.admin@se.uol.edu.pk")
        ali = User.objects.get(email="12345678@student.uol.edu.pk")
        cohort = Cohort.of(ali.student_profile)
        # The local database's state: placeholder names, Ali as the GR with no gender, no owners.
        period = rep.current_period(cohort)
        StudentProfile.objects.filter(user=ali).update(gender=FEMALE)
        rep.replace_representatives(admin, cohort, expected_period=period.pk, cr=period.gr, gr=ali)
        StudentProfile.objects.filter(user=ali).update(gender="")
        User.objects.filter(pk=ali.pk).update(full_name="Demo Student")
        User.objects.filter(pk=admin.pk).update(full_name="Demo Super Admin")
        # A closed complaint; since DEC-353 the advisor who closes it becomes its owner.
        unowned = submit(ali, Complaint.objects.first().category, title="Closed without an owner")
        complaint_services.change_status(User.objects.get(email="demo.advisor@se.uol.edu.pk"), unowned,
                                         Status.RESOLVED, "Done.")

        output = self.seed()
        self.assertIn("GR of DEMO-A replaced by", output)
        period = rep.current_period(cohort)
        self.assertNotEqual(period.gr_id, ali.pk)
        self.assertEqual(period.gr.student_profile.gender, FEMALE)
        ali.refresh_from_db()
        self.assertEqual((ali.full_name, ali.student_profile.gender), ("Ali Khan", MALE))
        self.assertEqual(User.objects.get(pk=admin.pk).full_name, "Prof. Tariq Mahmood")
        # Audited like any rename (DEC-211, DEC-348).
        self.assertTrue(ali.student_profile.changes.filter(field_name="full_name", old_value="Demo Student",
                                                           new_value="Ali Khan").exists())
        self.assertTrue(AccountNameChange.objects.filter(user=admin, old_value="Demo Super Admin").exists())
        self.assertEqual(Complaint.objects.get(pk=unowned.pk).responsible.email, "demo.advisor@se.uol.edu.pk")
        self.assertFalse(Complaint.objects.filter(status__in=(Status.RESOLVED, Status.REJECTED),
                                                  responsible__isnull=True).exists())
        self.assertTrue(Complaint.objects.filter(status=Status.RECEIVED, responsible__isnull=True).exists())
        self.assertIn("nothing to create", self.seed())

    def test_without_a_free_female_student_the_gr_is_kept(self):
        self.seed()
        admin = User.objects.get(email="demo.admin@se.uol.edu.pk")
        ali = User.objects.get(email="12345678@student.uol.edu.pk")
        cohort = Cohort.of(ali.student_profile)
        period = rep.current_period(cohort)
        StudentProfile.objects.filter(user=ali).update(gender=FEMALE)
        period = rep.replace_representatives(admin, cohort, expected_period=period.pk, cr=period.gr, gr=ali)
        StudentProfile.objects.filter(user=ali).update(gender="")
        # Every other female student of DEMO-A who holds no post leaves (deactivated directly, as setup).
        others = StudentProfile.objects.filter(batch_id=cohort.batch_id, semester_id=cohort.semester_id,
                                               section_id=cohort.section_id, gender=FEMALE).exclude(user_id=period.cr_id)
        User.objects.filter(pk__in=others.values("user_id")).update(is_active=False)
        output = self.seed()
        self.assertIn("GR of DEMO-A kept: no free female student in the class", output)
        self.assertEqual(rep.current_period(cohort).gr_id, ali.pk)
        self.assertEqual(StudentProfile.objects.get(user=ali).gender, "")  # never made Male while the GR

    def test_a_real_name_is_never_replaced(self):
        self.seed()
        ali = User.objects.get(email="12345678@student.uol.edu.pk")
        User.objects.filter(pk=ali.pk).update(full_name="Ali Raza Khan")
        self.seed()
        self.assertEqual(User.objects.get(pk=ali.pk).full_name, "Ali Raza Khan")
