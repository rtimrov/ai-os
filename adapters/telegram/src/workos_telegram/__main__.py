"""Polling entrypoint. Importing it does not open a network connection."""

from __future__ import annotations

import sys


def main() -> int:
    try:
        from workos_telegram.bot_app import run
    except ImportError as exc:
        print(
            "The reference adapter needs python-telegram-bot and python-dotenv. "
            f"Import failed: {exc}",
            file=sys.stderr,
        )
        return 1
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
