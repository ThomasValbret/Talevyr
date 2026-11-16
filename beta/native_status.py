"""Read-only native command metadata for the private root reconciliation probe.
No engine getters, lease recovery, state normalization, results or capabilities.
The route wraps this function in engine.session_guard.
"""
from db.database import get_db


def command_status_snapshot(session_id, command_id):
    connection = get_db()
    try:
        connection.execute('PRAGMA query_only=ON')
        session = connection.execute('SELECT active_command_id FROM sessions WHERE id=?', (session_id,)).fetchone()
        if session is None:
            raise KeyError('Session introuvable')
        running = connection.execute("SELECT count(*) FROM session_commands WHERE session_id=? AND status='running'", (session_id,)).fetchone()[0]
        command = connection.execute('SELECT status FROM session_commands WHERE session_id=? AND command_id=?', (session_id, command_id)).fetchone()
        return {'session': session_id, 'hasActiveCommand': bool(session['active_command_id'] or running),
                'commandStatus': str(command['status']) if command else 'not_recorded'}
    finally:
        connection.close()
