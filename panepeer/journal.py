"""Append-only mail. A torn final record is preserved separately before repair."""

import json
import os
import uuid
from collections import Counter
from pathlib import Path


def repair(path):
    if not path.exists() or not path.stat().st_size:
        return
    with path.open("r+b") as f:
        f.seek(-1, 2)
        if f.read(1) == b"\n":
            return
        f.seek(max(0, f.tell() - 131072))
        start = f.tell()
        tail = f.read()
        cut = tail.rfind(b"\n") + 1
        if start and not cut:
            raise ValueError("Oversized torn record. Restore the mailbox from backup")
        raw = tail[cut:]
        try:
            row = json.loads(raw)
            if not isinstance(row, dict) or not (
                "ack" in row or {"id", "from", "message", "time"} <= row.keys()
            ):
                raise ValueError()
        except ValueError:
            backup = Path(str(path) + "." + uuid.uuid4().hex + ".partial")
            with backup.open("xb") as out:
                out.write(raw)
                out.flush()
                os.fsync(out.fileno())
            f.truncate(start + cut)
        else:
            f.write(b"\n")
        f.flush()
        os.fsync(f.fileno())


def append(path, event):
    repair(path)
    with path.open("ab") as f:
        f.write((json.dumps(event) + "\n").encode())
        f.flush()
        os.fsync(f.fileno())


def records(path):
    repair(path)
    rows = {}
    if path.exists():
        with path.open("rb") as f:
            for line in f:
                row = json.loads(line)
                if "ack" in row:
                    rows[row["ack"]]["read"] = True
                else:
                    rows[row["id"]] = {**row, "read": False}
    return rows


def history(rows, query="", before=""):
    if before and before not in rows:
        raise ValueError("Unknown history cursor")
    items = []
    ready = not before
    for key in reversed(rows):
        if not ready:
            ready = key == before
            continue
        row = rows[key]
        if query.casefold() in (row["from"] + " " + row["message"]).casefold():
            items.append(row)
            if len(items) == 11:
                break
    return {"items": items[:10], "before": items[9]["id"] if len(items) > 10 else None}


def digest(pending, tasks, me):
    """Extract recent distinct first lines, keeping exact counts and task state."""
    highlights = []
    seen = set()
    for row in reversed(list(pending.values())):
        text = row.get("handoff", {}).get("goal", row["message"]).strip().splitlines()[0][:140]
        key = (row["from"], text.casefold())
        if key not in seen:
            highlights.append({"from": row["from"], "excerpt": text, "id": row["id"]})
            seen.add(key)
        if len(highlights) == 5:
            break
    mine = [t for t in tasks if t.get("assignee") == me and t["status"] == "claimed"]
    ready = [t for t in tasks if t["status"] == "open" and not t["blocked_by"]]
    return {
        "unread": len(pending),
        "senders": dict(Counter(r["from"] for r in pending.values())),
        "highlights": highlights,
        "claimed": [t["title"] for t in mine[:5]],
        "next_ready": [t["title"] for t in ready[:3]],
    }
