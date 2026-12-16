"""Create the database schema: `python -m app.initdb`.

Runs as the one-shot `db-init` service in docker compose before the web server starts (in the
planned Kubernetes deployment, future work: an init container). It needs only the DB_*
variables, not SECRET_KEY. Safe to run from several containers at once: a PostgreSQL advisory
lock serialises the CREATE TABLE statements.
"""

from __future__ import annotations

import logging
import os
import sys

from app.config import ConfigError, database_url
from app.db import create_schema, make_engine, wait_for_db
from app.logging_setup import configure_logging


def main() -> int:
    configure_logging()
    log = logging.getLogger("securenotes.initdb")
    try:
        engine = make_engine(database_url(dict(os.environ)))
    except ConfigError as exc:
        log.error("configuration error: %s", exc)
        return 2
    wait_for_db(engine, timeout_s=120)
    create_schema(engine)
    engine.dispose()
    log.info("database schema is ready")
    return 0


if __name__ == "__main__":
    sys.exit(main())
