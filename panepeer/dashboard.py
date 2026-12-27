"""A local snapshot for terminals and the editor. Never renew another lease."""

import json
import shutil
import sys
import time
from datetime import datetime

from .board import board_view
from .core import active_files, locked, read
from .journal import records


def snapshot(relay, previews=False):
    with locked(relay.root):
        now = relay.clock()
        live = {
            n: v
            for n, v in read(relay.root / "sessions.json").items()
            if v["seen"] > now - relay.ttl
        }
        leases = active_files(read(relay.root / "files.json"), live, now)
        sessions = []
        messages = []
        for name in sorted(live):
            rows = records(relay.root / f"mail-{name}.jsonl")
            if previews and live[name]["owner"] == relay.owner:
                messages = [
                    {"from": r["from"], "excerpt": r["message"].splitlines()[0][:120]}
                    for r in reversed(list(rows.values()))
                    if not r["read"]
                ][:5]
            sessions.append(
                {
                    "name": name,
                    "age": int(now - live[name]["seen"]),
                    "unread": sum(not r["read"] for r in rows.values()),
                }
            )
        return {
            "sessions": sessions,
            **({"messages": messages} if previews else {}),
            "tasks": board_view(read(relay.root / "tasks.json"), live),
            "files": [
                {"file": v["file"], "name": v["name"], "seconds": int(v["expires"] - now)}
                for v in leases.values()
            ],
        }


def clean(value):
    return json.dumps(value, ensure_ascii=True)[1:-1]


def render(data, width=90, color=False):
    width = max(24, min(width - 1, 110))

    def head(title):
        line = title.ljust(width, "-")[:width]
        return "\033[1;36m" + line + "\033[0m" if color else line

    lines = [head(" PANEPEER    /    LOCAL    " + datetime.now().strftime("%H:%M:%S") + "    ")]
    for group in data:
        rows = data[group]
        lines.extend(["", head(f" {group.upper()}  {len(rows)}  ")])
        if not rows:
            lines.append("  None yet")
        for r in rows:
            if group == "sessions":
                line = (
                    f"  {clean(r['name']):18} {r['unread']:3} unread     seen {r['age']}s ago"
                )
            elif group == "messages":
                line = f"  {clean(r['from']):18} {clean(r['excerpt'])}"
            elif group == "tasks":
                status = (
                    "recover"
                    if r["abandoned"]
                    else "blocked"
                    if r["blocked_by"]
                    else r["status"]
                )
                line = f"  {r['priority']:6}  {status:8} {clean(r.get('assignee', '-')):12} {clean(r['title'])}"
            else:
                line = f"  {clean(r['name']):18} {r['seconds']:3}s    {clean(r['file'])}"
            lines.append(line[:width])
    return "\n".join(lines)


def dashboard(relay, once=False, as_json=False, previews=False):
    live = sys.stdout.isatty() and not (once or as_json)
    try:
        while True:
            data = snapshot(relay, previews)
            if as_json:
                print(json.dumps(data))
                return
            if live:
                print("\033[2J\033[H", end="")
            print(render(data, shutil.get_terminal_size().columns, live), flush=True)
            if not live:
                return
            time.sleep(2)
    except KeyboardInterrupt:
        return
