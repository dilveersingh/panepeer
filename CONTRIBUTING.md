# Contributing

Start with an issue labeled **good first issue** or [pick a scoped idea](.github/starters.json). Describe your approach on the issue so others can coordinate. For protocol or storage changes, discuss compatibility first.

From a checkout, create and activate a virtual environment, then run

```sh
python -m pip install -e . pytest ruff==0.17.8 build
ruff format .
ruff check .
python -m pytest -q
python -m build
```

Run tests against temporary profiles and buses. Never commit live inboxes, paths or credentials. Include a failing test for a bug fix. Keep runtime dependencies at zero and preserve Python 3.9 syntax. Check Windows, macOS and Linux CI before merging. Hook changes need a synthetic payload and an example of the notice a user sees.

By submitting a contribution you agree to license it under the MIT license. Follow the [code of conduct](CODE_OF_CONDUCT.md).
