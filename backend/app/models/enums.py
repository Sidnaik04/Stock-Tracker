from enum import StrEnum


class Market(StrEnum):
    IN = "IN"
    US = "US"


class Source(StrEnum):
    LIVE = "live"
    CACHED = "cached"
    SAMPLE = "sample"


class AlertType(StrEnum):
    HIGH = "HIGH"
    LOW = "LOW"
    DIVIDEND = "DIVIDEND"
    BONUS = "BONUS"
    SPLIT = "SPLIT"
    SYSTEM = "SYSTEM"


class AlertStatus(StrEnum):
    SENT = "sent"
    SUPPRESSED = "suppressed"
    FAILED = "failed"


class NtfyStatus(StrEnum):
    SENT = "sent"
    FAILED = "failed"
    NOT_CONFIGURED = "not_configured"
    SKIPPED = "skipped"


class ActionType(StrEnum):
    DIVIDEND = "DIVIDEND"
    BONUS = "BONUS"
    SPLIT = "SPLIT"


class HistoryRange(StrEnum):
    D1 = "1D"
    D5 = "5D"
    M1 = "1M"
    M6 = "6M"
    Y1 = "1Y"
    Y5 = "5Y"
