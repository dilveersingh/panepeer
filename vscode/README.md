# PanePeer for VS Code

Install the PanePeer 0.2 CLI first. Install the VSIX from Extensions → … → Install from VSIX, then open a trusted local workspace. Click the status bar counts to filter sessions, tasks and file reservations. The editor reads the board every 15 seconds using `panepeer dashboard --json`. It never sends messages or edits files.

If the warning icon appears, set `panepeer.executable` to the full executable path in User Settings. On Windows use the .exe launcher. Configure `panepeer.pollSeconds` to adjust the interval. Restart VS Code after changing PANEPEER_DIR. No editor-side write blocking. The Claude Code hook enforces cooperative reservations.

Run `node --test scripts/editor.test.js` from the repository root. To build from this folder, use `vsce package --no-dependencies --allow-missing-repository`.
