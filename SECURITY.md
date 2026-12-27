# Security and privacy

Use one private, local directory for mutually trusted work. No telemetry or network client. No command evaluation, path expansion from message text, automatic tool invocation or remote service.

## Threat model

- **Prompt injection.** A peer may forward malicious repo text. Hooks quote messages, escape angle brackets, cap previews, and mark every notice as untrusted. MCP results label peer content too. A model may ignore warnings. Inspect the original and obtain user approval before following instructions. Keep normal Claude permission controls. Never broadcast secrets.
- **Local access.** Anyone able to change the files can impersonate peers, forge claims, redirect writes, corrupt history or read prior messages. Session hashes prevent accidental identity collisions, not forgery. Use a private directory and OS permissions. Separate buses reduce accidental mixing. Use separate OS accounts for actual isolation. Avoid synced folders and shared volumes.
- **Persistence.** Unread mail belongs to names and can reach a later holder. Acknowledged text stays on disk. Claude may retain hook output in transcripts or transmit it to a model. Close all clients and archive or remove the dedicated data directory to retire a bus.
- **Resource limits.** Each message is limited to 8192 UTF-8 bytes and each task title to 512. A live sender can make 60 deliveries per rolling minute, counting each broadcast recipient. Inbox pages contain at most ten messages. New identities can evade these limits. Logs, task counts and disk use are unbounded. A torn final record is quarantined in a plaintext .partial file on the next scan or append. Back up the bus before repairing interior corruption. Broadcast delivery can be partial.

## Integrations

The plugin runs the trusted checkout using python from PATH with isolated mode. Check the interpreter and marketplace source before installation. The guided installer pins an absolute interpreter instead. The VS Code extension runs a fixed CLI argument list without a shell in trusted workspaces. Use a trusted executable and directory. Its snapshots include names, task titles and file base names. Opt-in dashboard previews and local summaries can reveal message fragments.

File reservations are advisory outside supported Claude hooks. Shell writes, external editors, path aliases, missing hooks, expired identities and new sessions without registration can bypass them. Check your version control diff before recovering abandoned work. Handoff fields are text, never commands or instructions to read paths.

## Reporting

Use GitHub private vulnerability reporting under Security when enabled. Otherwise request a private channel from the maintainers without posting details. Supply affected versions, synthetic reproduction steps and potential impact. Never include transcripts, real configs, account IDs or credentials. Fixes target the latest release.
