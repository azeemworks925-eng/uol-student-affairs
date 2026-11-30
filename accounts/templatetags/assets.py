"""Cache-busting for the portal's own CSS and JavaScript.

`{% versioned 'css/app.css' %}` is the file's static URL. Production (DEBUG off) uses
ManifestStaticFilesStorage (config/settings.py), whose URLs already carry a content hash, so the
tag adds nothing. In DEBUG the files are served as they are, so the tag appends the file's
modification time (`app.css?v=1732950000`): a changed file gets a new URL and the browser never
reuses a stale copy.
"""

from pathlib import Path

from django import template
from django.conf import settings
from django.contrib.staticfiles import finders
from django.templatetags.static import static

register = template.Library()


@register.simple_tag
def versioned(path):
    url = static(path)
    if not settings.DEBUG:
        return url
    found = finders.find(path)
    if not found:
        return url
    return f"{url}?v={int(Path(found).stat().st_mtime)}"
