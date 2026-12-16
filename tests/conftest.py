"""Settings for all tests (pytest loads this file by itself, before the tests).

The tests run on all CPU cores at once (pytest-xdist, see pyproject.toml). Each
worker gets its own Manim media folder: in a shared one, two workers would write
the same LaTeX file at the same time and read it half written.
"""

import os

from manim import config

# "gw0", "gw1", ... for each worker; not set when the tests run one by one (pytest -n 0)
worker = os.environ.get("PYTEST_XDIST_WORKER")
if worker:
    config.media_dir = os.path.join("media", f"tests_{worker}")
