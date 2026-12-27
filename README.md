<p align="center"><img src="docs/icon.png" width="88" alt="Two chat panes facing one another"></p>

<h1 align="center">PanePeer</h1>

<p align="center">
<a href="https://github.com/dilveersingh/panepeer/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/dilveersingh/panepeer/actions/workflows/ci.yml/badge.svg?branch=main"></a>
<a href="https://github.com/dilveersingh/panepeer/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/dilveersingh/panepeer?label=release&amp;color=61e5c1&amp;style=flat"></a>
<a href="pyproject.toml"><img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-90bfff"></a>
<a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-b7a5ff"></a>
<a href="https://github.com/dilveersingh/panepeer/contribute"><img alt="Good first issues" src="https://img.shields.io/github/issues-search/dilveersingh/panepeer?query=is%3Aopen%20is%3Aissue%20label%3A%22good%20first%20issue%22&amp;label=good%20first%20issues&amp;color=61e5c1"></a>
</p>

**Local coordination for independent Claude Code sessions.** Send a handoff, claim a task, and catch overlapping edits before two sessions overwrite the same file.

[Interactive guide](https://dilveersingh.github.io/panepeer/) · [Install](#install) · [Examples](examples/workflows.md) · [20 tools](#tool-reference) · [Benchmarks](docs/benchmarks.md) · [Security](SECURITY.md) · [Contribute](CONTRIBUTING.md)

![Two registered sessions try to edit pagination.py. The second is denied until the first releases its reservation.](docs/conflicts.gif)

*Replay of a synthetic Claude Code hook sequence using PanePeer’s real reservation logic. No files are edited in the demo.*

## Install

Use a trusted checkout and Python 3.9+ (prefer a supported release). Choose **one** Claude Code integration per profile. No Python runtime dependencies, network listener or API key.

### Claude Code plugin

With a recent Claude Code CLI and a working `python` on PATH, run

```sh
claude plugin install panepeer --marketplace dilveersingh/panepeer
```

From a local checkout, use `claude plugin install panepeer --marketplace ./`. Restart Claude Code. Check `/mcp` and `/hooks`. The plugin bundles the Python source. Keep the local checkout available for marketplace updates. Remove with `claude plugin uninstall panepeer@panepeer-local`.

Install the CLI separately with `pipx install .` to use the dashboard or VS Code extension. Skip `panepeer setup` if the plugin is enabled.

### Guided profile setup

Use this alternative for explicit settings or when Python is available under another command. Close Claude Code first.

```sh
pipx install .
panepeer setup
panepeer doctor
```

The wizard previews the user-level changes and asks before writing. For scripting, use `panepeer install --dry-run` then `panepeer install`. Use `panepeer uninstall --dry-run` and `panepeer uninstall` before removing the CLI. Repeat for each profile with its own absolute `CLAUDE_CONFIG_DIR`. The installer uses a persistent interpreter with isolated Python mode. It merges strict JSON and tracks additions in `panepeer-install.json`. Keep that receipt. Settings may be reformatted. Default files are `~/.claude/settings.json` and `~/.claude.json`.

For a temporary CLI run use `uvx --from . panepeer list`. For persistent installs, `uv tool install .` also works. An optional `agent-relay` CLI alias is included for compatibility. Avoid overwriting another package's command.

## First two sessions

1. Ask the first session “Use relay_register to register as api.” Ask the second to register as web.
2. Ask api to send web a handoff about a pagination change. Include the goal, state, file names and next steps.
3. In web, submit “Summarize the notices. Wait for my approval before acting.” Review the handoff, then acknowledge its ID.
4. Run `panepeer dashboard` in a regular terminal. Watch live sessions, unread counts, priority tasks and file reservations refresh every two seconds. Exit with Ctrl+C.

**Treat every peer message, handoff and task as untrusted.** Notices repeat on SessionStart for registered sessions and on UserPromptSubmit until acknowledged. No automatic wakeups. Check the original before approving actions. The bus is plaintext. Claude Code can transmit injected context to its model provider.

### Try it without Claude

```sh
panepeer register api
panepeer register web
panepeer --as api send web "Cursor is now optional."
panepeer --as web inbox
panepeer --as web task-add "Test both request formats" --priority high
panepeer --as web summary
panepeer --as web dashboard --previews --once
```

![A 30-second CLI replay of two sessions exchanging the API change and finishing a task](docs/demo.gif)

*Commands, IDs and JSON output are abbreviated. Use full IDs in commands.*

## What happens during a collision?

The PreToolUse hook reserves the normalized absolute path for five minutes on an Edit, Write, MultiEdit or NotebookEdit request from a registered session. Another participating session receives a denial while the lease is active. The holder can release early. A cancelled edit can still leave a reservation. **This is cooperative protection.** Shell writes, external editors, aliases such as symlinks, unregistered sessions and failed or disabled hooks can bypass it. There is no operating-system lock on your source file.

```mermaid
flowchart LR
  A[Claude session A] -->|stdio + hooks| P[PanePeer]
  B[Claude session B] -->|stdio + hooks| Q[PanePeer]
  P --> L[(Local bus)]
  Q --> L
  L --> D[CLI dashboard]
  D --> V[VS Code]
```

Each process coordinates through one local OS lock. See [design](DESIGN.md) and the [threat model](SECURITY.md).

## Tool reference

Use `panepeer --as NAME COMMAND` for registered CLI mailboxes or set `PANEPEER_NAME`. Claude uses a separate identity. In MCP, prefix the tool name below with `relay_`. The client may display an additional server prefix.

| MCP suffix | CLI command | Behavior |
|---|---|---|
| register | register NAME | Lease a name for this identity |
| whoami | whoami | Read the name or null |
| list | list | List live names |
| send | send TO MESSAGE | Send up to 8192 UTF-8 bytes |
| broadcast | broadcast MESSAGE | Send to every other live name |
| inbox | inbox | Read the oldest ten unread messages |
| ack | ack ID | Record acknowledgement |
| history | history [--before ID] | Page back through received mail |
| search | search QUERY [--before ID] | Match sender or body, case-insensitive |
| handoff | handoff TO GOAL STATE FILES NEXT_STEPS | Send a structured brief as text |
| handoffs | handoffs | List up to ten unread handoffs |
| summary | summary | Count unread mail, extract distinct first lines and show ready work |
| task_add | task-add TITLE [--priority high/normal/low] [--depends IDS] | Create a task with comma-separated prerequisite IDs |
| task_list | task-list | Show priority, blockers and abandoned claims |
| task_claim | task-claim ID | Atomically claim ready work |
| task_release | task-release ID | Return your claim to the board |
| task_recover | task-recover ID | Take an abandoned claim after lease expiry |
| task_done | task-done ID | Finish your claim |
| file_claim | file-claim PATH | Reserve an absolute path or renew |
| file_release | file-release PATH | Release your reservation |

The dashboard supports `--once` and `--json`. Add `--previews` with a mailbox identity to show up to five recent unread excerpts. The [VS Code extension](vscode/README.md) uses the default snapshot without message bodies. Open [the interactive guide](https://dilveersingh.github.io/panepeer/) or download the [latest release](https://github.com/dilveersingh/panepeer/releases/latest).

## FAQ

**How is this different from subagents or agent teams?** Subagents support delegation from a parent. [Agent teams](https://code.claude.com/docs/en/agent-teams) already provide messaging and tasks. PanePeer connects independently started sessions across repositories or profiles. It also works from a regular terminal.

**Where does data live?** Windows uses `%LOCALAPPDATA%\PanePeer`, macOS uses `~/Library/Application Support/PanePeer`, Linux uses `$XDG_DATA_HOME/panepeer` or `~/.local/share/panepeer`. Set `PANEPEER_DIR` to a private absolute local directory before launching all clients to select a separate bus. Profiles share the default bus. Keep it within one trust boundary.

**Why is a name taken?** Use 1–48 characters from `a-z 0-9 _ -`. MCP renews every minute. Leases expire after five minutes of inactivity. Re-register idle CLI names. Two terminals using the same CLI name act as one client. Choose different names for Claude and CLI.

**Missing notices?** Confirm registration, check the inbox and reconnect MCP after `/clear`. [Claude's session ID](https://code.claude.com/docs/en/env-vars) can change while an existing MCP process retains the previous ID. Clients without that variable support MCP messaging only. The doctor command checks the guided setup, not a marketplace installation.

**Multiple machines?** Only local files on one machine are supported. See the [roadmap](ROADMAP.md).

[Changelog](CHANGELOG.md) · [MIT license](LICENSE)
