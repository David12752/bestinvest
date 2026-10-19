from __future__ import annotations

import logging
import time
from contextlib import contextmanager
from typing import Iterator


LOG_FORMAT = '%(asctime)s | %(levelname)s | %(name)s | %(message)s'


def configure_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(level=level, format=LOG_FORMAT)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


@contextmanager
def timed_operation(logger: logging.Logger, label: str) -> Iterator[None]:
    started_at = time.perf_counter()
    try:
        yield
    finally:
        elapsed = time.perf_counter() - started_at
        logger.info('%s finished in %.3fs', label, elapsed)
