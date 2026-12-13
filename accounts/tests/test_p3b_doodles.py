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
# DEC-356: one set of campus scenes for the home heroes.
HOME_HEROES = {"accounts/super_admin_home.html": "campus", "accounts/advisor_home.html": "campus-curved",
               "accounts/student_home.html": "campus-blocks"}
# DEC-357, r8: the official UOL logo file appears only on the climbing-wall tower; the home scenes have none.
LOGO_DOODLES = {"climbing-wall": "uol-logo"}  # the inlined clean gold vector group (r12), no image file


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

    def test_each_home_hero_has_its_campus_scene(self):
        for name, doodle in HOME_HEROES.items():
            text = (TEMPLATES / name).read_text(encoding="utf-8")
            with self.subTest(home=name):
                self.assertIn(f'hero.html" with doodle="{doodle}"', text)
                html = render_to_string("includes/ui/hero.html", {"greeting": "Hello", "doodle": doodle})
                # One set in the climbing-wall style: the same box, the whole scene fitted and anchored
                # bottom-right at every width (r9), a drawn ground.
                # The same 480 x 300 box; the academic blocks shift it 21 left so the drawing is centred.
                vx = -21 if doodle == "campus-blocks" else 0
                self.assertIn(f'<svg data-doodle="{doodle}" class="sa-art sa-art--hero" viewBox="{vx} 0 480 300" '
                              'preserveAspectRatio="xMaxYMax meet"', html)
                # The ground runs far past both edges of the hero (r8): nothing floats, no rounded lawn bar.
                self.assertIn('<rect class="wl wn" x="-1600" y="276" width="3600" height="60"/>'
                              if doodle != "campus-curved" else '<rect class="wl wpv" x="-1600" y="264" width="3600" height="80"/>', html)
                self.assertIn('class="wq"', html)  # brick texture
                self.assertIn('class="wl wz"', html)  # an entrance with doors
                self.assertNotIn("<image", html)  # no logo in the home scenes
                self.assertNotRegex(html, r'class="wl wp2?" x="[^"]*" y="[^"]*" width="[^"]*" height="[^"]*" rx=')
        # The student home keeps its three buttons on one row: a narrower art slot.
        self.assertIn('doodle="campus-blocks" narrow=True', (TEMPLATES / "accounts/student_home.html").read_text(encoding="utf-8"))
        self.assertNotIn("sa-hero-art", render_to_string("includes/ui/hero.html", {"greeting": "Hello"}))
        # Straight on the green: the old translucent circle (radius + background) is gone.
        css = (Path(settings.BASE_DIR) / "static/css/app.css").read_text(encoding="utf-8")
        rule = re.search(r"(?m)^\.sa-hero-art \{([^}]*)\}", css).group(1)
        self.assertNotIn("border-radius", rule)
        self.assertNotIn("background", rule)
        # About 48% of the width at the hero's full height (r9), so the greeting keeps one line at 1280.
        for part in ("top: 0;", "right: 0;", "bottom: 0;", "width: 48%;"):
            self.assertIn(part, rule)
        # The height scales with the viewport through one token: never a fixed pixel height.
        self.assertIn(".sa-hero-card--art { min-height: var(--hero-h);", css)
        self.assertRegex(css, r"--hero-h: clamp\(\d+px, [\d.]+vw, \d+px\);")
        self.assertIn(".sa-hero-card--art > .sa-hero-body { position: relative; z-index: 1; }", css)  # text above the ground

    def test_no_blurs_or_fades_anywhere(self):
        css = (Path(settings.BASE_DIR) / "static/css/app.css").read_text(encoding="utf-8")
        for effect in ("blur(", "mask-image", "backdrop-filter"):
            self.assertNotIn(effect, css)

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
        self.assertEqual(len(self.files()), 29)  # the set without #1 (21) + 4 Student Voice + 3 hero scenes + climbing wall
        for path in self.files():
            with self.subTest(doodle=path.name):
                svg = render_to_string(f"includes/doodles/{path.name}", {})
                self.assertEqual(svg.count("<svg"), 1)
                self.assertIn(f'<svg data-doodle="{path.stem}" class="sa-art sa-art--', svg)
                self.assertIn('aria-hidden="true" focusable="false"', svg)
                for tag in ("<text", "<title", "{% include"):
                    self.assertNotIn(tag, svg)  # no text, no figures pulled in
                if path.stem in LOGO_DOODLES:
                    self.assertEqual(svg.count(f'<g class="{LOGO_DOODLES[path.stem]}"'), 1)  # the official logo, on the building's sign
                self.assertNotIn("<image", svg)
                # No links out; the one internal reference is the logo's flat highlight copy (DEC-361).
                self.assertEqual(svg.count("href="), svg.count('href="#sa-uol-logo"'))
                self.assertNotIn("hair", svg)  # people were dropped (DEC-354)

    def test_only_l_doodles_float(self):
        css = (Path(settings.BASE_DIR) / "static/css/app.css").read_text(encoding="utf-8")
        self.assertIn(".sa-art--l .fl, .sa-art--l .tw {", css)
        self.assertNotRegex(css, r"(?m)^\.sa-art \.(fl|tw)\b[^{]*\{[^}]*animation")

    def test_doodle_weight_stays_small(self):
        total = sum(len(render_to_string(f"includes/doodles/{p.name}", {}).encode()) for p in self.files())
        self.assertLess(total, 102_000)  # 14 Dec: the detailed climbing wall and academic block (owner's photos) add about 8 KB;  # the inlined logo vector adds about 20 KB (was 72 KB; r8 was 60 KB); the EE facade's pillars (13 Dec) about 1 KB more
        for scene in ("campus", "campus-curved", "campus-blocks"):
            self.assertLess(len(render_to_string(f"includes/doodles/{scene}.html", {}).encode()), 19_000)  # 14 Dec: the academic block got its photo details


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
    """The home-hero scenes use the climbing-wall colours, fixed in both themes (DEC-356)."""

    def setUp(self):
        self.css = (Path(settings.BASE_DIR) / "static/css/app.css").read_text(encoding="utf-8")
        self.dark = self.css[self.css.index('[data-theme="dark"] {'):]
        self.dark = self.dark[:self.dark.index("}")]

    def token(self, name, block=None):
        return re.search(rf"--{name}: (#[0-9A-Fa-f]{{6}})", block or self.css).group(1)

    def test_the_art_colours_are_the_same_in_both_themes(self):
        self.assertNotIn("--wall-", self.dark)

    def test_the_light_frames_read_on_the_lightest_part_of_the_hero_in_both_themes(self):
        # The hero runs from --primary (dark) to --sage, its lightest stop, in both themes (the dark
        # theme's hero takes the Forest --forest-2 as its --primary).
        backgrounds = {"light": self.token("sage"), "dark": self.token("sage", self.dark)}
        self.assertEqual(self.token("primary"), self.token("forest-2"))
        self.assertIn('[data-theme="dark"] .sa-hero-card { --primary: var(--forest-2);', self.css)
        for theme, background in backgrounds.items():
            # The art is decorative (aria-hidden); its white and cream frames set the buildings off the green.
            for name in ("wall-white", "wall-cream"):
                with self.subTest(theme=theme, colour=name):
                    self.assertGreaterEqual(contrast(self.token(name), background), 3)
                    self.assertGreaterEqual(contrast(self.token(name), self.token("forest-2")), 3)


class CampusPanelTests(SimpleTestCase):
    """DEC-356: the campus skyline panel on the sign-in page (with its own two lines) and the public home."""

    def test_the_panel_is_the_building_alone(self):
        # DEC-361: one panel for both pages; its own two lines are gone (both pages use the home pitch).
        html = render_to_string("includes/ui/campus_panel.html", {"text": True})
        self.assertIn('<div class="sa-campus">', html)
        self.assertNotIn("Raise it. Track it.", html)
        self.assertIn('<svg data-doodle="climbing-wall" class="sa-art sa-art--campus"', html)
        for gone in ("sa-show", "sa-arcs", "sa-card", "sa-avatar", "dots"):
            self.assertNotIn(gone, html)  # no cards, no carousel dots, no testimonial

    def test_the_public_home_panel_is_the_skyline_alone(self):
        html = render_to_string("includes/ui/campus_panel.html", {})
        self.assertIn('<div class="sa-campus">', html)
        self.assertNotIn("Raise it. Track it.", html)
        self.assertIn('data-doodle="climbing-wall"', html)

    def test_the_climbing_wall_carries_the_official_gold_logo(self):
        svg = render_to_string("includes/doodles/climbing-wall.html", {})
        self.assertLess(len(svg.encode()), 38_000)  # 14 Dec: detailed from the owner's photos (was 30 KB);  # r12: was 25 KB before the logo was inlined as vector paths
        # r12: the clean two-tone gold vector (docs/brand-source/uol-logo-gold.svg) inlined as one group of two paths.
        group = re.search(r'<g class="uol-logo"[^>]*>(.*?)</g>', svg, re.S)
        self.assertIsNotNone(group)
        self.assertEqual(group.group(1).count("<path "), 2)
        self.assertNotIn("<image", svg)
        self.assertNotIn("<text", svg)  # never redrawn or retyped
        self.assertNotIn("var(--", svg)  # fixed colours come from classes, the same in both themes

    def test_the_logo_is_thickened_and_highlighted_without_blur(self):
        # DEC-361: a solid offset copy behind the logo (a <use>, not a second drawing) and a same-colour trace.
        svg = render_to_string("includes/doodles/climbing-wall.html", {})
        self.assertIn('<use class="uol-logo-shade" href="#sa-uol-logo"', svg)
        self.assertLess(svg.index("uol-logo-shade"), svg.index('<g class="uol-logo"'))  # painted underneath
        css = (Path(settings.BASE_DIR) / "static/css/app.css").read_text(encoding="utf-8")
        self.assertIn("stroke-width: var(--logo-weight, .55)", css)

    def test_nothing_fades_filters_or_blends_the_logo(self):
        css = (Path(settings.BASE_DIR) / "static/css/app.css").read_text(encoding="utf-8")
        for rule in re.findall(r"[^{}]*\{[^}]*\}", css):
            selector, body = rule.split("{", 1)
            if "image" in selector or "climbing-wall" in selector or "uol-logo" in selector:
                with self.subTest(selector=selector.strip()):
                    for effect in ("opacity", "filter", "mix-blend"):
                        self.assertNotIn(effect, body)

    def test_only_the_gold_logo_file_is_shipped(self):
        logos = sorted(p.name for p in (Path(settings.BASE_DIR) / "static/img").glob("uol-logo*"))
        self.assertEqual(logos, [])  # r12: the logo is inlined vector art; no image file ships

    def test_the_logo_files_appear_only_inside_the_art(self):
        for name, text in templates():
            if "uol-logo" in text:
                with self.subTest(template=name):
                    self.assertIn(name, {f"includes/doodles/{stem}.html" for stem in LOGO_DOODLES})

    def test_the_mosque_scene_is_small_and_has_no_logo_or_image(self):
        svg = render_to_string("includes/doodles/campus.html", {})
        self.assertLess(len(svg.encode()), 25_000)
        for tag in ("<text", "<image", "<img", "logo"):
            self.assertNotIn(tag, svg)
        # r8 (refs 14 to 17): the turquoise dome with its white lattice, the terracotta centre block,
        # turquoise tile, and magenta and red flower beds.
        for part in ('class="wl wdm"', 'class="wlat"', 'class="wl wtc"', 'class="wl wtq"', 'class="wl wmg"', 'class="wl wrd"'):
            self.assertIn(part, svg)

    def test_the_home_scenes_have_even_window_grids(self):
        # Every window row in a <g> is evenly spaced and its windows share one top and one size.
        for doodle in ("campus", "campus-curved", "campus-blocks"):
            svg = render_to_string(f"includes/doodles/{doodle}.html", {})
            for grid in re.findall(r'<g class="wl w(?:w|tl|gg)">(.*?)</g>', svg):
                rows = {}
                for x, y, w, h in re.findall(r'<rect x="([-\d.]+)" y="([-\d.]+)" width="([-\d.]+)" height="([-\d.]+)"', grid):
                    rows.setdefault(float(y), []).append((float(x), w, h))
                for y, cells in rows.items():
                    with self.subTest(doodle=doodle, row=y):
                        self.assertEqual(len({(w, h) for _, w, h in cells}), 1)
                        xs = sorted(x for x, _, _ in cells)
                        steps = {round(b - a, 1) for a, b in zip(xs, xs[1:])}
                        base = min(steps) if steps else 0
                        for step in steps:  # a skipped bay (a door) is a whole multiple of the pitch
                            self.assertAlmostEqual(step / base, round(step / base), delta=0.05)

    def test_the_batch_advisor_scene_is_the_ee_building(self):
        # r11 (refs 20 to 23): the whole building, front-on, both ends finished, the entrance the focal point.
        svg = render_to_string("includes/doodles/campus-curved.html", {})
        # The full roofline shows: the parapet coping sits inside the art, about three quarters of its height up.
        self.assertIn('<rect class="wl wv" x="8" y="35" width="464" height="7"/>', svg)
        self.assertNotRegex(svg, r' y="-')  # nothing rises past the top edge any more
        # Both ends are finished corners: a shaded return face on each side.
        self.assertIn('<path class="wl wb2" d="M10 41h8V264h-8Z"/>', svg)
        self.assertIn('<path class="wl wb2" d="M462 41h8V264h-8Z"/>', svg)
        # The entrance: the recess in shadow, the coffered soffit (24 square panels), the glass wall,
        # glass double doors in a dark frame with two handles, two shallow steps.
        self.assertEqual(svg.count('class="wl wus"'), 2)  # the recess's side returns
        soffit = re.search(r'<path class="wus" d="([^"]+)"', svg).group(1)
        self.assertEqual(soffit.count("Z"), 24)
        self.assertIn('<rect class="wl wz" x="221" y="221" width="38" height="35"/>', svg)
        self.assertEqual(svg.count('class="wl ww2" x='), 2)  # the two glass door leaves
        self.assertIn('<g class="wl wv"><rect x="232" y="234" width="3" height="12" rx="1"/><rect x="245" y="234"', svg)
        self.assertEqual(len(re.findall(r'<rect class="wl wv2" x="[\d.]+" y="2(?:56|60)"', svg)), 2)  # the steps
        # The canopy: sloped (back edge higher than the front), its underside shaded, ribs, a lit edge,
        # on two arches that rise from the paving (y 264).
        self.assertIn('<path class="wl ww2" d="M168 194L312 194L346 214L134 214Z"/>', svg)
        self.assertIn('<path class="wus" opacity="0.42" d="M168 194L312 194L346 214L134 214Z"/>', svg)
        self.assertEqual(len(re.findall(r'<path class="wl wk" d="M[\d.]+ 264C', svg)), 2)  # r12: dark grey steel arches
        self.assertIn('<ellipse class="wl wtc"', svg)  # circles in the paving
        self.assertNotIn("<image", svg)
        # Nothing tall left of x = 0 (that is under the greeting): only the paving runs past the left edge.
        for x in re.findall(r'<(?:rect|circle|ellipse)[^>]* (?:x|cx)="(-[\d.]+)"', svg):
            self.assertLessEqual(float(x), -40)
        for x in re.findall(r'<(?:rect|circle)[^>]* (?:x|cx)="(-[\d.]+)"', svg):
            self.assertLessEqual(float(x), -1600)

    def test_the_student_scene_flies_the_pakistan_flag(self):
        svg = render_to_string("includes/doodles/campus-blocks.html", {})
        # 30 x 20 (3:2): the dark green field, the white hoist stripe a quarter of the width, then the
        # white crescent and the white star drawn on the green.
        field = svg.index('<rect class="wsg" x="258" y="58" width="30" height="20"/>')
        stripe = svg.index('<rect class="wv" x="258" y="58" width="7.5" height="20"/>')
        self.assertIn('<path class="wl" fill="none" d="M258 58h30v20h-30Z"/>', svg)  # one outline round the flag
        crescent, star = re.findall(r'<path class="wv" d="M([\d.]+) ([\d.]+)', svg[stripe:])[:2]
        self.assertLess(field, stripe)
        for x, y in (crescent, star):
            self.assertTrue(265.5 < float(x) < 288 and 58 < float(y) < 78)

    def test_the_mosque_palm_clears_the_wing_arches(self):
        svg = render_to_string("includes/doodles/campus.html", {})
        # The front-left palm's crown sits above the left wing's parapet (y 174), so no frond crosses the arches.
        self.assertIn('<circle class="wl wtr" cx="113" cy="132" r="3"/>', svg)

    def test_the_climbing_wall_fits_whole_and_anchors_bottom_right(self):
        svg = render_to_string("includes/doodles/climbing-wall.html", {})
        self.assertIn('viewBox="0 0 640 480" preserveAspectRatio="xMaxYMax meet"', svg)
        css = (Path(settings.BASE_DIR) / "static/css/app.css").read_text(encoding="utf-8")
        # On the public home its height scales with the viewport; it no longer grows with the panel's width (DEC-362: the scene card's inner grid).
        self.assertRegex(css, r"\.sa-scene-in > \.sa-campus > \.sa-art--campus \{[^}]*height: clamp\(")
        self.assertNotIn("aspect-ratio: 640 / 480", css)

    def test_the_climbing_wall_pavement_is_a_flat_strip_past_both_edges(self):
        svg = render_to_string("includes/doodles/climbing-wall.html", {})
        self.assertIn('<rect class="wl wk" x="-400" y="462" width="1440" height="60"/>', svg)
        self.assertNotIn("M44 462h620v30H30z", svg)  # the slanted wedge is gone

    def test_the_skyline_uses_tokens_only_and_moves_at_most_once(self):
        css = (Path(settings.BASE_DIR) / "static/css/app.css").read_text(encoding="utf-8")
        rules = "".join(re.findall(r"\.sa-(?:campus|art \.c[a-z]|art \.cl)[^{]*\{[^}]*\}", css))
        self.assertNotRegex(rules, r"#[0-9A-Fa-f]{3,6}\b")  # colours come from tokens
        self.assertIn("animation: sa-campus-in calc(var(--dur) * 1.6)", css)  # one 400ms fade-in
        self.assertNotRegex(rules, r"infinite")


class DensityTests(SimpleTestCase):
    """r9 density pass: 1536px at 100% reads like the old 80%, through the tokens only."""

    def setUp(self):
        self.css = (Path(settings.BASE_DIR) / "static/css/app.css").read_text(encoding="utf-8")

    def px(self, name):
        value = re.search(rf"--{name}: ([\d.]+)(rem|px)", self.css)
        return float(value.group(1)) * (16 if value.group(2) == "rem" else 1)

    def test_body_text_and_click_targets_keep_their_floors(self):
        self.assertGreaterEqual(self.px("fs-body"), 14)
        for token in ("ctl-h", "nav-h"):
            self.assertGreaterEqual(self.px(token), 40)
        self.assertIn("--ctl-h: 44px; --ctl-h-lg: 48px; --nav-h: 44px; --fs-input: 16px;", self.css)  # phones

    def test_no_zoom_hacks(self):
        for hack in ("zoom:", "scale(.8", "scale(0.8"):
            self.assertNotIn(hack, self.css)

    def test_the_tightened_scale(self):
        self.assertLess(self.px("gap"), 24)
        self.assertLess(self.px("sa-sidebar-w"), 248)
        self.assertLess(self.px("sa-topbar-h"), 64)
        for rule in (".sa-nav-link { isolation: isolate; gap: 12px; min-height: var(--nav-h);",
                     ".sa-card { padding: var(--card-pad); }", "padding: var(--hero-pad);"):
            self.assertIn(rule, self.css)
