"""How long each credential stays valid, shared by tokens and cookies."""

from datetime import timedelta

ACCESS_LIFETIME = timedelta(minutes=15)
REFRESH_LIFETIME = timedelta(days=7)
LOGIN_LIFETIME = timedelta(minutes=10)
