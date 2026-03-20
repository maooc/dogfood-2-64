"""Test configuration and fixtures."""

import pytest
from pathlib import Path
import tempfile
import shutil


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    tmpdir = Path(tempfile.mkdtemp())
    yield tmpdir
    shutil.rmtree(tmpdir, ignore_errors=True)


@pytest.fixture
def plugins_dir(temp_dir):
    """Create a plugins directory."""
    pdir = temp_dir / "plugins"
    pdir.mkdir(parents=True, exist_ok=True)
    return pdir
