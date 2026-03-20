"""Pytest configuration for plugman tests."""

import pytest
import tempfile
import shutil
from pathlib import Path


@pytest.fixture
def temp_dir():
    """Create a temporary directory for testing."""
    temp_path = tempfile.mkdtemp()
    yield Path(temp_path)
    shutil.rmtree(temp_path, ignore_errors=True)


@pytest.fixture
def plugin_manager(temp_dir):
    """Create a PluginManager instance with temporary directories."""
    from plugman.core import PluginManager
    
    plugins_dir = temp_dir / "plugins"
    config_dir = temp_dir / "config"
    
    return PluginManager(plugins_dir=str(plugins_dir), config_dir=str(config_dir))


@pytest.fixture
def sample_plugin_data():
    """Sample plugin data for testing."""
    return {
        "name": "test-plugin",
        "version": "1.0.0",
        "description": "A test plugin",
        "author": "Test Author",
        "author_email": "test@example.com",
        "dependencies": ["requests>=2.0.0"],
        "entry_point": "test_plugin.cli:main",
        "enabled": False,
        "installed": False,
    }


@pytest.fixture
def sample_plugin(sample_plugin_data):
    """Create a sample Plugin instance."""
    from plugman.core import Plugin
    return Plugin.from_dict(sample_plugin_data)


@pytest.fixture
def mock_plugin_dir(temp_dir):
    """Create a mock plugin directory structure."""
    plugin_dir = temp_dir / "mock_plugin"
    plugin_dir.mkdir()
    
    # Create __init__.py
    init_content = '''"""Mock plugin for testing."""

__version__ = "0.1.0"

__plugman__ = {
    "entry_point": "mock_plugin.cli:main",
    "dependencies": [],
    "author": "Mock Author",
    "commands": {
        "mock-hello": {
            "function": "mock_plugin.commands:hello",
            "help": "Say hello from mock plugin"
        }
    }
}
'''
    (plugin_dir / "__init__.py").write_text(init_content)
    
    # Create cli module
    (plugin_dir / "cli.py").write_text('"""Mock plugin CLI."""\n\ndef main():\n    print("Mock plugin main")\n')
    
    # Create commands module
    (plugin_dir / "commands.py").write_text('"""Mock plugin commands."""\n\nimport click\n\ndef hello():\n    """Say hello from mock plugin."""\n    click.echo("Hello from mock plugin!")\n')
    
    return temp_dir
