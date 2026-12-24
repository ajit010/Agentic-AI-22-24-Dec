"""Classify the end event of a single investigation, in milliseconds."""
from math import isfinite


def valid_ms(value):
    if type(value) is int:
        return value >= 0
    return type(value) is float and isfinite(value) and value >= 0


def classify(elapsed_ms, limit_ms=2000):
    if not valid_ms(limit_ms) or limit_ms == 0:
        raise ValueError("Limit must be positive and finite")
    if not valid_ms(elapsed_ms):
        return "UNKNOWN"
    return "SLOW" if elapsed_ms > limit_ms else "OK"
