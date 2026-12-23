"""Slow down password guessing: a few wrong logins, then a wait.

Counts are kept in memory, so they reset on restart and are not shared between
server processes. Running several processes would need a shared store such as Redis.
"""
import time

from fastapi import HTTPException

MAX_FAILURES = 5
WINDOW_SECONDS = 15 * 60

_failures: dict[tuple[str, str], list[float]] = {}


def _recent(key: tuple[str, str]) -> list[float]:
    cutoff = time.monotonic() - WINDOW_SECONDS
    return [t for t in _failures.get(key, []) if t > cutoff]


def check_login_allowed(ip: str, email: str) -> None:
    if len(_recent((ip, email))) >= MAX_FAILURES:
        raise HTTPException(429, "Too many wrong logins. Try again in 15 minutes.")


def record_failure(ip: str, email: str) -> None:
    # Drop old entries first, so the table cannot grow forever.
    for key in [k for k in _failures if not _recent(k)]:
        del _failures[key]
    _failures[ip, email] = _recent((ip, email)) + [time.monotonic()]


def clear_failures(ip: str, email: str) -> None:
    _failures.pop((ip, email), None)
