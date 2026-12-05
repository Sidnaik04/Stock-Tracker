"""Run blocking provider calls on a shared thread pool with a hard timeout.

yfinance and nsepython have no reliable timeouts of their own. On timeout the worker thread keeps
running in the background, but the caller moves on to the next provider.
"""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout

from app.providers.base import ProviderTimeout

PROVIDER_TIMEOUT_SECONDS = 8.0
_executor = ThreadPoolExecutor(max_workers=16, thread_name_prefix="provider")


def run_with_timeout[T](fn: Callable[[], T], timeout: float = PROVIDER_TIMEOUT_SECONDS) -> T:
    future = _executor.submit(fn)
    try:
        return future.result(timeout=timeout)
    except FutureTimeout as exc:
        future.cancel()
        raise ProviderTimeout(f"timed out after {timeout:.0f}s") from exc
