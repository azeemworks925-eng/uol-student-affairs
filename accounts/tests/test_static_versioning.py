"""Cache-busting (Polish v2 P2b): a changed app.css or app.js always gets a new URL."""

import os
import runpy
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.staticfiles import finders
from django.template import Context, Template
from django.test import SimpleTestCase, TestCase, override_settings

SETTINGS_FILE = Path(settings.BASE_DIR) / "config" / "settings.py"


def render(text):
    return Template("{% load assets %}" + text).render(Context())


class VersionedTagTests(SimpleTestCase):
    @override_settings(DEBUG=True)
    def test_debug_appends_the_files_modification_time(self):
        mtime = int(Path(finders.find("css/app.css")).stat().st_mtime)
        self.assertEqual(render("{% versioned 'css/app.css' %}"), f"/static/css/app.css?v={mtime}")

    @override_settings(DEBUG=True)
    def test_a_changed_file_gets_a_new_url(self):
        path = Path(finders.find("js/app.js"))
        before = render("{% versioned 'js/app.js' %}")
        stat = path.stat()
        os.utime(path, (stat.st_atime, stat.st_mtime + 60))
        try:
            self.assertNotEqual(render("{% versioned 'js/app.js' %}"), before)
        finally:
            os.utime(path, (stat.st_atime, stat.st_mtime))

    @override_settings(DEBUG=False)
    def test_without_debug_the_storage_url_is_used_unchanged(self):
        self.assertEqual(render("{% versioned 'css/app.css' %}"), "/static/css/app.css")


class BaseTemplateTests(TestCase):
    @override_settings(DEBUG=True)
    def test_every_page_links_the_versioned_css_and_js(self):
        html = self.client.get("/").content.decode()
        self.assertRegex(html, r'href="/static/css/app\.css\?v=\d+"')
        self.assertRegex(html, r'src="/static/js/app\.js\?v=\d+"')


class StorageSettingTests(SimpleTestCase):
    def load(self, debug):
        with mock.patch.dict(os.environ, {"DJANGO_DEBUG": debug}):
            return runpy.run_path(str(SETTINGS_FILE))["STORAGES"]["staticfiles"]["BACKEND"]

    def test_production_uses_the_hashed_manifest_storage(self):
        self.assertEqual(self.load("False"), "config.storage.HashedStaticFilesStorage")

    def test_debug_uses_plain_storage(self):
        self.assertEqual(self.load("True"), "django.contrib.staticfiles.storage.StaticFilesStorage")


class CollectStaticTests(SimpleTestCase):
    def test_collectstatic_writes_hashed_names_for_app_css_and_js(self):
        import tempfile

        from django.core.management import call_command
        from django.templatetags.static import static

        with tempfile.TemporaryDirectory() as root, override_settings(
            STATIC_ROOT=root, DEBUG=False,
            STORAGES={**settings.STORAGES, "staticfiles": {"BACKEND": "config.storage.HashedStaticFilesStorage"}},
        ):
            call_command("collectstatic", interactive=False, verbosity=0)
            self.assertRegex(static("css/app.css"), r"^/static/css/app\.[0-9a-f]{12}\.css$")
            self.assertRegex(static("js/app.js"), r"^/static/js/app\.[0-9a-f]{12}\.js$")
