"""Track individual insertions, including previously absent containers."""

import os
import sys
from pathlib import Path

from .core import read, save
from .server import EVENTS as NOTICE_EVENTS

EVENTS = (*NOTICE_EVENTS, "PreToolUse")


def group(event, owned):
    if event == "PreToolUse":
        return {**owned["hook"], "matcher": "^(Edit|Write|MultiEdit|NotebookEdit)$"}
    return owned["hook"]


def locations():
    custom = os.getenv("CLAUDE_CONFIG_DIR")
    profile = Path(custom).expanduser() if custom else Path.home() / ".claude"
    if not profile.is_absolute():
        raise ValueError("Use an absolute CLAUDE_CONFIG_DIR")
    global_file = (profile if custom else Path.home()) / ".claude.json"
    if (profile / "claude.json").exists():
        global_file = profile / "claude.json"
    return profile / "settings.json", global_file, profile / "panepeer-install.json"


def entries():
    def command(action):
        return {
            "type": "command" if action == "hook" else "stdio",
            "command": sys.executable,
            "args": ["-I", "-m", "panepeer", action],
        }

    return {"hook": {"hooks": [command("hook")]}, "server": command("serve")}


def configure(action, dry=False):
    settings, global_file, receipt = locations()
    paths = [settings, global_file, receipt]
    if any(p.is_symlink() for p in paths):
        raise ValueError("Refusing to replace a symbolic link")
    original = [p.read_bytes() if p.exists() else None for p in paths]
    cfg, global_cfg, record = map(read, paths)
    hooks = cfg.get("hooks", {})
    servers = global_cfg.get("mcpServers", {})
    if (
        not isinstance(hooks, dict)
        or not isinstance(servers, dict)
        or any(not isinstance(hooks.get(e, []), list) for e in EVENTS)
    ):
        raise ValueError("Unexpected hooks or mcpServers format")
    expected = entries()
    if record and record.get("global") != str(global_file):
        raise ValueError("Claude configuration location changed")
    owned = record.get("entries", expected)
    present = {e: group(e, owned) in hooks.get(e, []) for e in EVENTS}
    present["mcp"] = servers.get("panepeer") == owned["server"]
    if action == "doctor":
        return {
            **present,
            "current": owned == expected,
            "receipt": bool(record),
            "hooks_enabled": not cfg.get("disableAllHooks", False),
        }
    remove = action == "uninstall"
    if remove and not record:
        return {"changes": []}
    if not remove and owned != expected:
        raise ValueError("Uninstall the previous interpreter configuration first")
    if "panepeer" in servers and not present["mcp"]:
        raise ValueError("Conflicting MCP entry. Review it before continuing")
    if not record:
        record = {
            "global": str(global_file),
            "entries": owned,
            "added": [],
            "missing": [
                k
                for k, v in [
                    ("settings", original[0]),
                    ("global", original[1]),
                    ("hooks", cfg.get("hooks")),
                    ("mcpServers", global_cfg.get("mcpServers")),
                ]
                if v is None
            ]
            + [e for e in EVENTS if e not in hooks],
        }
    for e in EVENTS:
        if e not in hooks and e not in record["missing"] and not remove:
            record["missing"].append(e)
    changes = []
    for key, exists in present.items():
        if remove and key not in record["added"]:
            continue
        if exists == remove:
            changes.append(("- " if remove else "+ ") + key)
            if key == "mcp":
                if remove:
                    del servers["panepeer"]
                else:
                    global_cfg.setdefault("mcpServers", servers)["panepeer"] = owned["server"]
            elif remove:
                hooks[key].remove(group(key, owned))
                if not hooks[key] and key in record["missing"]:
                    del hooks[key]
            else:
                cfg.setdefault("hooks", hooks).setdefault(key, []).append(group(key, owned))
            if not remove and key not in record["added"]:
                record["added"].append(key)
    if remove:
        for doc, k in ((cfg, "hooks"), (global_cfg, "mcpServers")):
            if k in record["missing"] and not doc.get(k):
                doc.pop(k, None)
    plan = {
        "changes": changes,
        "settings": str(settings),
        "global": str(global_file),
        "entries": owned,
    }
    if dry:
        return plan
    # Persist ownership before edits so an interrupted install is reversible.
    changeset = list(zip(paths, [cfg, global_cfg, record], ["settings", "global", "receipt"]))
    for i in (0, 1, 2) if remove else (2, 0, 1):
        path, doc, key = changeset[i]
        if (path.read_bytes() if path.exists() else None) != original[i]:
            raise ValueError("Config changed concurrently. Close Claude and retry")
        if remove and (key == "receipt" or (not doc and key in record["missing"])):
            path.unlink(missing_ok=True)
        elif doc != read(path):
            save(path, doc)
    return plan
