"""Standalone launcher for the workspace-local LibreTranslate API server."""

from __future__ import annotations

import argparse
import sys

from src.config import configure_workspace_data_env, load_config


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    config = load_config()
    parser = argparse.ArgumentParser(
        description="Start or manage the local LibreTranslate translation server."
    )
    parser.add_argument(
        "--host",
        default=config.libretranslate_host,
        help=f"Host interface to bind (default: {config.libretranslate_host})",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=config.libretranslate_port,
        help=f"Port to listen on (default: {config.libretranslate_port})",
    )
    parser.add_argument(
        "--load-only",
        default=config.libretranslate_load_only,
        help=(
            "Comma-separated ISO language codes to load/install "
            f"(default: {config.libretranslate_load_only})"
        ),
    )
    parser.add_argument(
        "--update-models",
        action="store_true",
        help="Check and update language models before starting.",
    )
    parser.add_argument(
        "--install-only",
        action="store_true",
        help="Download/verify language models for --load-only and exit without starting the HTTP server.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    # Configure workspace-local data directories before importing libretranslate/argostranslate.
    data_paths = configure_workspace_data_env()
    args = parse_args(argv)
    lang_codes = [code.strip() for code in args.load_only.split(",") if code.strip()]

    print(f"Workspace model storage: {data_paths['argos_packages_dir']}")
    print(f"Configured languages: {', '.join(lang_codes)}")

    if args.install_only:
        from libretranslate.init import boot

        boot(load_only=lang_codes, update_models=args.update_models)
        print("Model installation check complete.")
        return 0

    lt_argv = [
        "libretranslate",
        "--host",
        args.host,
        "--port",
        str(args.port),
        "--load-only",
        ",".join(lang_codes),
    ]
    if args.update_models:
        lt_argv.append("--update-models")

    sys.argv = lt_argv
    from libretranslate.main import main as libretranslate_main

    libretranslate_main()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
