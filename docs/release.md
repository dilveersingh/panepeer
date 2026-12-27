## PanePeer 0.2.0

Coordinate independent Claude Code terminals with 20 MCP tools, structured handoffs, a searchable inbox, local summaries, priority tasks and file reservations. The VS Code extension displays sessions, unread counts and active reservations. The terminal dashboard can opt into message previews.

[Interactive guide](https://dilveersingh.github.io/panepeer/) · [Starter issues](https://github.com/dilveersingh/panepeer/contribute) · [Discussions](https://github.com/dilveersingh/panepeer/discussions)

Run `claude plugin install panepeer --marketplace dilveersingh/panepeer` with Python on PATH. For the dashboard, install the wheel with `pipx install ./panepeer-0.2.0-py3-none-any.whl`. For a direct settings installation use `panepeer setup` instead of the plugin.

Install the attached VSIX from the VS Code Extensions menu using **Install from VSIX**. The extension requires the CLI on PATH.

Upgrading from 0.1? Close clients, back up the bus, upgrade the CLI and rerun `panepeer install` for the new pre-edit hook. Uninstall existing profile integrations before switching to the plugin. Keep all clients on the same version. File reservations cover registered Claude sessions using supported tools. Peer text is untrusted. Review SECURITY.md before sharing a bus.
