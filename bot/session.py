"""
CleanOps — Session State Manager
==================================
Tracks each staff member's current position in a conversation flow.
Uses a simple in-memory dict for the MVP.

In production: swap _store for Redis or a database so state
survives server restarts and works across multiple processes.
"""

import time
import logging

logger = logging.getLogger(__name__)

# { phone_number: { "state": str, "data": dict, "updated_at": float } }
_store: dict[str, dict] = {}

SESSION_TIMEOUT_SECONDS = 600  # 10 minutes of inactivity resets the session


def get_session(phone: str) -> dict:
    """Return the current session for a phone number, or a fresh one."""
    _cleanup_expired()
    if phone not in _store:
        _store[phone] = {"state": "idle", "data": {}, "updated_at": time.time()}
    return _store[phone]


def set_state(phone: str, state: str, data: dict | None = None) -> None:
    """Advance a user to a new state, optionally storing context data."""
    session = get_session(phone)
    session["state"]      = state
    session["updated_at"] = time.time()
    if data:
        session["data"].update(data)
    logger.info(f"State for {phone}: → {state}")


def get_state(phone: str) -> str:
    """Return the current state string for a phone number."""
    return get_session(phone)["state"]


def get_data(phone: str) -> dict:
    """Return the stored context data for a phone number."""
    return get_session(phone).get("data", {})


def clear_session(phone: str) -> None:
    """Reset a user back to idle (e.g. after completing a flow)."""
    _store[phone] = {"state": "idle", "data": {}, "updated_at": time.time()}


def _cleanup_expired() -> None:
    """Remove sessions that have been inactive beyond the timeout."""
    now     = time.time()
    expired = [p for p, s in _store.items()
               if now - s.get("updated_at", 0) > SESSION_TIMEOUT_SECONDS]
    for p in expired:
        del _store[p]
