"""Polish v2 P3b (DEC-354): the doodle set, where each doodle goes, and that no empty slot ships."""

import re
from pathlib import Path

from django.conf import settings
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase

from accounts import tones
from complaints.models import ComplaintStatus
from issues.models import CollectiveIssue
from meetings.models import Meeting
from voice.models import Submission

TEMPLATES = Path(settings.BASE_DIR) / "templates"
DOODLES = TEMPLATES / "includes" / "doodles"
STATUS_CORNERS = {"status-sent", "status-review", "status-done", "status-closed"}
# Tier 2 banners that deliberately have no doodle (DEC-354): Complaint Categories and Edit name
# are not in the set; the gallery shows the set itself below its banner.
BANNERS_WITHOUT_DOODLE = {"complaints/categories/index.html", "accounts/account_name.html", "dev/gallery.html"}
HOME_DOODLES = {
    "accounts/super_admin_home.html": ["banner-overview"],
    "accounts/advisor_home.html": ["banner-advisor"],
    "accounts/student_home.html": ["banner-crgr-home", "banner-student"],
}


def templates():
    for path in TEMPLATES.rglob("*.html"):
        yield path.relative_to(TEMPLATES).as_posix(), path.read_text(encoding="utf-8")


class StatusDoodleTests(SimpleTestCase):
    def test_every_status_of_every_module_has_a_corner_doodle(self):
        for domain, statuses in (("complaint", ComplaintStatus), ("issue", CollectiveIssue.Status),
                                 ("voice", Submission.Status), ("meeting", Meeting.Status)):
            for status in statuses:
                with self.subTest(domain=domain, status=status.value):
                    doodle = tones.status_doodle(status.value, domain)
                    self.assertIn(doodle, STATUS_CORNERS)  # never a fall-through to blank
                    self.assertTrue((DOODLES / f"{doodle}.html").exists())

    def test_the_brief_s_groups(self):
        groups = {
            "status-sent": [("complaint", "received"), ("voice", "waiting"), ("issue", "received"), ("meeting", "requested")],
            "status-review": [("complaint", "under_review"), ("voice", "reviewed"), ("issue", "under_review"),
                              ("meeting", "time_suggested")],
            "status-done": [("complaint", "resolved"), ("voice", "answered"), ("issue", "resolved"), ("meeting", "confirmed")],
            "status-closed": [("complaint", "rejected"), ("meeting", "declined"), ("meeting", "cancelled")],
        }
        for doodle, members in groups.items():
            for domain, status in members:
                self.assertEqual(tones.status_doodle(status, domain), doodle)

    def test_the_detail_hero_draws_the_doodle_it_is_given(self):
        html = render_to_string("includes/ui/detail_hero.html", {"tone": "rejected", "title": "T", "doodle": "status-closed"})
        self.assertRegex(html, r'<span class="sa-dhero-art" aria-hidden="true">\s*<svg data-doodle="status-closed"')

    def test_every_detail_hero_passes_its_status_doodle(self):
        for name, text in templates():
            for include in re.findall(r'\{% include "includes/ui/detail_hero.html" with [^%]*%\}', text):
                with self.subTest(template=name):
                    self.assertRegex(include, r'doodle=\w+\.status\|status_doodle:"(complaint|issue|voice|meeting)"')


class PlacementTests(SimpleTestCase):
    def test_every_tier_2_banner_has_its_doodle_or_is_listed_without_one(self):
        seen = set()
        for name, text in templates():
            for include in re.findall(r'\{% include "includes/ui/banner.html" with [^%]*%\}', text):
                seen.add(name)
                with self.subTest(template=name):
                    match = re.search(r'doodle="([a-z-]+)"', include)
                    if name in BANNERS_WITHOUT_DOODLE:
                        self.assertIsNone(match)
                    else:
                        self.assertIsNotNone(match, "banner without a doodle")
                        self.assertTrue((DOODLES / f"banner-{match.group(1)}.html").exists())
                    self.assertNotIn("icon=", include)  # the old placeholder icon is gone
        self.assertTrue(BANNERS_WITHOUT_DOODLE <= seen)

    def test_the_banner_closes_up_without_a_doodle(self):
        html = render_to_string("includes/ui/banner.html", {"title": "Complaint Categories"})
        self.assertNotIn("sa-banner-art", html)
        html = render_to_string("includes/ui/banner.html", {"title": "Meetings", "doodle": "meetings"})
        self.assertRegex(html, r'<div class="sa-banner-art" aria-hidden="true">\s*<svg data-doodle="banner-meetings" class="sa-art sa-art--s"')

    def test_each_home_hero_has_its_b_scene(self):
        for name, doodles in HOME_DOODLES.items():
            text = (TEMPLATES / name).read_text(encoding="utf-8")
            for doodle in doodles:
                with self.subTest(home=name, doodle=doodle):
                    self.assertIn(f'hero.html" with doodle="{doodle}"', text)
                    html = render_to_string("includes/ui/hero.html", {"greeting": "Hello", "doodle": doodle})
                    self.assertIn(f'<svg data-doodle="{doodle}" class="sa-art sa-art--b"', html)
        self.assertNotIn("sa-hero-art", render_to_string("includes/ui/hero.html", {"greeting": "Hello"}))
        # Straight on the green: the old translucent circle (radius + background) is gone.
        css = (Path(settings.BASE_DIR) / "static/css/app.css").read_text(encoding="utf-8")
        rule = re.search(r"(?m)^\.sa-hero-art \{([^}]*)\}", css).group(1)
        self.assertNotIn("border-radius", rule)
        self.assertNotIn("background", rule)

    def test_empty_states_draw_the_doodle_for_their_variant(self):
        for variant, doodle in (("no-results", "empty-search"), ("nothing-yet", "empty-nothing"),
                                ("all-caught-up", "empty-caught-up")):
            html = render_to_string("includes/ui/empty.html", {"variant": variant, "title": "T"}, RequestFactory().get("/"))
            self.assertIn(f'<svg data-doodle="{doodle}" class="sa-art sa-art--m"', html)

    def test_no_template_references_a_removed_slot(self):
        for name, text in templates():
            with self.subTest(template=name):
                for removed in ("data-doodle-slot", "sa-doodle", "detail_doodle", "doodle_template", "sa-sparkle",
                                "sa-auth-art", '"moment" in message.extra_tags'):
                    self.assertNotIn(removed, text)


class DoodleFileTests(SimpleTestCase):
    def files(self):
        return sorted(DOODLES.glob("*.html"))

    def test_every_doodle_is_decorative_with_no_text_and_no_people(self):
        self.assertEqual(len(self.files()), 29)  # the set without #1 (21) + 4 home-hero B scenes + 4 Student Voice
        for path in self.files():
            with self.subTest(doodle=path.name):
                svg = render_to_string(f"includes/doodles/{path.name}", {})
                self.assertEqual(svg.count("<svg"), 1)
                self.assertIn(f'<svg data-doodle="{path.stem}" class="sa-art sa-art--', svg)
                self.assertIn('aria-hidden="true" focusable="false"', svg)
                for tag in ("<text", "<title", "<image", "href=", "{% include"):
                    self.assertNotIn(tag, svg)  # no text, no external images, no figures pulled in
                self.assertNotIn("hair", svg)  # people were dropped (DEC-354)

    def test_only_l_doodles_float(self):
        css = (Path(settings.BASE_DIR) / "static/css/app.css").read_text(encoding="utf-8")
        self.assertIn(".sa-art--l .fl, .sa-art--l .tw {", css)
        self.assertNotRegex(css, r"(?m)^\.sa-art \.(fl|tw)\b[^{]*\{[^}]*animation")

    def test_doodle_weight_stays_small(self):
        total = sum(len(render_to_string(f"includes/doodles/{p.name}", {}).encode()) for p in self.files())
        self.assertLess(total, 60_000)


def luminance(hex_colour):
    def channel(value):
        value /= 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(int(hex_colour[i:i + 2], 16)) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


class HomeHeroArtTests(SimpleTestCase):
    """The B scenes use fixed art colours in both themes, each at least 3:1 on the hero (WCAG 1.4.11)."""

    def setUp(self):
        self.css = (Path(settings.BASE_DIR) / "static/css/app.css").read_text(encoding="utf-8")
        self.dark = self.css[self.css.index('[data-theme="dark"] {'):]
        self.dark = self.dark[:self.dark.index("}")]

    def token(self, name, block=None):
        return re.search(rf"--{name}: (#[0-9A-Fa-f]{{6}})", block or self.css).group(1)

    def test_the_art_colours_are_the_same_in_both_themes(self):
        self.assertNotIn("--art-", self.dark)

    def test_every_art_colour_is_3_to_1_on_the_lightest_part_of_the_hero_in_both_themes(self):
        # The hero runs from --primary (dark) to --sage, its lightest stop, in both themes (the dark
        # theme's hero takes the Forest --forest-2 as its --primary).
        backgrounds = {"light": self.token("sage"), "dark": self.token("sage", self.dark)}
        self.assertEqual(self.token("primary"), self.token("forest-2"))
        self.assertIn('[data-theme="dark"] .sa-hero-card { --primary: var(--forest-2);', self.css)
        for theme, background in backgrounds.items():
            for name in ("art-butter", "art-lavender", "art-sky", "art-mint", "art-line"):
                with self.subTest(theme=theme, colour=name):
                    self.assertGreaterEqual(contrast(self.token(name), background), 3)


class ShowcaseTests(SimpleTestCase):
    def test_the_showcase_panel_is_decorative_demo_content_from_real_components(self):
        html = render_to_string("includes/ui/showcase.html", {"caption": True})
        self.assertIn('<div class="sa-show" aria-hidden="true">', html)
        for text in ("CMP-2026-00002", "Projector not working in Room 204", "Resolved in 6 days",
                     "Your question was answered", "Meeting confirmed · Thu 2:00 pm",
                     "Raise it. Track it. See it resolved."):
            self.assertIn(text, html)
        self.assertIn('<span class="sa-status sa-tone--resolved">Resolved</span>', html)  # the real status pill
        self.assertIn('class="sa-avatar', html)  # the real avatar
        self.assertEqual(html.count('class="sa-card sa-show-card'), 3)
        self.assertIn('<svg class="sa-arcs sa-arcs--draw"', html)
        # The public home's panel has no caption (its hero says it); the dots stay.
        bare = render_to_string("includes/ui/showcase.html", {})
        self.assertNotIn("Raise it. Track it.", bare)
        self.assertIn('<span class="sa-show-dots">', bare)

    def test_the_motion_plays_once(self):
        css = (Path(settings.BASE_DIR) / "static/css/app.css").read_text(encoding="utf-8")
        for rule in re.findall(r"\.sa-(?:show|arcs)[^{]*\{[^}]*animation[^}]*\}", css):
            self.assertNotIn("infinite", rule)
