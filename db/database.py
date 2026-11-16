import os
import sqlite3
from pathlib import Path

DB_PATH = Path(os.environ.get("DB_PATH", str(Path(__file__).parent / "langgraph_builder.db")))


def init_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA foreign_keys=ON")

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            data TEXT NOT NULL DEFAULT '{}',
            description TEXT NOT NULL DEFAULT '',
            parent_project_id TEXT,
            parent_node_id TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (parent_project_id) REFERENCES projects(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            workspace_state TEXT,
            revision INTEGER NOT NULL DEFAULT 0,
            active_command_id TEXT,
            active_command_started_at TEXT,
            active_command_owner TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS session_checkpoints (
            id TEXT PRIMARY KEY, project_id TEXT NOT NULL, state_json TEXT NOT NULL,
            sha256 TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS memory_collections (
            id TEXT PRIMARY KEY,
            scope_type TEXT NOT NULL,
            scope_id TEXT NOT NULL,
            key TEXT NOT NULL,
            title TEXT NOT NULL,
            kind TEXT NOT NULL DEFAULT 'notes',
            labels_json TEXT NOT NULL DEFAULT '[]',
            metadata_json TEXT NOT NULL DEFAULT '{}',
            description TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS memory_entries (
            id TEXT PRIMARY KEY,
            collection_id TEXT NOT NULL,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            tags_json TEXT NOT NULL DEFAULT '[]',
            source_kind TEXT NOT NULL DEFAULT 'note',
            source_label TEXT NOT NULL DEFAULT '',
            ordinal INTEGER NOT NULL DEFAULT 1,
            metadata_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (collection_id) REFERENCES memory_collections(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS session_commands (
            session_id TEXT NOT NULL,
            command_id TEXT NOT NULL,
            command_type TEXT NOT NULL,
            capability_id TEXT NOT NULL DEFAULT '',
            expected_revision INTEGER NOT NULL,
            resulting_revision INTEGER,
            status TEXT NOT NULL DEFAULT 'running',
            before_workspace_state TEXT,
            result_json TEXT,
            error_text TEXT NOT NULL DEFAULT '',
            attempt_count INTEGER NOT NULL DEFAULT 1,
            lease_owner TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            PRIMARY KEY (session_id, command_id),
            FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS session_events (
            id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL,
            revision INTEGER NOT NULL,
            command_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            actor_id TEXT NOT NULL DEFAULT '',
            seat_id TEXT NOT NULL DEFAULT '',
            event_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS provider_effects (
            id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL,
            command_id TEXT NOT NULL,
            effect_kind TEXT NOT NULL,
            effect_index INTEGER NOT NULL DEFAULT 0,
            transport TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'requested',
            attempt_count INTEGER NOT NULL DEFAULT 0,
            replay_count INTEGER NOT NULL DEFAULT 0,
            request_hash TEXT NOT NULL DEFAULT '',
            request_json TEXT NOT NULL DEFAULT '{}',
            provider TEXT NOT NULL DEFAULT '',
            model TEXT NOT NULL DEFAULT '',
            result_json TEXT,
            response_hash TEXT NOT NULL DEFAULT '',
            lease_token TEXT NOT NULL DEFAULT '',
            lease_owner TEXT NOT NULL DEFAULT '',
            error_text TEXT NOT NULL DEFAULT '',
            error_type TEXT NOT NULL DEFAULT '',
            started_at TEXT,
            last_attempt_at TEXT,
            completed_at TEXT,
            applied_at TEXT,
            applied_revision INTEGER,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            UNIQUE(session_id, command_id, effect_kind),
            FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS session_capabilities (
            id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL,
            token_hash TEXT NOT NULL UNIQUE,
            role TEXT NOT NULL,
            seat_id TEXT NOT NULL DEFAULT '',
            actor_id TEXT NOT NULL DEFAULT '',
            scopes_json TEXT NOT NULL DEFAULT '[]',
            revoked INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            last_used_at TEXT,
            FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
        );
    """)

    cursor = conn.execute("PRAGMA table_info(projects)")
    columns = {row[1] for row in cursor.fetchall()}
    if "parent_project_id" not in columns:
        conn.execute("ALTER TABLE projects ADD COLUMN parent_project_id TEXT")
    if "parent_node_id" not in columns:
        conn.execute("ALTER TABLE projects ADD COLUMN parent_node_id TEXT")
    if "description" not in columns:
        conn.execute("ALTER TABLE projects ADD COLUMN description TEXT NOT NULL DEFAULT ''")

    cursor = conn.execute("PRAGMA table_info(sessions)")
    session_columns = {row[1] for row in cursor.fetchall()}
    if "workspace_state" not in session_columns:
        conn.execute("ALTER TABLE sessions ADD COLUMN workspace_state TEXT")
    if "revision" not in session_columns:
        conn.execute("ALTER TABLE sessions ADD COLUMN revision INTEGER NOT NULL DEFAULT 0")
    if "active_command_id" not in session_columns:
        conn.execute("ALTER TABLE sessions ADD COLUMN active_command_id TEXT")
    if "active_command_started_at" not in session_columns:
        conn.execute("ALTER TABLE sessions ADD COLUMN active_command_started_at TEXT")
    if "active_command_owner" not in session_columns:
        conn.execute("ALTER TABLE sessions ADD COLUMN active_command_owner TEXT NOT NULL DEFAULT ''")

    cursor = conn.execute("PRAGMA table_info(session_commands)")
    session_command_columns = {row[1] for row in cursor.fetchall()}
    if "lease_owner" not in session_command_columns:
        conn.execute("ALTER TABLE session_commands ADD COLUMN lease_owner TEXT NOT NULL DEFAULT ''")

    cursor = conn.execute("PRAGMA table_info(provider_effects)")
    provider_effect_columns = {row[1] for row in cursor.fetchall()}
    provider_effect_migrations = {
        "effect_index": "INTEGER NOT NULL DEFAULT 0",
        "transport": "TEXT NOT NULL DEFAULT ''",
        "replay_count": "INTEGER NOT NULL DEFAULT 0",
        "request_json": "TEXT NOT NULL DEFAULT '{}'",
        "provider": "TEXT NOT NULL DEFAULT ''",
        "model": "TEXT NOT NULL DEFAULT ''",
        "response_hash": "TEXT NOT NULL DEFAULT ''",
        "lease_token": "TEXT NOT NULL DEFAULT ''",
        "lease_owner": "TEXT NOT NULL DEFAULT ''",
        "error_type": "TEXT NOT NULL DEFAULT ''",
        "started_at": "TEXT",
        "last_attempt_at": "TEXT",
        "completed_at": "TEXT",
        "applied_at": "TEXT",
        "applied_revision": "INTEGER",
    }
    for column_name, column_type in provider_effect_migrations.items():
        if column_name not in provider_effect_columns:
            conn.execute(f"ALTER TABLE provider_effects ADD COLUMN {column_name} {column_type}")

    conn.execute("CREATE INDEX IF NOT EXISTS idx_projects_parent ON projects(parent_project_id)")
    conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_memory_collections_scope_key ON memory_collections(scope_type, scope_id, key)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_memory_entries_collection ON memory_entries(collection_id, ordinal)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_session_commands_status ON session_commands(session_id, status, updated_at)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_session_events_revision ON session_events(session_id, revision)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_provider_effects_command ON provider_effects(session_id, command_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_provider_effects_status ON provider_effects(session_id, status, updated_at)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_provider_effects_apply ON provider_effects(session_id, command_id, effect_index, status)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_session_capabilities_session ON session_capabilities(session_id, revoked)")

    conn.commit()
    conn.close()


def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn
