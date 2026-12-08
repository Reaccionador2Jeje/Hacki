"""Command-line entry point for the Hacki Python distribution."""

from __future__ import annotations

import argparse
import importlib.util
import platform
import sys


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hacki",
        description="Hacki AI: local-first model tools.",
    )
    from hacki import __version__

    parser.add_argument("--version", action="version", version=f"Hacki {__version__}")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("info", help="Show package and Python information.")
    subparsers.add_parser("doctor", help="Check optional model dependencies.")

    train = subparsers.add_parser("train", help="Train a model from a JSONL corpus.")
    train.add_argument("args", nargs=argparse.REMAINDER, help="Arguments forwarded to hacki.model.train")

    serve = subparsers.add_parser("serve", help="Start the local inference server.")
    serve.add_argument("args", nargs=argparse.REMAINDER, help="Arguments forwarded to hacki.runtime.server")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "info":
        from hacki import __version__

        print(f"Hacki {__version__}")
        print(f"Python {platform.python_version()}")
        print(platform.platform())
        return 0

    if args.command == "doctor":
        from hacki import __version__

        print(f"Hacki {__version__}")
        print(f"Python: {platform.python_version()}")
        if importlib.util.find_spec("torch") is None:
            print("PyTorch: not installed")
            print('Install model support with: python -m pip install "hacki[model]"')
            return 1
        import torch

        print(f"PyTorch: {torch.__version__}")
        print(f"Device: {'CUDA' if torch.cuda.is_available() else 'CPU'}")
        return 0

    if args.command == "train":
        from hacki.model.train import main as train_main

        sys.argv = ["hacki-train", *args.args]
        train_main()
        return 0

    if args.command == "serve":
        from hacki.runtime.server import main as serve_main

        sys.argv = ["hacki-serve", *args.args]
        serve_main()
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
