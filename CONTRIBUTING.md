# Contributing

Start with an issue labeled **good first issue** or [pick a scoped idea](.github/starters.json). Describe your approach on the issue so others can coordinate. For protocol or storage changes, discuss compatibility first.

Use Node 22 or newer for editor tests. From a checkout, create and activate a virtual environment, then run

```sh
python -m pip install -e . pytest ruff==0.17.8 build
ruff format .
ruff check .
python -m pytest -q
node --test scripts/editor.test.js
python -m build
```

Run tests against temporary profiles and buses. Never commit live inboxes, paths or credentials. Include a failing test for a bug fix. Keep runtime dependencies at zero and preserve Python 3.9 syntax. Check Windows, macOS and Linux CI before merging. Hook changes need a synthetic payload and an example of the notice a user sees.

By submitting a contribution you agree to license it under the MIT license. Follow the [code of conduct](CODE_OF_CONDUCT.md).

## Development map

- Core state lives in panepeer/core.py, board.py and journal.py. Add MCP arguments to server.py so the CLI and MCP schemas stay aligned.
- Match version updates in pyproject.toml, panepeer/__init__.py, .claude-plugin/plugin.json and vscode/package.json.
- Validate with `claude plugin validate ./ --strict` and `claude plugin validate .claude-plugin/plugin.json --strict`. Use an isolated Claude profile for install tests.
- Serve the docs locally from the checkout with `python -m http.server 8000 --bind 127.0.0.1 --directory docs` or open docs/index.html directly. Confirm the reference matches the CLI.
- See vscode/README.md for extension packaging. Run `python -m scripts.benchmark` for storage measurements.
