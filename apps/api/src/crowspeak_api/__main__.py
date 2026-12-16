"""`uv run python -m crowspeak_api`: serve on localhost:8000."""

from __future__ import annotations

import logging
import os
from pathlib import Path

import uvicorn
from crowspeak_engine import speaker_selector_from_env
from dotenv import load_dotenv

from .app import create_app
from .config import allowed_origins, build_providers

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    load_dotenv(ENV_FILE)
    try:
        providers = build_providers(os.environ)
    except ValueError as e:
        raise SystemExit(f"crowspeak-api: {e}") from None
    log = logging.getLogger("crowspeak_api")
    for job, provider in providers.jobs.items():
        log.info("%s: %s", job, provider.describe())
    selector = speaker_selector_from_env()
    log.info("group speaker selector: %s", "Jev (TypeSafe)" if selector else "rules")
    app = create_app(providers, allowed_origins(os.environ), selector)
    # Localhost only: there is no auth, and every message spends the configured API key.
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("PORT") or 8000))


if __name__ == "__main__":
    main()
