"""Logging setup with secret masking. API keys, the app password and the ntfy topic never reach logs."""

import logging

_MASK = "****"


def mask_topic(topic: str | None) -> str:
    """`stk-abcdef9q` → `stk-****9q`."""
    if not topic:
        return ""
    if len(topic) <= 6:
        return _MASK
    return f"{topic[:4]}{_MASK}{topic[-2:]}"


class SecretMaskingFilter(logging.Filter):
    def __init__(self, secrets: list[str]):
        super().__init__()
        # Longest first so a secret containing another is masked whole.
        self.secrets = sorted({s for s in secrets if s}, key=len, reverse=True)

    def filter(self, record: logging.LogRecord) -> bool:
        if not self.secrets:
            return True
        msg = record.getMessage()
        masked = msg
        for s in self.secrets:
            if s in masked:
                masked = masked.replace(s, _MASK)
        if masked != msg:
            record.msg = masked
            record.args = None
        return True


def setup_logging(level: str, secrets: list[str]) -> None:
    root = logging.getLogger()
    root.setLevel(level.upper())
    if not root.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        root.addHandler(handler)
    mask = SecretMaskingFilter(secrets)
    for handler in root.handlers:
        handler.filters = [f for f in handler.filters if not isinstance(f, SecretMaskingFilter)]
        handler.addFilter(mask)
    # uvicorn installs its own handlers
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        for handler in logging.getLogger(name).handlers:
            handler.filters = [f for f in handler.filters if not isinstance(f, SecretMaskingFilter)]
            handler.addFilter(mask)
