## PanePeer 0.1.0

Two terminals can exchange messages and claim work on one machine without running a service. Includes 11 MCP tools, Claude Code context hooks, a standalone CLI and a reversible installer.

Install the attached wheel with `pipx install ./panepeer-0.1.0-py3-none-any.whl`, then run `panepeer install --dry-run`. Review SECURITY.md before sharing a bus. Messages persist in plaintext. This release has no remote transport or idle wakeups.
