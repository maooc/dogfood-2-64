"""Tests for plugman CLI."""

import pytest
from pathlib import Path
import tempfile
import yaml
from click.testing import CliRunner

from plugman.cli import cli
from plugman.core.manager import PluginManager


class TestCLI:
    """Tests for plugman CLI commands."""
    
    @pytest.fixture
    def runner(self):
        """Create a CLI test runner."""
        return CliRunner()
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)
    
    @pytest.fixture
    def sample_plugin(self, temp_dir):
        """Create a sample plugin directory."""
        plugin_dir = temp_dir / "cli-test-plugin"
        plugin_dir.mkdir()
        
        plugin_yaml = plugin_dir / "plugin.yaml"
        plugin_yaml.write_text(yaml.dump({
            "name": "cli-test-plugin",
            "version": "1.0.0",
            "description": "CLI test plugin",
            "author": "Test Author",
            "entry_point": "main.py:main",
            "dependencies": [],
        }))
        
        main_py = plugin_dir / "main.py"
        main_py.write_text("""
import click

@click.command()
def main():
    click.echo("Hello from CLI test plugin")
""")
        
        return plugin_dir
    
    def test_version(self, runner):
        """Test --version flag."""
        result = runner.invoke(cli, ["--version"])
        
        assert result.exit_code == 0
        assert "plugman" in result.output
    
    def test_help(self, runner):
        """Test --help flag."""
        result = runner.invoke(cli, ["--help"])
        
        assert result.exit_code == 0
        assert "Plugman" in result.output
        assert "install" in result.output
        assert "uninstall" in result.output
    
    def test_install_command(self, runner, temp_dir, sample_plugin):
        """Test install command."""
        plugins_dir = temp_dir / "plugins"
        
        result = runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "install", str(sample_plugin)],
        )
        
        assert result.exit_code == 0
        assert "cli-test-plugin" in result.output
        assert "installed successfully" in result.output
    
    def test_install_with_enable(self, runner, temp_dir, sample_plugin):
        """Test install command with --enable flag."""
        plugins_dir = temp_dir / "plugins"
        
        result = runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "install", "-e", str(sample_plugin)],
        )
        
        assert result.exit_code == 0
        assert "enabled" in result.output
    
    def test_install_nonexistent(self, runner, temp_dir):
        """Test install command with nonexistent path."""
        plugins_dir = temp_dir / "plugins"
        
        result = runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "install", "/nonexistent/path"],
        )
        
        assert result.exit_code != 0
    
    def test_list_command_empty(self, runner, temp_dir):
        """Test list command with no plugins."""
        plugins_dir = temp_dir / "plugins"
        
        result = runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "list"],
        )
        
        assert result.exit_code == 0
        assert "No plugins found" in result.output
    
    def test_list_command_with_plugins(self, runner, temp_dir, sample_plugin):
        """Test list command with installed plugins."""
        plugins_dir = temp_dir / "plugins"
        
        runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "install", str(sample_plugin)],
        )
        
        result = runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "list"],
        )
        
        assert result.exit_code == 0
        assert "cli-test-plugin" in result.output
    
    def test_info_command(self, runner, temp_dir, sample_plugin):
        """Test info command."""
        plugins_dir = temp_dir / "plugins"
        
        runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "install", str(sample_plugin)],
        )
        
        result = runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "info", "cli-test-plugin"],
        )
        
        assert result.exit_code == 0
        assert "cli-test-plugin" in result.output
        assert "1.0.0" in result.output
    
    def test_info_nonexistent(self, runner, temp_dir):
        """Test info command with nonexistent plugin."""
        plugins_dir = temp_dir / "plugins"
        
        result = runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "info", "nonexistent"],
        )
        
        assert result.exit_code != 0
    
    def test_enable_command(self, runner, temp_dir, sample_plugin):
        """Test enable command."""
        plugins_dir = temp_dir / "plugins"
        
        runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "install", str(sample_plugin)],
        )
        
        result = runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "enable", "cli-test-plugin"],
        )
        
        assert result.exit_code == 0
        assert "enabled successfully" in result.output
    
    def test_disable_command(self, runner, temp_dir, sample_plugin):
        """Test disable command."""
        plugins_dir = temp_dir / "plugins"
        
        runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "install", "-e", str(sample_plugin)],
        )
        
        result = runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "disable", "cli-test-plugin"],
        )
        
        assert result.exit_code == 0
        assert "disabled successfully" in result.output
    
    def test_uninstall_command(self, runner, temp_dir, sample_plugin):
        """Test uninstall command."""
        plugins_dir = temp_dir / "plugins"
        
        runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "install", str(sample_plugin)],
        )
        
        result = runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "uninstall", "cli-test-plugin"],
        )
        
        assert result.exit_code == 0
        assert "uninstalled successfully" in result.output
    
    def test_check_command(self, runner, temp_dir, sample_plugin):
        """Test check command."""
        plugins_dir = temp_dir / "plugins"
        
        runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "install", str(sample_plugin)],
        )
        
        result = runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "check"],
        )
        
        assert result.exit_code == 0
        assert "cli-test-plugin" in result.output
    
    def test_check_specific_plugin(self, runner, temp_dir, sample_plugin):
        """Test check command for specific plugin."""
        plugins_dir = temp_dir / "plugins"
        
        runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "install", str(sample_plugin)],
        )
        
        result = runner.invoke(
            cli,
            ["--plugins-dir", str(plugins_dir), "check", "cli-test-plugin"],
        )
        
        assert result.exit_code == 0
        assert "cli-test-plugin" in result.output
