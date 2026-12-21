"""Single-worker, loopback-only replay queue for testing a bot webhook."""
import argparse
import http.client
import json
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from model import analyze


def connect(path):
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE IF NOT EXISTS queue (
        id INTEGER PRIMARY KEY, payload TEXT NOT NULL, attempts INTEGER DEFAULT 0,
        state TEXT DEFAULT 'pending', due REAL DEFAULT 0, result TEXT DEFAULT '-'
    )""")
    return db


def ingest(db, events):
    if not isinstance(events, list):
        raise ValueError("Expected a JSON array")
    summary = analyze(events)
    with db:
        for event in events:
            key = event["update_id"]
            if key >= 2**63:
                raise ValueError("ID exceeds SQLite integer range")
            body = json.dumps(event, sort_keys=True, allow_nan=False)
            db.execute("INSERT OR IGNORE INTO queue(id,payload) VALUES(?,?)", (key, body))
            if db.execute("SELECT payload FROM queue WHERE id=?", (key,)).fetchone()[0] != body:
                raise ValueError(f"Different payloads share update ID {key}")
    return summary


def post(port, key, payload):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        conn.request("POST", "/webhook", body=payload.encode(),
                     headers={"Content-Type": "application/json", "Idempotency-Key": str(key)})
        return conn.getresponse().status
    except (OSError, http.client.HTTPException):
        return 0
    finally:
        conn.close()


def drain(db, port, clock=time.time):
    # Snapshot one round. Failed events are retried on a later invocation.
    rows = db.execute("""SELECT id,payload,attempts FROM queue
                         WHERE state='pending' AND due<=? ORDER BY id""", (clock(),)).fetchall()
    for key, payload, attempts in rows:
        code = post(port, key, payload)
        attempts += 1
        if 200 <= code < 300:
            state = "sent"
        elif attempts < 4 and (code in (0, 408, 429) or code >= 500):
            state = "pending"
        else:
            state = "dead"
        with db:
            db.execute("""UPDATE queue SET state=?,attempts=?,due=?,result=? WHERE id=?""",
                       (state, attempts, clock() + 2**attempts, str(code or "network"), key))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="queue.sqlite")
    parser.add_argument("--load", type=Path)
    parser.add_argument("--port", type=int, help="Send due events to a local test bot")
    parser.add_argument("--retry-dead", action="store_true")
    args = parser.parse_args()
    if args.port is not None and not 1 <= args.port <= 65535:
        parser.error("Choose a port from 1 to 65535")
    with closing(connect(args.db)) as db:
        if args.load:
            try:
                for label, value in ingest(db, json.loads(args.load.read_text("utf-8-sig"))):
                    print(label, value)
            except (ValueError, OSError) as exc:
                parser.error(str(exc))
        if args.retry_dead:
            with db:
                db.execute("UPDATE queue SET state='pending',due=0,attempts=0 WHERE state='dead'")
        if args.port:
            drain(db, args.port)
        print("UPDATE   STATE   ATTEMPTS   LAST RESULT")
        for row in db.execute("SELECT id,state,attempts,result FROM queue ORDER BY id"):
            print(*row, sep="       ")


if __name__ == "__main__":
    main()
