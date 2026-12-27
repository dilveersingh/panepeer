"""Run the bundled package in isolated mode without relying on the working directory."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from panepeer.cli import main  # noqa: E402

raise SystemExit(main())
