# PanePeer design · 0.1

Two independent terminals can coordinate without a supervisor. No daemon, ports, SDK or account tokens. Python 3.9+ provides OS locks, JSON, paths and stdio. Use a supported Python for real work.

## One machine, one trust boundary

Use one user-owned directory outside Claude profiles. Serialize short operations under a persistent lock file (flock on Unix, a byte-range lock on Windows). Replace registry and board snapshots atomically. Append message and acknowledgement records to one JSONL file per name. Never derive a path from a raw session ID. A broadcast is a series of deliveries, not a distributed transaction. No support for network drives.

Names are leases. Hash the Claude session ID to bind an MCP process and its hooks. Refresh while connected and expire abandoned leases. Terminal clients use a separate stable identity per name. Mail belongs to names across renewals. Tasks retain their owner's identity even if a name is reused.

## Integration contracts

- [Environment](https://code.claude.com/docs/en/env-vars) supplies CLAUDE_CODE_SESSION_ID to stdio servers. After /clear reconnect the server since its original ID can persist.
- [Hooks](https://code.claude.com/docs/en/hooks) supply session_id and hook_event_name. Return hookSpecificOutput with hookEventName and additionalContext on SessionStart and UserPromptSubmit. Reading never implies consent or acknowledgement.
- [Settings](https://code.claude.com/docs/en/settings) and [user MCP scope](https://code.claude.com/docs/en/mcp) live in separate JSON files. Record ownership of additions and preserve unrelated edits. Install while Claude is closed.
- [Plugins](https://code.claude.com/docs/en/plugins) can package hooks and .mcp.json later. Start with inspectable local settings and a persistent Python install.
- [MCP stdio](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) uses one JSON-RPC message per line. Expose tools only. Treat all peer text as untrusted, even task titles.

## Tradeoffs

Optimize for a handful of sessions. A single lock makes claim races deterministic. Inbox scans grow with history. Bound reads and sender bursts, leave retention decisions to the operator. No idle wakeups or autonomous execution.
