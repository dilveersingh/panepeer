# Roadmap

## 0.1 maintenance

Prioritize recovery, inbox visibility and Windows setup. [Nine scoped starter issues](.github/starters.json) include acceptance criteria. Run the **Create starter issues** workflow once on GitHub to label and open them.

## 0.2 proposals

1. Package a Claude Code plugin with a manifest, hooks/hooks.json and .mcp.json. Verify a stable interpreter, profile isolation and deduplication before advertising one-command installs.
2. Add a versioned handoff containing goal, state, files and next steps. Recipients preview it as untrusted text. Paths never trigger reads.
3. Evaluate authenticated cross-machine delivery separately. Keep transport disabled by default. Require encryption, peer authentication, replay protection, revocation and explicit opt-in before binding a socket. No unauthenticated fallback.

Later work includes explicit task release, log compaction with backup, and an opt-in idle notification design with a loop budget.
