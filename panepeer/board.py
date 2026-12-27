"""Board operations run under the bus lock. Dependencies point to older tasks."""

import uuid

PRIORITIES = ("high", "normal", "low")


def board_view(board, live):
    owners = {r["owner"] for r in live.values()}
    rows = []
    for task in board.values():
        row = {k: v for k, v in task.items() if k != "owner"}
        row.setdefault("priority", "normal")
        row.setdefault("depends", [])
        row["blocked_by"] = [k for k in row["depends"] if board[k]["status"] != "done"]
        row["abandoned"] = row["status"] == "claimed" and task["owner"] not in owners
        rows.append(row)
    return sorted(rows, key=lambda t: PRIORITIES.index(t["priority"]))


def update(board, action, me, owner, live, args):
    if action == "task_add":
        priority = args.get("priority", "normal")
        if priority not in PRIORITIES:
            raise ValueError("Priority must be high, normal or low")
        deps = list(
            dict.fromkeys(k.strip() for k in args.get("depends", "").split(",") if k.strip())
        )
        if any(k not in board for k in deps):
            raise ValueError("Use existing task IDs for dependencies")
        key = uuid.uuid4().hex
        board[key] = {
            "id": key,
            "title": args["title"],
            "priority": priority,
            "depends": deps,
            "author": me,
            "status": "open",
        }
    else:
        key = args["id"]
        task = board.get(key)
        if not task:
            raise ValueError("Unknown task")
        mine = task.get("owner") == owner and task["status"] == "claimed"
        if action == "task_claim":
            if task["status"] != "open":
                raise ValueError("Task already taken")
            if any(board[k]["status"] != "done" for k in task.get("depends", [])):
                raise ValueError("Finish dependencies first")
            task.update(owner=owner, assignee=me, status="claimed")
        elif action == "task_recover":
            if task["status"] != "claimed" or any(
                r["owner"] == task["owner"] for r in live.values()
            ):
                raise ValueError("Only abandoned claims can be recovered")
            task.update(owner=owner, assignee=me, status="claimed")
        elif action == "task_release" and mine:
            del task["owner"], task["assignee"]
            task["status"] = "open"
        elif action == "task_done" and mine:
            task["status"] = "done"
        else:
            raise ValueError("Only the current claimant can finish or release this task")
    return next(t for t in board_view(board, live) if t["id"] == key)
