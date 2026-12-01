"""No stray control characters in the source a browser or Django reads.

A regex once lost its word boundary: "\\b" was saved as a literal backspace (U+0008) in
static/js/app.js, so /[?&]view=list\\b/ silently never matched. Tabs, newlines and carriage
returns are the only control characters allowed.
"""

import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
ROOTS = ("templates", "static/js", "static/css", "accounts", "academics", "complaints", "issues", "meetings",
         "notifications", "voice", "dsa", "config")


class NoControlCharacterTests(SimpleTestCase):
    def test_source_files_have_no_control_characters(self):
        base = Path(settings.BASE_DIR)
        for root in ROOTS:
            for path in (base / root).rglob("*"):
                if path.suffix not in {".html", ".js", ".css", ".py"} or "vendor" in path.parts:
                    continue
                text = path.read_text(encoding="utf-8")
                for number, line in enumerate(text.splitlines(), 1):
                    with self.subTest(file=str(path.relative_to(base)), line=number):
                        self.assertIsNone(CONTROL.search(line))
