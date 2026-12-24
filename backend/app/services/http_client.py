"""Centralized outbound HTTP client configuration.

Local corporate development environments sometimes intercept HTTPS traffic with a
certificate authority that is not installed in Python's trust store. Set
DISABLE_SSL_VERIFY=true in backend/.env for that local environment only.
The secure default is certificate verification enabled.
"""

import atexit
import logging
from contextlib import contextmanager
from threading import Lock
import httpx

from app.config import settings

logger = logging.getLogger("insureai.http")


def ssl_verification_enabled() -> bool:
    """Return True unless local development explicitly disables verification."""
    return not settings.DISABLE_SSL_VERIFY


def create_http_client(*, timeout: float = 45.0) -> httpx.Client:
    """Create the shared synchronous HTTPX client configuration.

    When DISABLE_SSL_VERIFY=true, verification is disabled only for this client.
    This is intentionally scoped to application outbound HTTP calls and does not
    monkey-patch Python's global SSL implementation.
    """
    verify = ssl_verification_enabled()
    if not verify:
        logger.warning(
            "[HTTP] SSL certificate verification is disabled for local development "
            "because DISABLE_SSL_VERIFY=true. Do not use this setting in production."
        )
    return httpx.Client(
        verify=verify,
        timeout=httpx.Timeout(timeout),
        follow_redirects=True,
    )


# HTTPX clients are thread-safe and retain connections for subsequent requests.
_shared_clients: dict[tuple[float, bool], httpx.Client] = {}
_client_lock = Lock()


def shared_http_client(*, timeout: float = 45.0) -> httpx.Client:
    key = (timeout, ssl_verification_enabled())
    with _client_lock:
        client = _shared_clients.get(key)
        if client is None or client.is_closed:
            client = create_http_client(timeout=timeout)
            _shared_clients[key] = client
        return client


@contextmanager
def pooled_http_client(*, timeout: float = 45.0):
    yield shared_http_client(timeout=timeout)


@atexit.register
def close_shared_http_clients():
    with _client_lock:
        for client in _shared_clients.values():
            client.close()
        _shared_clients.clear()
