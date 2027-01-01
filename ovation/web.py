"""One secure connection setting for every request the app makes."""

import ssl

import truststore


def ssl_context() -> ssl.SSLContext:
    """Checks certificates with the system's own verifier.

    Python's own check misses Windows root certificates that Windows hasn't downloaded yet,
    and a built macOS app has no certificate file at all.
    """
    return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
