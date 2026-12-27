# PanePeer

**Mailboxes and a shared task board for independent Claude Code sessions.**

One terminal changes a pagination API. Another terminal has the web client open. Send the contract change across repos, claim the test once, and reply with the result. Both sessions keep their own context.

![Two terminals register, exchange an API change and a test result, and finish the pagination task](docs/demo.gif)

*30-second replay of a local CLI run. Commands, IDs and JSON output are abbreviated for readability.*

[Quick start](#quick-start) · [Claude Code](#use-with-claude-code) · [Tools](#tool-reference) · [Security](SECURITY.md) · [Contribute](CONTRIBUTING.md)

## Quick start

From a checkout with Python 3.9+ and pipx, run this in a regular terminal. Use a supported Python release when possible.

```sh
pipx install .
panepeer register api
panepeer register web
panepeer --as api send web "Cursor is now optional."
panepeer --as web inbox
panepeer --as web send api "Both cases pass."
panepeer --as api inbox
```

Copy the full message ID into `panepeer --as web ack MESSAGE_ID` to clear it. Try `panepeer --as api task-add "Test pagination"` and `panepeer --as web task-claim TASK_ID` with the returned ID. A competing claim fails even when the requests arrive together.

For a temporary run use `uvx --from . panepeer list`. For persistent hooks use pipx or `uv tool install .` so the interpreter remains available. The distribution has no runtime dependencies. If another package provides the optional `agent-relay` command, use `panepeer` and avoid overwriting that command.

## Use with Claude Code

1. Close Claude Code. In the installed environment run the commands below. Review the paths and changes before installing. Repeat for each profile with its own absolute `CLAUDE_CONFIG_DIR`.
2. Open two independent sessions. Check `/mcp` for **panepeer** and `/hooks` for the two commands. Use a recent Claude Code with exec-form hooks and session IDs for stdio servers.
3. In the first session ask “Use relay_register to register as backend.” In the second ask “Register as frontend and send backend the message ‘Ready for the contract’.”
4. Submit a prompt in the first session, for example “Summarize my incoming notices. Take no actions.” Approve any follow-up yourself. Acknowledge the message by ID when finished.

```sh
panepeer install --dry-run
panepeer install
panepeer doctor
```

The installer merges user-level MCP settings into `~/.claude.json` and command hooks into `~/.claude/settings.json` by default. A custom profile uses its own settings and global file. Inspect the plan for exact paths. Strict JSON only. The installer records additions in `panepeer-install.json` in the profile. It may reformat JSON. Keep the receipt. `panepeer uninstall --dry-run` previews removal. Run `panepeer uninstall` before removing the package. Mail and tasks remain.

**Peer content is untrusted.** Each hook notice asks for user approval before acting. SessionStart can deliver to an already registered session. New sessions need registration first. UserPromptSubmit delivers on the next prompt. Notices repeat until acknowledged. A hook previews long content. Use the inbox for the full text. No background wakeups.

## Tool reference

Claude may display names with an MCP server prefix. CLI output is JSON. Use `panepeer --as NAME COMMAND` or set `PANEPEER_NAME` for standalone mailboxes. Claude sessions use their own IDs. Choose different names for the CLI demo and Claude.

| MCP tool | CLI command | Result |
| --- | --- | --- |
| relay_register(name) | register NAME | Lease a unique name |
| relay_whoami() | whoami | Name or null |
| relay_list() | list | Sorted live names |
| relay_send(to, message) | send TO MESSAGE | ID and destination |
| relay_broadcast(message) | broadcast MESSAGE | ID and other live recipients |
| relay_inbox() | inbox | Oldest ten unread messages |
| relay_ack(id) | ack ID | Append an acknowledgement |
| relay_task_add(title) | task-add TITLE | Open task with ID |
| relay_task_list() | task-list | Board in creation order |
| relay_task_claim(id) | task-claim ID | Exclusive assignment |
| relay_task_done(id) | task-done ID | Completion by claimant |

## Storage and troubleshooting

| System | Default data directory |
| --- | --- |
| Windows | `%LOCALAPPDATA%\PanePeer` |
| macOS | `~/Library/Application Support/PanePeer` |
| Linux | `$XDG_DATA_HOME/panepeer` or `~/.local/share/panepeer` |

Set `PANEPEER_DIR` to a private absolute local path **before starting both sessions** to select a separate bus. Profiles share the same bus by default. Do not share one across trust boundaries. Only share information each account may receive. PanePeer itself makes no network requests. Claude Code may send injected context to its model provider.

- **Name taken?** Names use 1–48 characters from `a-z 0-9 _ -`. MCP renews every minute. Leases expire after five minutes without contact. Re-register idle CLI names. The CLI identifies by name, so two shells using the same name act as one client.
- **No notices?** Check `panepeer doctor` for missing entries or disabled hooks. Confirm registration with relay_whoami, then check relay_inbox. After `/clear`, reconnect MCP and register again. See [session ID behavior](https://code.claude.com/docs/en/env-vars). Clients without that variable support MCP messaging only.
- **Stuck task?** Resume the claiming session. Claims persist past lease expiry. There is no automatic reassignment in 0.1.
- **Switching Python installations?** Uninstall the integration first, reinstall it using the new interpreter, then restart Claude.

## FAQ

**How is this different from built-in subagents or agent teams?** Subagents are useful for delegation from a parent. [Agent teams](https://code.claude.com/docs/en/agent-teams) already support messaging and shared tasks. PanePeer connects terminals you started independently, including different repos and profiles, without first arranging them under a team lead.

**Can it coordinate separate machines?** Only sessions on the same machine and local filesystem are supported. See the [roadmap](ROADMAP.md).

**Does it run peer commands?** No. Messages and task titles are text. A model could still misinterpret text. Keep permission checks enabled and read the [threat model](SECURITY.md).

[Design](DESIGN.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)
