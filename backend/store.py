import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

@contextmanager
def workspace(key):
    if os.getenv("STORAGE_BACKEND") == "supabase":
        from .supabase_store import workspace as supabase_workspace
        with supabase_workspace(key) as state:
            yield state
        return
    if os.getenv("STORAGE_BACKEND") == "firestore":
        from google.cloud import firestore
        client = firestore.Client()
        ref = client.collection("investigations").document(key)
        tx = client.transaction()
        tx._begin()
        try:
            snapshot = ref.get(transaction=tx)
            state = json.loads(snapshot.get("state")) if snapshot.exists else {}
            before = json.dumps(state)
            yield state
            after = json.dumps(state)
            if after != before:
                tx.set(ref, {"state": after})
            tx._commit()
        except BaseException:
            if tx.in_progress:
                tx._rollback()
            raise
        return
    path = Path(os.getenv("SQLITE_PATH", "data/cases.db"))
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path, timeout=15) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS workspaces (id TEXT PRIMARY KEY, state TEXT NOT NULL)")
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT state FROM workspaces WHERE id=?", (key,)).fetchone()
        state = json.loads(row[0]) if row else {}
        before = json.dumps(state)
        yield state
        after = json.dumps(state)
        if before != after:
            conn.execute("INSERT OR REPLACE INTO workspaces VALUES (?,?)", (key, after))
