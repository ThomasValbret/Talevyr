"""Serialize lobby snapshots with the preparation worker in the local server."""
from functools import wraps
from threading import RLock
from weakref import WeakValueDictionary

_registry = WeakValueDictionary()
_registry_lock = RLock()


def session_guard(function):
    @wraps(function)
    def guarded(session_id, *args, **kwargs):
        with _registry_lock:
            lock = _registry.get(session_id)
            if lock is None:
                lock = RLock()
                _registry[session_id] = lock
        with lock:
            return function(session_id, *args, **kwargs)
    return guarded
