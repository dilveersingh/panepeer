import argparse
import json
import os
import sys

from . import __version__
from .config import configure
from .core import Relay, data_dir, locked, validate
from .dashboard import dashboard
from .server import OPTIONAL, TOOLS, hook, serve


def main():
    parser = argparse.ArgumentParser(
        prog="panepeer", description="Mail and tasks for local sessions"
    )
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument(
        "--as", dest="identity", default=os.getenv("PANEPEER_NAME"), help="CLI mailbox name"
    )
    sub = parser.add_subparsers(dest="action", required=True)
    for name, (help_text, fields) in TOOLS.items():
        p = sub.add_parser(name.replace("_", "-"), help=help_text)
        for field in fields:
            p.add_argument(field)
        for field, meta in OPTIONAL.get(name, {}).items():
            p.add_argument("--" + field, choices=meta.get("enum"), help=meta.get("description"))
    dash = sub.add_parser(
        "dashboard", help="Live sessions, unread counts, tasks and file reservations"
    )
    dash.add_argument(
        "--previews", action="store_true", help="Show recent unread excerpts for your identity"
    )
    dash.add_argument("--once", action="store_true")
    dash.add_argument("--json", action="store_true")
    sub.add_parser("setup", help="Guided Claude Code setup")
    for action in ("install", "uninstall"):
        sub.add_parser(action).add_argument("--dry-run", action="store_true")
    for action in ("doctor", "serve", "hook"):
        sub.add_parser(action)
    args = parser.parse_args()
    action = args.action.replace("-", "_")
    try:
        if action == "dashboard":
            owner = "observer"
            if args.previews:
                if args.identity:
                    owner = "cli:" + validate(args.identity)
                elif os.getenv("CLAUDE_CODE_SESSION_ID"):
                    owner = "claude:" + os.environ["CLAUDE_CODE_SESSION_ID"]
                else:
                    raise ValueError("Use --as NAME to select a mailbox for previews")
            return dashboard(Relay(owner), args.once, args.json, args.previews)
        if action == "setup":
            print("PanePeer   /   Claude Code setup")
            print("1. Local bus", data_dir())
            print("2. Close Claude Code. Review the profile and commands below.")
            print(json.dumps(configure("install", True), indent=2))
            if input(
                "3. Install hooks and MCP in this profile? [y/N] "
            ).strip().lower() not in ("yes", "y"):
                print("No changes made.")
                return 0
            with locked(data_dir()):
                configure("install")
            print("Restart Claude Code. Ask it to use relay_register with a unique name.")
            print("Run panepeer dashboard in a second terminal.")
            action = "doctor"
        if action == "serve":
            return serve()
        if action == "hook":
            payload = json.load(sys.stdin.buffer)
            result = hook(payload) if isinstance(payload, dict) else {}
        elif action in ("install", "uninstall", "doctor"):
            if getattr(args, "dry_run", False) or action == "doctor":
                result = configure(action, True)
            else:
                with locked(data_dir()):
                    print(json.dumps(configure(action, True), indent=2), flush=True)
                    configure(action)
                    return 0
        else:
            identity = args.name if action == "register" else args.identity
            sid = os.getenv("CLAUDE_CODE_SESSION_ID")
            if identity:
                owner = "cli:" + validate(identity)
            elif sid:
                owner = "claude:" + sid
            elif action in ("list", "whoami"):
                owner = "anonymous"
            else:
                raise ValueError("Specify --as NAME before the command or set PANEPEER_NAME")
            result = Relay(owner).call(
                action,
                **{
                    k: getattr(args, k)
                    for k in TOOLS[action][1] + list(OPTIONAL.get(action, {}))
                    if getattr(args, k) is not None
                },
            )
        print(json.dumps(result))
        if action == "doctor" and not all(result.values()):
            return 1
        return 0
    except (ValueError, OSError, EOFError) as exc:
        print(f"panepeer: {exc}", file=sys.stderr)
        return 1
