from urllib.parse import urlparse

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator

GITHUB_HOSTS = {"github.com", "www.github.com"}


def validate_github_url(value):
    """Проверяет, что ссылка валидна и ведёт на github.com."""
    if not value:
        return

    URLValidator(schemes=("http", "https"))(value)
    host = (urlparse(value).hostname or "").lower()
    if host not in GITHUB_HOSTS:
        raise ValidationError("Ссылка должна вести на github.com")
