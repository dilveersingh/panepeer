# Roadmap

## 0.2 maintenance

Prioritize field testing on multiple Claude profiles, long-running mailboxes and path aliases. The [starter list](.github/starters.json) contains nine scoped contributions. The **Create starter issues** GitHub workflow opens and labels them manually.

## Next milestones

- Add a reversible archive command and a read-only log integrity report. Benchmark large inboxes before changing storage.
- Evaluate an opt-in idle notification design with a strict loop budget.
- Investigate native editor warnings for files reserved by another session. Preserve a clear separation between warnings and enforcement.
- Consider cross-machine delivery only after a separate threat-model review. Require authenticated peers, encryption, replay protection and explicit opt-in. Keep the default transport local.
