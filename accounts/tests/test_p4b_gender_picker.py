"""Polish v2 P4b (DEC-351): the gender field, the GR rule, Swap CR and GR removed, and the
CR/GR picker page.

The three Swap tests deleted with the action are replaced here by swap-free versions of what
else they covered (replacement history, the pages, the card's short title and Replace links).
"""

import re
from io import StringIO
from urllib.parse import urljoin, urlparse

from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts import representation as rep
from accounts import services
from accounts.models import CohortRepresentation, StudentProfile, StudentProfileChange, User
from accounts.representation import Cohort

from .helpers import make_academics, make_advisor, make_student, make_super_admin
from .test_class_wording import SKIPPED, ShownText, page_kind

FEMALE, MALE = StudentProfile.Gender.FEMALE, StudentProfile.Gender.MALE
GENDER_WORDS = re.compile(r"\b(gender|female|male)\b", re.IGNORECASE)


class P4bTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = make_academics()
        cls.here = (cls.a["batch"], cls.a["semester"], cls.a["section"])
        cls.there = (cls.a["batch"], cls.a["semester"], cls.a["other_section"])
        cls.cohort = Cohort(*(entry.pk for entry in cls.here))
        cls.other_cohort = Cohort(*(entry.pk for entry in cls.there))
        cls.admin = make_super_admin()
        cls.advisor = make_advisor(cohorts=[cls.here])
        cls.other_advisor = make_advisor("advisor2@se.uol.edu.pk", cohorts=[cls.there])
        cls.next_sap = iter(range(70120001, 70129999))

    def student(self, name, gender=FEMALE, where=None, active=True):
        user = make_student(f"{next(self.next_sap)}@student.uol.edu.pk", academics=self.a, cohort=where or self.here,
                            full_name=name, gender=gender)
        if not active:
            User.objects.filter(pk=user.pk).update(is_active=False)
        return user

    def pick_url(self, post, scope="advisor", cohort=None):
        name = "advisor_representatives_pick" if scope == "advisor" else "super_admin_representatives_pick"
        return reverse(name, args=[(cohort or self.cohort).key, post])

    def anchor(self, cohort=None):
        return "cohort-" + (cohort or self.cohort).key.replace(".", "-")


# ---------------------------------------------------------------------------------------------
# Registration and Complete your profile
# ---------------------------------------------------------------------------------------------

class RegistrationGenderTests(P4bTestCase):
    def test_gender_is_required_at_registration(self):
        user = make_student(full_name="")
        self.client.force_login(user)
        data = {"full_name": "Ali Khan", "batch": self.a["batch"].pk, "semester": self.a["semester"].pk,
                "section": self.a["section"].pk}
        response = self.client.post(reverse("student_register"), data)
        self.assertIn("gender", response.context["form"].errors)
        self.assertFalse(StudentProfile.objects.filter(user=user).exists())
        self.assertContains(response, 'class="sa-seg"')  # the Male | Female segmented control
        response = self.client.post(reverse("student_register"), {**data, "gender": "male"})
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
        self.assertEqual(StudentProfile.objects.get(user=user).gender, MALE)

    def test_a_student_without_gender_completes_the_profile_first(self):
        user = self.student("Old Student", gender="")
        self.client.force_login(user)
        for name in ("home", "student_home", "student_complaints", "account_name"):
            with self.subTest(name=name):
                self.assertRedirects(self.client.get(reverse(name)), reverse("student_complete_profile"),
                                     fetch_redirect_response=False)
        page = self.client.get(reverse("student_complete_profile"))
        self.assertTemplateUsed(page, "accounts/complete_profile.html")
        self.assertContains(page, "Complete your profile")
        self.assertEqual(self.client.post(reverse("student_complete_profile"), {}).status_code, 400)
        response = self.client.post(reverse("student_complete_profile"), {"gender": "female"})
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse("student_home")).status_code, 200)
        self.assertRedirects(self.client.get(reverse("student_complete_profile")), reverse("home"),
                             fetch_redirect_response=False)
        change = StudentProfileChange.objects.get(field_name="gender")
        self.assertEqual((change.old_value, change.new_value, change.changed_by), ("", "Female", user))

    def test_staff_are_never_sent_to_complete_a_profile(self):
        for user, home in ((self.advisor, "advisor_home"), (self.admin, "super_admin_home")):
            with self.subTest(user=user.email):
                self.client.force_login(user)
                self.assertEqual(self.client.get(reverse(home)).status_code, 200)

    def test_an_unregistered_student_still_registers_first(self):
        self.client.force_login(make_student(full_name=""))
        self.assertRedirects(self.client.get(reverse("student_complete_profile")), reverse("student_register"),
                             fetch_redirect_response=False)

    def test_a_sitting_gr_may_give_her_own_first_answer(self):
        # Refusing it would lock the student out; the CR/GR card shows "Check GR" instead.
        cr, gr = self.student("Cr One", MALE), self.student("Gr Blank")
        rep.appoint_representatives(self.admin, self.cohort, cr=cr, gr=gr)
        StudentProfile.objects.filter(user=gr).update(gender="")
        self.client.force_login(gr)
        self.client.post(reverse("student_complete_profile"), {"gender": "male"})
        self.assertEqual(StudentProfile.objects.get(user=gr).gender, MALE)
        self.client.force_login(self.advisor)
        self.assertContains(self.client.get(reverse("advisor_representatives")), "Check GR")


# ---------------------------------------------------------------------------------------------
# Who sees gender
# ---------------------------------------------------------------------------------------------

MODULE_PATHS = ("/complaints/", "/voice/", "/meetings/", "/section-issues/", "/collective-issues/")


@override_settings(DEBUG=True, DEMO_STAFF_EMAILS=[])
class GenderVisibilityTests(TestCase):
    """Crawls the seeded portal as each role (as test_class_wording does)."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=StringIO())

    def gender_pages(self, user):
        """Every reachable page kind whose shown text mentions gender, and the pages crawled."""
        self.client.force_login(user)
        queue, seen, found = ["/"], set(), {}
        while queue:
            path = queue.pop(0)
            kind = page_kind(urlparse(path).path)
            if kind in seen:
                continue
            seen.add(kind)
            response = self.client.get(path, follow=True)
            if "text/html" not in response.get("Content-Type", ""):
                continue
            parser = ShownText()
            parser.feed(response.content.decode())
            hits = [text for text in parser.texts if GENDER_WORDS.search(text)]
            if hits:
                found[kind] = hits
            for link in parser.links:
                url = urlparse(urljoin("http://testserver" + path, link))
                if url.netloc == "testserver" and not url.path.startswith(SKIPPED):
                    queue.append(url.path)
        return found, seen

    def test_never_on_complaint_voice_meeting_or_section_issue_pages(self):
        for email in ("12345678@student.uol.edu.pk", "70126001@student.uol.edu.pk", "demo.advisor@se.uol.edu.pk",
                      "demo.admin@se.uol.edu.pk"):
            with self.subTest(email=email):
                found, seen = self.gender_pages(User.objects.get(email=email))
                self.assertTrue(any(module in kind for kind in seen for module in MODULE_PATHS))
                self.assertEqual([kind for kind in found if any(module in kind for module in MODULE_PATHS)], [])

    def test_a_student_sees_only_their_own_gender(self):
        student = User.objects.get(email="70126002@student.uol.edu.pk")  # Hassan Raza, Male
        found, _ = self.gender_pages(student)
        self.assertEqual(list(found), ["/account/name/"])
        self.assertEqual(found["/account/name/"], ["Gender", "Male"])

    def test_an_unassigned_advisor_never_sees_it(self):
        lonely = make_advisor("lonely@se.uol.edu.pk")
        found, seen = self.gender_pages(lonely)
        self.assertGreater(len(seen), 3)
        self.assertEqual(found, {})
        demo_a = User.objects.get(email="12345678@student.uol.edu.pk").student_profile
        key = Cohort.of(demo_a).key
        for post in ("cr", "gr"):
            self.assertEqual(self.client.get(reverse("advisor_representatives_pick", args=[key, post])).status_code, 404)

    def test_seed_gives_every_demo_student_a_gender_and_female_grs(self):
        self.assertFalse(StudentProfile.objects.filter(gender="").exists())
        for period in CohortRepresentation.objects.current():
            self.assertEqual(period.gr.student_profile.gender, FEMALE)

    def test_seed_never_makes_a_sitting_gr_male(self):
        # A database seeded before P4b where Ali Khan (Male in the seed) was made the GR by hand.
        ali = User.objects.get(email="12345678@student.uol.edu.pk")
        StudentProfile.objects.filter(user=ali).update(gender=FEMALE)
        period = rep.current_period(Cohort.of(ali.student_profile))
        rep.replace_representatives(make_super_admin("x@se.uol.edu.pk"), Cohort.of(ali.student_profile),
                                    expected_period=period.pk, cr=period.gr, gr=ali)
        StudentProfile.objects.update(gender="")
        call_command("seed_demo", stdout=StringIO())
        # P4c (DEC-352) changes what happens next: the seed first replaces him by a free female
        # student of the class, then records his gender, so he is never a Male GR. (Without a free
        # female student he is kept with his gender unset: test_p4c_polish covers that case.)
        period = rep.current_period(Cohort.of(ali.student_profile))
        self.assertNotEqual(period.gr_id, ali.pk)
        self.assertEqual(period.gr.student_profile.gender, FEMALE)
        self.assertEqual(period.gr.full_name, "Ayesha Siddiqa")  # Fatima Noor is the CR here, so not free
        self.assertEqual(StudentProfile.objects.get(user=ali).gender, MALE)
        self.assertFalse(StudentProfile.objects.filter(gender="").exists())


# ---------------------------------------------------------------------------------------------
# Super Admin People
# ---------------------------------------------------------------------------------------------

class PeopleGenderTests(P4bTestCase):
    def edit(self, user, **changes):
        profile = user.student_profile
        data = {"full_name": user.full_name, "batch": profile.batch_id, "semester": profile.semester_id,
                "section": profile.section_id, **changes}
        return self.client.post(reverse("super_admin_student_edit", args=[user.pk]), data)

    def test_gender_edits_are_audited_and_shown(self):
        user = self.student("Sara Khan")
        self.client.force_login(self.admin)
        self.assertRedirects(self.edit(user, gender="male"), reverse("super_admin_student_detail", args=[user.pk]),
                             fetch_redirect_response=False)
        change = StudentProfileChange.objects.get(profile__user=user, field_name="gender")
        self.assertEqual((change.old_value, change.new_value, change.changed_by), ("Female", "Male", self.admin))
        page = self.client.get(reverse("super_admin_student_detail", args=[user.pk]))
        self.assertContains(page, "<dt>Gender</dt><dd>Male</dd>", html=True)
        self.assertContains(page, '<span class="sa-timeline-title">Gender</span>', html=True)
        self.edit(user)  # no gender sent: unchanged, nothing recorded
        self.assertEqual(StudentProfileChange.objects.filter(field_name="gender").count(), 1)

    def test_a_set_gender_cant_be_cleared(self):
        user = self.student("Sara Khan")
        with self.assertRaises(ValidationError):
            services.set_student_gender(user.student_profile, "", actor=self.admin)

    def test_changing_a_sitting_gr_to_male_is_refused(self):
        cr, gr = self.student("Cr One", MALE), self.student("Gr One")
        rep.appoint_representatives(self.admin, self.cohort, cr=cr, gr=gr)
        self.client.force_login(self.admin)
        response = self.edit(gr, gender="male")
        self.assertContains(response, "Replace the GR first.", status_code=400)
        self.assertEqual(StudentProfile.objects.get(user=gr).gender, FEMALE)
        self.assertFalse(StudentProfileChange.objects.filter(field_name="gender").exists())
        with self.assertRaisesMessage(ValidationError, "Replace the GR first."):
            services.set_student_gender(gr.student_profile, MALE, actor=self.admin)
        services.set_student_gender(cr.student_profile, FEMALE, actor=self.admin)  # a CR can be anyone

    def test_students_page_gender_filter_and_sort(self):
        girl, boy, unset = self.student("Amna Girl"), self.student("Bilal Boy", MALE), self.student("Cyra Unset", "")
        self.client.force_login(self.admin)
        url = reverse("super_admin_students")
        names = lambda response: [row.name for row in response.context["page"].object_list]  # noqa: E731
        self.assertEqual(names(self.client.get(url, {"gender": "female"})), ["Amna Girl"])
        self.assertEqual(names(self.client.get(url, {"gender": "male"})), ["Bilal Boy"])
        self.assertEqual(names(self.client.get(url, {"gender": "unset"})), ["Cyra Unset"])
        self.assertEqual(names(self.client.get(url, {"sort": "gender"})), ["Amna Girl", "Bilal Boy", "Cyra Unset"])
        page = self.client.get(url)
        self.assertContains(page, "Gender not set")
        self.assertNotContains(page, 'name="gender"')  # the Add student dialog has no gender (no profile yet)
        del girl, boy, unset


# ---------------------------------------------------------------------------------------------
# The GR rule in the services
# ---------------------------------------------------------------------------------------------

class GrRuleTests(P4bTestCase):
    def test_a_male_or_blank_gr_is_refused_when_appointing(self):
        cr = self.student("Cr", MALE)
        for gender, message in ((MALE, rep.GR_MUST_BE_FEMALE), ("", rep.GR_GENDER_NOT_SET)):
            with self.subTest(gender=gender):
                gr = self.student("Gr", gender)
                with self.assertRaisesMessage(ValidationError, message):
                    rep.appoint_representatives(self.advisor, self.cohort, cr=cr, gr=gr)
        self.assertIsNone(rep.current_period(self.cohort))

    def test_a_cr_of_any_gender_is_allowed(self):
        for gender in (MALE, FEMALE, ""):
            with self.subTest(gender=gender):
                cohort_entries = (self.a["other_batch"], self.a["semester"], self.a["section"]) if gender == FEMALE else (
                    (self.a["batch"], self.a["other_semester"], self.a["section"]) if gender == "" else self.here)
                cohort = Cohort(*(e.pk for e in cohort_entries))
                cr, gr = self.student("Cr", gender, cohort_entries), self.student("Gr", FEMALE, cohort_entries)
                period = rep.appoint_representatives(self.admin, cohort, cr=cr, gr=gr)
                self.assertEqual(period.cr_id, cr.pk)

    def test_a_male_or_blank_gr_is_refused_when_replacing(self):
        cr, gr = self.student("Cr", MALE), self.student("Gr")
        period = rep.appoint_representatives(self.admin, self.cohort, cr=cr, gr=gr)
        for gender in (MALE, ""):
            with self.subTest(gender=gender):
                with self.assertRaises(ValidationError):
                    rep.replace_representatives(self.advisor, self.cohort, expected_period=period.pk,
                                                gr=self.student("New", gender))
        self.assertEqual(rep.current_period(self.cohort).pk, period.pk)

    def test_a_sitting_gr_is_not_ended_and_the_cr_can_still_be_replaced(self):
        cr, gr = self.student("Cr", MALE), self.student("Gr")
        period = rep.appoint_representatives(self.admin, self.cohort, cr=cr, gr=gr)
        StudentProfile.objects.filter(user=gr).update(gender="")  # e.g. registered before P4b
        new = rep.replace_representatives(self.advisor, self.cohort, expected_period=period.pk, cr=self.student("Cr2", MALE))
        self.assertEqual(new.gr_id, gr.pk)

    def test_a_departing_grs_replacement_must_be_female(self):
        cr, gr = self.student("Cr", MALE), self.student("Gr")
        rep.appoint_representatives(self.admin, self.cohort, cr=cr, gr=gr)
        boy = self.student("Boy", MALE)
        self.student("Other")
        with self.assertRaisesMessage(ValidationError, rep.GR_MUST_BE_FEMALE):
            services.set_account_active(gr, False, actor=self.admin, replacement=boy)

    def test_replacement_history_without_swap(self):
        s = [self.student(f"S{i}") for i in range(5)]
        p1 = rep.appoint_representatives(self.admin, self.cohort, cr=s[0], gr=s[1])
        p2 = rep.replace_representatives(self.admin, self.cohort, expected_period=p1.pk, cr=s[2])
        p3 = rep.replace_representatives(self.admin, self.cohort, expected_period=p2.pk, gr=s[3])
        p4 = rep.replace_representatives(self.admin, self.cohort, expected_period=p3.pk, cr=s[0], gr=s[4])
        self.assertEqual((p4.cr_id, p4.gr_id), (s[0].pk, s[4].pk))
        history = list(CohortRepresentation.objects.filter(**self.cohort.filter()).order_by("pk"))
        self.assertEqual([p.end_reason for p in history], ["cr_replaced", "gr_replaced", "both_replaced", ""])
        self.assertTrue(all(p.ended_at and p.ended_by_id for p in history[:-1]))


# ---------------------------------------------------------------------------------------------
# Swap removed
# ---------------------------------------------------------------------------------------------

class SwapRemovedTests(P4bTestCase):
    def test_swap_urls_are_404(self):
        cr, gr = self.student("Cr"), self.student("Gr")
        period = rep.appoint_representatives(self.admin, self.cohort, cr=cr, gr=gr)
        self.assertFalse(hasattr(rep, "swap_representatives"))
        for user, name in ((self.advisor, "advisor"), (self.admin, "super_admin")):
            self.client.force_login(user)
            url = reverse(f"{name}_representatives_replace", args=[self.cohort.key, "swap"])
            self.assertEqual(self.client.post(url, {f"{self.anchor()}-swap-expected_period": period.pk}).status_code, 404)
            self.assertEqual(self.client.get(self.pick_url("swap", "advisor" if name == "advisor" else "admin")).status_code, 404)
        self.assertEqual((rep.current_period(self.cohort).cr_id, rep.current_period(self.cohort).gr_id), (cr.pk, gr.pk))

    def test_old_swap_history_still_reads_correctly(self):
        # A past swap ended the period as "CR and GR replaced" with the two students crossed over.
        cr, gr = self.student("Ayesha Cr"), self.student("Bushra Gr")
        p1 = rep.appoint_representatives(self.admin, self.cohort, cr=cr, gr=gr)
        rep.replace_representatives(self.admin, self.cohort, expected_period=p1.pk, cr=gr, gr=cr)
        self.client.force_login(self.advisor)
        page = self.client.get(reverse("advisor_representatives"))
        self.assertContains(page, "CR Ayesha Cr · GR Bushra Gr")
        self.assertContains(page, "CR Bushra Gr · GR Ayesha Cr")
        self.assertContains(page, "CR and GR replaced")
        self.assertNotContains(page, "Swap")

    def test_cards_have_a_short_title_and_replace_links(self):
        rep.appoint_representatives(self.admin, self.cohort, cr=self.student("Cr"), gr=self.student("Gr"))
        self.student("Free")
        self.client.force_login(self.admin)
        html = self.client.get(reverse("super_admin_representatives")).content.decode()
        self.assertIn(f">{self.a['section'].name} · {self.a['semester']}<", html)
        self.assertIn(f'href="{self.pick_url("cr", "admin")}">Replace CR<', html)
        self.assertIn(f'href="{self.pick_url("gr", "admin")}">Replace GR<', html)
        self.assertNotIn("Swap", html)


# ---------------------------------------------------------------------------------------------
# The CR/GR picker
# ---------------------------------------------------------------------------------------------

class PickerTests(P4bTestCase):
    def represented(self):
        self.cr, self.gr = self.student("Current Cr", MALE), self.student("Current Gr")
        return rep.appoint_representatives(self.admin, self.cohort, cr=self.cr, gr=self.gr)

    def listed(self, response):
        return [choice["student"].pk for choice in response.context["choices"]]

    def test_permissions(self):
        self.represented()
        self.student("Free")
        url = self.pick_url("cr")
        self.assertEqual(self.client.get(url).status_code, 302)  # anonymous: sign in
        self.client.force_login(self.student("Some Student"))
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get(self.pick_url("cr", "admin")).status_code, 404)
        self.client.force_login(self.other_advisor)
        self.assertEqual(self.client.get(url).status_code, 404)  # another class's advisor
        self.assertEqual(self.client.get(self.pick_url("cr", "admin")).status_code, 404)
        self.client.force_login(self.advisor)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.get(self.pick_url("cr", "admin")).status_code, 404)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(self.pick_url("cr", "admin")).status_code, 200)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_lists_only_eligible_students_of_this_exact_class(self):
        self.represented()
        free = self.student("Free Girl")
        boy = self.student("Free Boy", MALE)
        self.student("Gone", active=False)
        self.student("Elsewhere", where=self.there)
        self.client.force_login(self.advisor)
        page = self.client.get(self.pick_url("cr"))
        self.assertEqual(sorted(self.listed(page)), sorted([free.pk, boy.pk]))  # never the GR (DEC-240)
        self.assertContains(page, "Replace CR — A · S4")
        self.assertContains(page, "Current Cr")  # the current holder

    def test_the_gr_picker_lists_only_girls(self):
        self.represented()
        girl, boy, unset = self.student("Girl"), self.student("Boy", MALE), self.student("Unset", "")
        self.client.force_login(self.advisor)
        page = self.client.get(self.pick_url("gr"))
        self.assertEqual(sorted(self.listed(page)), sorted([girl.pk, unset.pk]))
        self.assertNotIn(boy.pk, self.listed(page))
        [unset_choice] = [c for c in page.context["choices"] if c["student"].pk == unset.pk]
        self.assertFalse(unset_choice["selectable"])
        self.assertContains(page, "Gender not set")
        self.assertContains(page, f'value="{unset.pk}" data-name="Unset" required disabled')

    def test_replace_through_the_picker_and_a_stale_period(self):
        period = self.represented()
        girl = self.student("New Girl")
        self.client.force_login(self.advisor)
        field = f"{self.anchor()}-gr-person"
        url = reverse("advisor_representatives_replace", args=[self.cohort.key, "gr"])
        response = self.client.post(url, {field: girl.pk, f"{self.anchor()}-gr-expected_period": period.pk})
        self.assertRedirects(response, reverse("advisor_representatives") + "#" + self.anchor(),
                             fetch_redirect_response=False)
        self.assertIn("New Girl is now the GR.", [str(m) for m in get_messages(response.wsgi_request)])
        stale = self.client.post(reverse("advisor_representatives_replace", args=[self.cohort.key, "cr"]),
                                 {f"{self.anchor()}-cr-person": self.gr.pk, f"{self.anchor()}-cr-expected_period": period.pk})
        self.assertContains(stale, "changed by someone else", status_code=400)
        self.assertTemplateUsed(stale, "accounts/representatives/picker.html")
        self.assertEqual(rep.current_period(self.cohort).gr_id, girl.pk)

    def test_a_forged_male_gr_is_refused_by_the_service(self):
        period = self.represented()
        boy = self.student("Boy", MALE)
        self.client.force_login(self.admin)
        url = reverse("super_admin_representatives_replace", args=[self.cohort.key, "gr"])
        response = self.client.post(url, {f"{self.anchor()}-gr-person": boy.pk, f"{self.anchor()}-gr-expected_period": period.pk})
        self.assertEqual(response.status_code, 400)
        with self.assertRaisesMessage(ValidationError, rep.GR_MUST_BE_FEMALE):
            rep.replace_representatives(self.admin, self.cohort, expected_period=period.pk, gr=boy)
        self.assertEqual(rep.current_period(self.cohort).gr_id, self.gr.pk)

    def test_an_empty_class_picks_the_cr_then_the_gr_and_confirms_both(self):
        boy, girl, unset = self.student("Zaid Boy", MALE), self.student("Hina Girl"), self.student("Nida Unset", "")
        self.client.force_login(self.advisor)
        self.assertContains(self.client.get(reverse("advisor_representatives")),
                            f'href="{self.pick_url("cr")}"')  # the dashed "+ Appoint" slot
        step1 = self.client.get(self.pick_url("cr"))
        self.assertEqual(step1.context["step"], 1)
        self.assertEqual(sorted(self.listed(step1)), sorted([boy.pk, girl.pk, unset.pk]))
        self.assertContains(step1, f'<form method="get" action="{self.pick_url("gr")}"')
        self.assertRedirects(self.client.get(self.pick_url("gr")), self.pick_url("cr"), fetch_redirect_response=False)
        step2 = self.client.get(self.pick_url("gr"), {"cr": boy.pk})
        self.assertEqual(step2.context["step"], 2)
        self.assertEqual(sorted(self.listed(step2)), sorted([girl.pk, unset.pk]))  # never the chosen CR
        self.assertContains(step2, "Zaid Boy")
        response = self.client.post(reverse("advisor_representatives_appoint", args=[self.cohort.key]),
                                    {f"{self.anchor()}-appoint-cr": boy.pk, f"{self.anchor()}-appoint-gr": girl.pk})
        self.assertEqual(response.status_code, 302)
        self.assertIn("Zaid Boy is now the CR and Hina Girl the GR.", [str(m) for m in get_messages(response.wsgi_request)])
        period = rep.current_period(self.cohort)
        self.assertEqual((period.cr_id, period.gr_id), (boy.pk, girl.pk))

    def test_a_class_with_too_few_students_goes_back_to_the_list(self):
        self.student("Only One")
        self.client.force_login(self.advisor)
        self.assertRedirects(self.client.get(self.pick_url("cr")), reverse("advisor_representatives") + "#" + self.anchor(),
                             fetch_redirect_response=False)

    def test_trie_search_returns_the_right_students(self):
        self.represented()
        ali, alina = self.student("Ali Raza", MALE), self.student("Alina Noor")
        noor = self.student("Sana Noor")
        self.client.force_login(self.advisor)
        self.assertEqual(sorted(self.listed(self.client.get(self.pick_url("cr"), {"q": "ali"}))), sorted([ali.pk, alina.pk]))
        self.assertEqual(sorted(self.listed(self.client.get(self.pick_url("cr"), {"q": "noor"}))), sorted([alina.pk, noor.pk]))
        sap = ali.student_profile.sap_id
        self.assertEqual(self.client.get(self.pick_url("cr"), {"q": sap, "format": "json"}).json(), {"ids": [ali.pk]})
        self.assertEqual(self.client.get(self.pick_url("gr"), {"q": "ali", "format": "json"}).json(), {"ids": [alina.pk]})
        empty = self.client.get(self.pick_url("cr"), {"q": "zzz"})
        self.assertEqual(self.listed(empty), [])
        self.assertContains(empty, "No matches")
