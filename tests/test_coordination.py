import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from panepeer import __version__
from panepeer.core import Relay
from panepeer.dashboard import render, snapshot
from panepeer.server import TOOLS, hook, invoke, schema


@pytest.fixture
def pair(tmp_path, monkeypatch):
    monkeypatch.setenv("PANEPEER_DIR", str(tmp_path))
    a, b = [Relay("claude:" + s) for s in ("api", "web")]
    a.call("register", name="api")
    b.call("register", name="web")
    return a, b


def test_inbox_count_includes_all_pages_without_reading_messages(pair):
    sender, reader = pair
    assert reader.call("inbox_count") == {"unread": 0}
    for i in range(12):
        sender.call("send", to="web", message=f"private {i}")
    assert reader.call("inbox_count") == {"unread": 12}
    page = reader.call("inbox")
    assert len(page) == 10
    for message in page:
        reader.call("ack", id=message["id"])
    assert reader.call("inbox_count") == {"unread": 2}


def test_deps(pair):
    a, b = pair
    first = a.call("task_add", title="API")
    second = a.call("task_add", title="UI", priority="high", depends=first["id"])
    assert b.call("task_list")[0] == second
    with pytest.raises(ValueError, match="dependencies"):
        b.call("task_claim", id=second["id"])
    a.call("task_claim", id=first["id"])
    a.call("task_done", id=first["id"])
    assert not b.call("task_claim", id=second["id"])["blocked_by"]
    with pytest.raises(ValueError):
        a.call("task_release", id=second["id"])
    assert b.call("task_release", id=second["id"])["status"] == "open"


@pytest.mark.parametrize("bad", [{"priority": "urgent"}, {"depends": "unknown"}])
def test_bad_task(pair, bad):
    with pytest.raises(ValueError):
        pair[0].call("task_add", title="x", **bad)


def test_abandoned_and_file_expiry(tmp_path):
    now = [0]
    a, b = [Relay(s, tmp_path, clock=lambda: now[0]) for s in ("api", "web")]
    a.call("register", name="api")
    b.call("register", name="web")
    key = a.call("task_add", title="crash")["id"]
    a.call("task_claim", id=key)
    file = str(tmp_path / "code.py")
    a.call("file_claim", path=file)
    with pytest.raises(ValueError):
        b.call("task_recover", id=key)
    now[0] = 301
    b.call("register", name="web")
    assert b.call("task_list")[0]["abandoned"]
    assert not snapshot(b)["files"]
    assert b.call("task_recover", id=key)["assignee"] == "web"
    a.call("register", name="api")
    with pytest.raises(ValueError):
        a.call("task_done", id=key)


def test_reserved_file_race(pair, tmp_path):
    def reserve(r):
        try:
            return r.call("file_claim", path=str(tmp_path / "shared"))["name"]
        except ValueError:
            return None

    with ThreadPoolExecutor(2) as pool:
        assert sum(bool(n) for n in pool.map(reserve, pair)) == 1


@pytest.mark.parametrize("tool", ["Edit", "MultiEdit", "Write", "NotebookEdit"])
def test_hook_blocks_collision(pair, tmp_path, tool):
    key = "notebook_path" if tool == "NotebookEdit" else "file_path"
    payload = {
        "session_id": "api",
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "cwd": str(tmp_path),
        "tool_input": {key: "folder/../test.py"},
    }
    assert hook(payload) == {}
    assert hook(payload) == {}
    payload["session_id"] = "web"
    assert hook(payload)["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert hook({**payload, "tool_name": "Bash"}) == {}
    path = str(tmp_path / "test.py")
    with pytest.raises(ValueError):
        pair[1].call("file_release", path=path)
    pair[0].call("file_release", path=path)
    assert hook(payload) == {}
    assert not Path(path).exists()


def test_handoff_and_summary(pair):
    a, b = pair
    fields = {
        "goal": "Port tests",
        "state": "ready",
        "files": "../../secret",
        "next_steps": "verify",
    }
    mid = a.call("handoff", to="web", **fields)["id"]
    assert b.call("handoffs")[0]["handoff"] == fields
    assert b.call("summary")["highlights"][0]["excerpt"] == "Port tests"
    b.call("ack", id=mid)
    assert not b.call("handoffs")
    assert b.call("search", query="port TESTS")["items"][0]["read"]
    with pytest.raises(ValueError):
        a.call("handoff", to="web", **{**fields, "state": " "})


def test_pages_and_dedup(pair):
    a, b = pair
    for i in range(12):
        a.call("send", to="web", message="Ready\n" + str(i))
    page = b.call("history")
    assert len(page["items"]) == 10
    assert len(b.call("history", before=page["before"])["items"]) == 2
    assert b.call("summary")["unread"] == 12
    assert len(b.call("summary")["highlights"]) == 1


@pytest.mark.parametrize("tail", [b'{"id":', b'{"ack":'])
def test_crash_tail(pair, tail):
    a, b = pair
    path = a.root / "mail-web.jsonl"
    a.call("send", to="web", message="first")
    with path.open("ab") as f:
        f.write(tail)
    a.call("send", to="web", message="second")
    assert [r["message"] for r in b.call("inbox")] == ["first", "second"]
    assert next(a.root.glob("*.partial")).read_bytes() == tail


def test_complete_tail(pair):
    a, b = pair
    a.call("send", to="web", message="last")
    path = a.root / "mail-web.jsonl"
    path.write_bytes(path.read_bytes().rstrip())
    assert len(b.call("inbox")) == 1
    assert path.read_bytes().endswith(b"\n")


def test_snapshot_no_message_leak(pair):
    a, b = pair
    a.call("send", to="web", message="secret")
    b.call("task_add", title="\x1b[2Jfake")
    data = snapshot(a)
    assert "secret" not in json.dumps(data)
    assert data["sessions"][1]["unread"] == 1
    assert snapshot(a, True)["messages"] == []
    assert "secret" in render(snapshot(b, True))
    assert "\x1b" not in render(data)


def test_setup(tmp_path, monkeypatch, capsys):
    from panepeer.cli import main

    monkeypatch.setenv("PANEPEER_DIR", str(tmp_path / "bus"))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "profile"))
    monkeypatch.setattr(sys, "argv", ["panepeer", "setup"])
    monkeypatch.setattr("builtins.input", lambda prompt: "n")
    assert main() == 0 and not list(tmp_path.iterdir())
    monkeypatch.setattr("builtins.input", lambda prompt: "y")
    assert main() == 0 and (tmp_path / "profile/settings.json").is_file()


def test_mcp_optional(pair):
    data = invoke(
        pair[0], {"name": "relay_task_add", "arguments": {"title": "x", "priority": "high"}}
    )
    assert json.loads(data["content"][0]["text"])["data"]["priority"] == "high"
    assert len({schema(k)["name"] for k in TOOLS}) == 21
    with pytest.raises(ValueError):
        invoke(
            pair[0], {"name": "relay_task_add", "arguments": {"title": "x", "owner": "spoof"}}
        )


def test_plugin(tmp_path):
    base = Path(__file__).resolve().parents[1]
    plugin = json.loads((base / ".claude-plugin/plugin.json").read_text())
    assert plugin["version"] == __version__
    args = plugin["mcpServers"]["panepeer"]["args"]
    line = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    out = subprocess.check_output(
        [sys.executable, *[s.replace("\u0024{CLAUDE_PLUGIN_ROOT}", str(base)) for s in args]],
        text=True,
        input=line + "\n",
        cwd=tmp_path,
        env={**os.environ, "PANEPEER_DIR": str(tmp_path)},
    )
    assert len(json.loads(out)["result"]["tools"]) == 21
