from django import template

register = template.Library()


@register.filter
def status_class(value):
    """CSS class suffix for a status value, e.g. UNDER_REVIEW -> status-under_review."""
    return f"status-{str(value).lower()}"


@register.filter
def label(value):
    """UNDER_REVIEW -> Under review."""
    return str(value).replace("_", " ").capitalize() if value else "—"
