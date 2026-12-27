"""Serialize all state transitions, including reads that renew a lease."""

import hashlib
import json
import os
import re
import sys
import tempfile
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from .board import board_view, update
from .journal import append, digest, history, records


def data_dir():
    if os.getenv("PANEPEER_DIR"):
        path = Path(os.environ["PANEPEER_DIR"]).expanduser()
        if not path.is_absolute():
            raise ValueError("PANEPEER_DIR must be absolute")
        return path
    home = Path.home()
    if os.name == "nt":
        return Path(os.getenv("LOCALAPPDATA", home / "AppData" / "Local")) / "PanePeer"
    if sys.platform == "darwin":
        return home / "Library" / "Application Support" / "PanePeer"
    base = Path(os.getenv("XDG_DATA_HOME", ""))
    return (base if base.is_absolute() else home / ".local" / "share") / "panepeer"


@contextmanager
def locked(root):
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (root / ".panepeer.lock").open("a+b") as f:
        f.seek(0)
        if os.name == "nt":
            import msvcrt

            deadline = time.monotonic() + 10
            while True:
                try:
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(0.01)
        else:
            import fcntl

            fcntl.flock(f, fcntl.LOCK_EX)
        # Closing the descriptor releases the lock on either OS.
        yield


def read(path):
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected an object in {path.name}")
    return data


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def validate(name):
    if not re.fullmatch("[a-z0-9_-]{1,48}", name):
        raise ValueError("Use 1-48 lowercase letters, digits, underscores or hyphens")
    return name


def check_text(value, limit):
    if not value.strip() or "\x00" in value or len(value.encode()) > limit:
        raise ValueError(f"Expected nonempty text without NUL, up to {limit} UTF-8 bytes")


class Relay:
    def __init__(self, session, root=None, ttl=300, clock=time.time):
        self.root = root or data_dir()
        self.owner = hashlib.sha256(session.encode()).hexdigest()
        self.ttl = ttl
        self.clock = clock

    def call(self, action, **args):
        with locked(self.root):
            path = self.root / "sessions.json"
            now = self.clock()
            old = read(path)
            live = {n: r for n, r in old.items() if r["seen"] > now - self.ttl}
            me = next((n for n, r in live.items() if r["owner"] == self.owner), None)
            if action == "register":
                name = validate(args["name"])
                if name in live and name != me:
                    raise ValueError("Name already in use")
                if me and name != me:
                    raise ValueError(f"Already registered as {me}")
                me = name
                live.setdefault(me, {"owner": self.owner, "sent": []})
            if me:
                live[me]["seen"] = now
            if me or len(old) != len(live):
                save(path, live)
            if action == "list":
                return sorted(live)
            if action in ("register", "whoami"):
                return {"name": me}
            if not me:
                raise ValueError("Register first or renew your expired name")
            if action in ("file_claim", "file_release"):
                return self._file(action, me, live, args["path"], now)
            if action in ("send", "broadcast", "handoff"):
                extra = {}
                if action == "handoff":
                    fields = {k: args[k] for k in ("goal", "state", "files", "next_steps")}
                    for value in fields.values():
                        check_text(value, 4096)
                    extra["handoff"] = fields
                    message = "\n".join(k + ": " + v for k, v in fields.items())
                else:
                    message = args["message"]
                check_text(message, 8192)
                targets = (
                    [validate(args["to"])]
                    if action != "broadcast"
                    else sorted(set(live) - {me})
                )
                if any(n not in live for n in targets):
                    raise ValueError("Recipient is offline")
                recent = [t for t in live[me]["sent"] if t > now - 60]
                if len(recent) + len(targets) > 60:
                    raise ValueError("Limit is 60 deliveries per minute")
                live[me]["sent"] = recent + [now] * len(targets)
                save(path, live)
                mid = uuid.uuid4().hex
                for n in targets:
                    append(
                        self.root / f"mail-{n}.jsonl",
                        {"id": mid, "from": me, "message": message, "time": now, **extra},
                    )
                return {"id": mid, "to": targets}
            if action in (
                "inbox",
                "inbox_count",
                "ack",
                "summary",
                "search",
                "history",
                "handoffs",
            ):
                inbox = self.root / f"mail-{me}.jsonl"
                rows = records(inbox)
                if action in ("history", "search"):
                    return history(rows, **args)
                if action == "inbox_count":
                    return {"unread": sum(not row["read"] for row in rows.values())}
                pending = {k: r for k, r in rows.items() if not r["read"]}
                if action == "summary":
                    return digest(pending, board_view(read(self.root / "tasks.json"), live), me)
                if action == "handoffs":
                    return [r for r in pending.values() if "handoff" in r][:10]
                if action == "inbox":
                    return list(pending.values())[:10]
                mid = args["id"]
                if mid not in pending:
                    raise ValueError("Unknown or already acknowledged message")
                append(inbox, {"ack": mid})
                return {"ack": mid}
            path = self.root / "tasks.json"
            board = read(path)
            if action == "task_list":
                return board_view(board, live)
            if action == "task_add":
                check_text(args["title"], 512)
            result = update(board, action, me, self.owner, live, args)
            save(path, board)
            return result

    def _file(self, action, me, live, value, now):
        check_text(value, 4096)
        if not Path(value).is_absolute():
            raise ValueError("Use an absolute file path")
        # Lexical normalization avoids opening files or resolving network links.
        canonical = os.path.normcase(os.path.normpath(value))
        key = hashlib.sha256(canonical.encode()).hexdigest()
        path = self.root / "files.json"
        leases = active_files(read(path), live, now)
        current = leases.get(key)
        if current and current["name"] != me:
            raise ValueError("File reserved by " + validate(current["name"]))
        if action == "file_release":
            leases.pop(key, None)
        else:
            leases[key] = {
                "owner": self.owner,
                "name": me,
                "file": Path(value).name,
                "expires": now + 300,
            }
        save(path, leases)
        return {"reserved": action == "file_claim", "name": me}


def active_files(leases, live, now):
    return {
        k: v
        for k, v in leases.items()
        if v["expires"] > now and live.get(v["name"], {}).get("owner") == v["owner"]
    }
