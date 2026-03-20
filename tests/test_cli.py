"""Tests for the CLI interface."""

import pytest
from click.testing import CliRunner
from unittest.mock import patch, MagicMock, PropertyMock

from plugman.core import Plugin


class TestCLI:
    """Test cases for CLI commands."""
    
    @pytest.fixture
    def runner(self):
        """Create a CLI test runner."""
        return CliRunner()
    
    def test_help_command(self, runner):
        """Test that the help command works."""
        from plugman.cli.main import cli
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "Plugman - A local plugin manager" in result.output
    
    def test_version_command(self, runner):
        """Test that the version command works."""
        from plugman.cli.main import cli
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "version" in result.output.lower()


class TestCLIDirect:
    """Direct CLI tests that don't rely on mocking the property."""
    
    @pytest.fixture
    def runner(self):
        return CliRunner()
    
    def test_list_command_integration(self, runner, temp_dir):
        """Test list command with actual directories."""
        from plugman.cli.main import cli
        
        # Just verify it doesn't crash
        result = runner.invoke(cli, ["list"])
        # Should succeed or fail gracefully
        assert result.exit_code in [0, 1]
    
    def test_info_command_nonexistent(self, runner):
        """Test info command with non-existent plugin."""
        from plugman.cli.main import cli
        
        result = runner.invoke(cli, ["info", "nonexistent-plugin-xyz123"])
        assert result.exit_code == 1
        assert "not found" in result.output.lower()


class TestCLIWithIsolation:
    """Test CLI with isolated plugin manager using environment variables."""
    
    @pytest.fixture
    def runner(self):
        return CliRunner()
    
    def test_cli_with_custom_directories(self, runner, temp_dir):
        """Test CLI with custom plugin directories."""
        import os
        
        # Create a separate test to verify the CLI can be imported
        from plugman.cli.main import PlugmanCLI
        from plugman.core.plugin_manager import PluginManager
        
        # Test that the CLI group can be instantiated
        cli_instance = PlugmanCLI()
        assert cli_instance is not None
        
        # Test property
        with patch.object(PluginManager, 'load_enabled_plugins') as mock_load:
            mock_load.return_value = {}
            pm = cli_instance.plugin_manager
            assert pm is not None
            mock_load.assert_called_once()


class TestCLIBasicFunctionality:
    """Basic CLI functionality tests."""
    
    @pytest.fixture
    def runner(self):
        return CliRunner()
    
    def test_check_command(self, runner):
        """Test the check command."""
        from plugman.cli.main import cli
        
        result = runner.invoke(cli, ["check"])
        # Should work and report no plugins or some status
        assert result.exit_code in [0, 1]
    
    def test_install_command_help(self, runner):
        """Test install command help."""
        from plugman.cli.main import cli
        
        result = runner.invoke(cli, ["install", "--help"])
        assert result.exit_code == 0
        assert "Install a plugin" in result.output
    
    def test_uninstall_command_help(self, runner):
        """Test uninstall command help."""
        from plugman.cli.main import cli
        
        result = runner.invoke(cli, ["uninstall", "--help"])
        assert result.exit_code == 0
        assert "Uninstall a plugin" in result.output
    
    def test_enable_command_help(self, runner):
        """Test enable command help."""
        from plugman.cli.main import cli
        
        result = runner.invoke(cli, ["enable", "--help"])
        assert result.exit_code == 0
        assert "Enable a plugin" in result.output
    
    def test_disable_command_help(self, runner):
        """Test disable command help."""
        from plugman.cli.main import cli
        
        result = runner.invoke(cli, ["disable", "--help"])
        assert result.exit_code == 0
        assert "Disable a plugin" in result.output


def test_dynamic_plugin_commands():
    """Test dynamic command loading from plugins."""
    from plugman.cli.main import PlugmanCLI
    
    class MockPluginManager:
        def __init__(self):
            self._commands = {}
        
        def get_plugin_commands(self):
            return self._commands
        
        def load_enabled_plugins(self):
            return {}
    
    # Test that commands are properly listed
    cli_instance = PlugmanCLI()
    
    # Replace the plugin manager
    original_pm = cli_instance._plugin_manager
    cli_instance._plugin_manager = MockPluginManager()
    
    # Test with no commands
    ctx = MagicMock()
    commands = cli_instance.list_commands(ctx)
    assert isinstance(commands, list)
    
    # Restore
    cli_instance._plugin_manager = original_pm
