from __future__ import annotations

from typing import Any

from src.config.settings import get_settings
from src.utils.logging_utils import get_logger

try:
    import sentry_sdk
except Exception:  # noqa: BLE001
    sentry_sdk = None


LOGGER = get_logger(__name__)
_SENTRY_ENABLED = False


def configure_observability() -> bool:
    global _SENTRY_ENABLED

    if _SENTRY_ENABLED:
        return True

    if sentry_sdk is None:
        LOGGER.warning('sentry-sdk is not available; observability will stay local only.')
        return False

    app_config = get_settings()['app']
    dsn = app_config.sentry_dsn.strip()
    if not dsn:
        LOGGER.info('Sentry DSN not configured; observability will stay local only.')
        return False

    sentry_sdk.init(
        dsn=dsn,
        traces_sample_rate=0.1,
        send_default_pii=False,
        environment='prototype',
        release='bestinvest-mvp',
    )
    _SENTRY_ENABLED = True
    LOGGER.info('Sentry observability enabled.')
    return True


def capture_exception(error: Exception, **context: Any) -> None:
    if not _SENTRY_ENABLED or sentry_sdk is None:
        return

    with sentry_sdk.push_scope() as scope:
        for key, value in context.items():
            scope.set_extra(key, value)
        sentry_sdk.capture_exception(error)


def capture_message(message: str, *, level: str = 'info', **context: Any) -> None:
    if not _SENTRY_ENABLED or sentry_sdk is None:
        return

    with sentry_sdk.push_scope() as scope:
        for key, value in context.items():
            scope.set_extra(key, value)
        sentry_sdk.capture_message(message, level=level)
