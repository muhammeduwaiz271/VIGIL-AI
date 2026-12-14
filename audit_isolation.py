"""Isolate tests from real per-user history and any phone listener."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from sos import Vault


@contextmanager
def isolated():
    with TemporaryDirectory() as folder:
        with patch("sos_ui.Vault",return_value=Vault(Path(folder)/"test.dat")), \
                patch("sos_ui.siren"), patch("dashboard.Bridge",side_effect=AssertionError("Test only")):
            yield
