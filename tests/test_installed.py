"""Exercise the installed console script outside a source checkout."""

import json
import os
import shutil
import subprocess

import pytest


def test_installed_commands(tmp_path, monkeypatch):
    cli = shutil.which("panepeer")
    if not cli:
        pytest.skip("Requires an installed distribution")
    profile = tmp_path / "config with spaces"
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(profile))
    monkeypatch.setenv("PANEPEER_DIR", str(tmp_path / "test bus"))
    monkeypatch.delenv("PANEPEER_NAME", raising=False)
    monkeypatch.chdir(tmp_path)

    def run(*args):
        return subprocess.check_output([cli, *args], text=True, timeout=20)

    run("install")
    assert all(json.loads(run("doctor")).values())
    server = json.loads((profile / ".claude.json").read_text())["mcpServers"]["panepeer"]
    hooks = json.loads((profile / "settings.json").read_text())["hooks"]

    def launch(command, data, session):
        return json.loads(
            subprocess.check_output(
                [command["command"], *command["args"]],
                input=json.dumps(data) + "\n",
                text=True,
                timeout=20,
                env={**os.environ, "CLAUDE_CODE_SESSION_ID": session},
            )
        )

    for name in ("red", "blue"):
        request = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "id": 1,
            "params": {"name": "relay_register", "arguments": {"name": name}},
        }
        assert "content" in launch(server, request, name)["result"]
    request["params"] = {
        "name": "relay_send",
        "arguments": {"to": "blue", "message": "contract ready"},
    }
    assert "content" in launch(server, request, "red")["result"]
    for event in ("SessionStart", "UserPromptSubmit"):
        command = hooks[event][0]["hooks"][0]
        output = launch(command, {"hook_event_name": event, "session_id": "blue"}, "blue")
        assert "contract ready" in output["hookSpecificOutput"]["additionalContext"]
    run("uninstall")
    assert not list(profile.iterdir())
