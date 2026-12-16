"""Container HEALTHCHECK: `python -m app.healthcheck` exits 0 when /healthz answers 200.

The slim runtime image has no curl or wget (less to attack), so the check uses the standard
library. It only ever talks to the app inside the same container.
"""

from __future__ import annotations

import http.client
import os
import sys


def main() -> int:
    port = int(os.environ.get("PORT", "8080"))
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        conn.request("GET", "/healthz")
        return 0 if conn.getresponse().status == 200 else 1
    except OSError:
        return 1
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
