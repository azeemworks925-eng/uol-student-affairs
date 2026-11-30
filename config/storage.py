"""Production static files storage (DEBUG off): hashed file names for cache-busting."""

from django.contrib.staticfiles.storage import ManifestStaticFilesStorage


def _without_source_maps(patterns):
    """Django also rewrites `sourceMappingURL` comments, but the vendored Bootstrap files ship
    without their .map files, so those references are left alone. url() and @import still are."""
    kept = []
    for extension, rules in patterns:
        rules = tuple(rule for rule in rules if "sourceMappingURL" not in (rule if isinstance(rule, str) else rule[0]))
        if rules:
            kept.append((extension, rules))
    return tuple(kept)


class HashedStaticFilesStorage(ManifestStaticFilesStorage):
    patterns = _without_source_maps(ManifestStaticFilesStorage.patterns)
