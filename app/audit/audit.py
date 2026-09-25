import hashlib
import sqlite3
import time
import uuid
from pathlib import Path

from app.core.config import get_settings

settings = get_settings()
DB_PATH = Path(settings.audit_db_path)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def _init_db() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS audit_log (
            id TEXT PRIMARY KEY,
            timestamp REAL,
            source_type TEXT,
            target_artefact TEXT,
            input_hash TEXT,
            output_hash TEXT,
            prev_hash TEXT,
            chain_hash TEXT
        )
        """
    )
    conn.commit()
    conn.close()


_init_db()


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _get_last_hash() -> str:
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute(
        "SELECT chain_hash FROM audit_log ORDER BY timestamp DESC LIMIT 1"
    ).fetchone()
    conn.close()
    return row[0] if row else "genesis"


def log_run(source_content: str, output: str, source_type: str, target_artefact: str) -> dict:
    """Appends a tamper-evident row: each row's hash depends on the previous
    row's hash, so altering any past entry breaks every hash after it."""
    audit_id = str(uuid.uuid4())
    ts = time.time()
    input_hash = _hash(source_content)
    output_hash = _hash(output)
    prev_hash = _get_last_hash()
    chain_hash = _hash(prev_hash + input_hash + output_hash)

    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO audit_log VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (audit_id, ts, source_type, target_artefact, input_hash, output_hash, prev_hash, chain_hash),
    )
    conn.commit()
    conn.close()

    return {"audit_id": audit_id, "chain_hash": chain_hash}


def get_audit_entry(audit_id: str) -> dict | None:
    """Fetch a single audit row by id — backs the /audit/{audit_id} endpoint."""
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute(
        """SELECT id, timestamp, source_type, target_artefact,
                  input_hash, output_hash, prev_hash, chain_hash
           FROM audit_log WHERE id = ?""",
        (audit_id,),
    ).fetchone()
    conn.close()
    if row is None:
        return None
    keys = [
        "audit_id", "timestamp", "source_type", "target_artefact",
        "input_hash", "output_hash", "prev_hash", "chain_hash",
    ]
    return dict(zip(keys, row))


def verify_chain() -> dict:
    """Recomputes the hash chain from genesis and reports whether it's intact —
    good demo material for the "tamper-evident" claim."""
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        """SELECT id, input_hash, output_hash, prev_hash, chain_hash
           FROM audit_log ORDER BY timestamp ASC"""
    ).fetchall()
    conn.close()

    expected_prev = "genesis"
    for audit_id, input_hash, output_hash, prev_hash, chain_hash in rows:
        if prev_hash != expected_prev:
            return {"valid": False, "broken_at": audit_id, "reason": "prev_hash mismatch"}
        recomputed = _hash(prev_hash + input_hash + output_hash)
        if recomputed != chain_hash:
            return {"valid": False, "broken_at": audit_id, "reason": "chain_hash mismatch"}
        expected_prev = chain_hash

    return {"valid": True, "entries_checked": len(rows)}
