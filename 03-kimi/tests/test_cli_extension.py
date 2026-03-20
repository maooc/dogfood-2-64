"""Integration tests for plugin command extensions in CLI."""

import argparse
import json
import sys
import tempfile
import shutil
import io
from pathlib import Path
from unittest.mock import patch, MagicMock
from contextlib import redirect_stdout, redirect_stderr

import unittest

from plugman.core.plugin_manager import PluginManager
from plugman.core.plugin import Plugin, PluginMetadata, PluginStatus
from plugman.core.isolated_loader import PluginContext
from plugman.cli.main import main, create_parser, setup_subcommands
from plugman.cli.commands import BaseCommand
from plugman.utils.config import Config


class MockPluginWithCommands:
    """Mock plugin class that provides CLI commands."""
    
    def __init__(self, context=None):
        self.context = context
        self.commands_called = []
    
    def get_commands(self):
        """Return command handlers."""
        return {
            "mock-cmd": self.handle_mock_cmd,
            "mock-info": self.handle_mock_info,
        }
    
    def handle_mock_cmd(self, args):
        """Handle mock-cmd command."""
        self.commands_called.append("mock-cmd")
        print(f"Mock command executed with args: {args}")
        return 0
    
    def handle_mock_info(self, args):
        """Handle mock-info command."""
        self.commands_called.append("mock-info")
        print("Mock plugin info")
        return 0


class MockPluginWithoutCommands:
    """Mock plugin without command extensions."""
    
    def __init__(self, context=None):
        pass


class TestPluginCommandExtension(unittest.TestCase):
    """Test cases for plugin command extensions."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.plugin_dir = Path(self.temp_dir) / "plugins"
        self.data_dir = Path(self.temp_dir) / "data"
        
        self.config = Config()
        self.config._config["plugin_dir"] = str(self.plugin_dir)
        self.config._config["data_dir"] = str(self.data_dir)
        
        self.plugin_dir.mkdir(exist_ok=True)
        self.data_dir.mkdir(exist_ok=True)
        
        self.manager = PluginManager(self.config)
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def _create_plugin_with_commands(self, name: str, version: str = "1.0.0") -> Plugin:
        """Create a plugin that provides command extensions."""
        meta = PluginMetadata(name=name, version=version)
        plugin = Plugin(metadata=meta, path=self.plugin_dir / f"{name}-{version}")
        plugin.path.mkdir(parents=True, exist_ok=True)
        
        # Create plugin.py with command provider
        plugin_py = plugin.path / "plugin.py"
        with open(plugin_py, 'w') as f:
            f.write(f'''
class Plugin:
    def __init__(self, context=None):
        self.context = context
    
    def get_commands(self):
        return {{
            "{name}-hello": self.handle_hello,
            "{name}-status": self.handle_status,
        }}
    
    def handle_hello(self, args):
        print(f"Hello from {name}!")
        return 0
    
    def handle_status(self, args):
        print(f"{name} is running")
        return 0
''')
        
        plugin.save_manifest()
        return plugin
    
    def test_register_commands_on_enable(self):
        """Test that commands are registered when plugin is enabled."""
        plugin = self._create_plugin_with_commands("test-plugin")
        self.manager._plugins[plugin.id] = plugin
        
        # Enable the plugin
        success, _ = self.manager.enable("test-plugin")
        self.assertTrue(success)
        
        # Check commands are registered
        extensions = self.manager.get_command_extensions()
        self.assertIn("test-plugin:test-plugin-hello", extensions)
        self.assertIn("test-plugin:test-plugin-status", extensions)
    
    def test_unregister_commands_on_disable(self):
        """Test that commands are unregistered when plugin is disabled."""
        plugin = self._create_plugin_with_commands("test-plugin")
        self.manager._plugins[plugin.id] = plugin
        
        # Enable then disable
        self.manager.enable("test-plugin")
        self.manager.disable("test-plugin")
        
        # Check commands are unregistered
        extensions = self.manager.get_command_extensions()
        self.assertNotIn("test-plugin:test-plugin-hello", extensions)
        self.assertNotIn("test-plugin:test-plugin-status", extensions)
    
    def test_command_prefix_format(self):
        """Test that command names are properly prefixed."""
        plugin = self._create_plugin_with_commands("my-plugin")
        self.manager._plugins[plugin.id] = plugin
        
        self.manager.enable("my-plugin")
        
        extensions = self.manager.get_command_extensions()
        for cmd_name in extensions.keys():
            self.assertTrue(cmd_name.startswith("my-plugin:" ))


class TestCLICommandIntegration(unittest.TestCase):
    """Integration tests for CLI command handling."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.plugin_dir = Path(self.temp_dir) / "plugins"
        self.data_dir = Path(self.temp_dir) / "data"
        
        self.config = Config()
        self.config._config["plugin_dir"] = str(self.plugin_dir)
        self.config._config["data_dir"] = str(self.data_dir)
        
        self.plugin_dir.mkdir(exist_ok=True)
        self.data_dir.mkdir(exist_ok=True)
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_setup_subcommands_includes_extensions(self):
        """Test that setup_subcommands includes plugin extensions."""
        manager = PluginManager(self.config)
        
        # Manually add a command extension
        def mock_handler(args):
            return 0
        
        manager._command_extensions["custom:ext-cmd"] = mock_handler
        
        parser = create_parser()
        command_map = setup_subcommands(parser, manager)
        
        self.assertIn("custom:ext-cmd", command_map)
    
    def test_extension_command_execution(self):
        """Test executing an extension command."""
        manager = PluginManager(self.config)
        
        # Add mock extension
        calls = []
        def mock_handler(args):
            calls.append(args)
            print("Extension command executed!")
            return 42
        
        manager._command_extensions["test:mock"] = mock_handler
        
        parser = create_parser()
        command_map = setup_subcommands(parser, manager)
        
        # Execute the command
        cmd = command_map.get("test:mock")
        self.assertIsNotNone(cmd)
        
        # Mock args
        args = argparse.Namespace()
        result = cmd(args)
        
        self.assertEqual(result, 42)
        self.assertEqual(len(calls), 1)


class TestCheckCommandIntegration(unittest.TestCase):
    """Integration tests for the check command."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.plugin_dir = Path(self.temp_dir) / "plugins"
        self.data_dir = Path(self.temp_dir) / "data"
        
        self.config = Config()
        self.config._config["plugin_dir"] = str(self.plugin_dir)
        self.config._config["data_dir"] = str(self.data_dir)
        
        self.plugin_dir.mkdir(exist_ok=True)
        self.data_dir.mkdir(exist_ok=True)
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def _create_plugin(self, name: str, version: str) -> Plugin:
        """Helper to create a plugin."""
        meta = PluginMetadata(name=name, version=version)
        plugin = Plugin(metadata=meta, path=self.plugin_dir / name)
        plugin.path.mkdir(parents=True, exist_ok=True)
        plugin.save_manifest()
        return plugin
    
    def test_check_command_with_updates(self):
        """Test check command when updates are available."""
        from plugman.cli.commands import CheckCommand
        
        manager = PluginManager(self.config)
        plugin = self._create_plugin("test-plugin", "1.0.0")
        manager._plugins[plugin.id] = plugin
        
        # Mock _fetch_latest_version
        with patch.object(manager, '_fetch_latest_version', return_value="2.0.0"):
            cmd = CheckCommand(manager)
            args = argparse.Namespace(name="test-plugin", json=False)
            
            output = io.StringIO()
            with redirect_stdout(output):
                result = cmd.execute(args)
            
            # Should return 1 when updates available
            self.assertEqual(result, 1)
            
            output_str = output.getvalue()
            self.assertIn("Available updates", output_str)
            self.assertIn("test-plugin", output_str)
            self.assertIn("1.0.0", output_str)
            self.assertIn("2.0.0", output_str)
    
    def test_check_command_up_to_date(self):
        """Test check command when no updates available."""
        from plugman.cli.commands import CheckCommand
        
        manager = PluginManager(self.config)
        plugin = self._create_plugin("test-plugin", "2.0.0")
        manager._plugins[plugin.id] = plugin
        
        with patch.object(manager, '_fetch_latest_version', return_value="2.0.0"):
            cmd = CheckCommand(manager)
            args = argparse.Namespace(name="test-plugin", json=False)
            
            output = io.StringIO()
            with redirect_stdout(output):
                result = cmd.execute(args)
            
            # Should return 0 when up to date
            self.assertEqual(result, 0)
            
            output_str = output.getvalue()
            self.assertIn("up to date", output_str)
    
    def test_check_command_json_output(self):
        """Test check command with JSON output."""
        from plugman.cli.commands import CheckCommand
        
        manager = PluginManager(self.config)
        plugin = self._create_plugin("test-plugin", "1.0.0")
        manager._plugins[plugin.id] = plugin
        
        with patch.object(manager, '_fetch_latest_version', return_value="2.0.0"):
            cmd = CheckCommand(manager)
            args = argparse.Namespace(name="test-plugin", json=True)
            
            output = io.StringIO()
            with redirect_stdout(output):
                result = cmd.execute(args)
            
            output_str = output.getvalue()
            data = json.loads(output_str)
            
            self.assertIn("updates_available", data)
            self.assertIn("test-plugin", data["updates_available"])
            self.assertEqual(data["updates_available"]["test-plugin"]["current"], "1.0.0")
            self.assertEqual(data["updates_available"]["test-plugin"]["latest"], "2.0.0")
    
    def test_check_command_not_found(self):
        """Test check command for non-existent plugin."""
        from plugman.cli.commands import CheckCommand
        
        manager = PluginManager(self.config)
        cmd = CheckCommand(manager)
        args = argparse.Namespace(name="nonexistent", json=False)
        
        output = io.StringIO()
        with redirect_stdout(output):
            result = cmd.execute(args)
        
        self.assertEqual(result, 1)
        self.assertIn("not found", output.getvalue())


class TestEndToEndPluginExtension(unittest.TestCase):
    """End-to-end tests for plugin extension workflow."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.plugin_dir = Path(self.temp_dir) / "plugins"
        self.data_dir = Path(self.temp_dir) / "data"
        
        self.config = Config()
        self.config._config["plugin_dir"] = str(self.plugin_dir)
        self.config._config["data_dir"] = str(self.data_dir)
        
        self.plugin_dir.mkdir(exist_ok=True)
        self.data_dir.mkdir(exist_ok=True)
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_full_plugin_lifecycle_with_commands(self):
        """Test full plugin lifecycle including command registration."""
        # Create plugin directory
        plugin_path = self.plugin_dir / "lifecycle-plugin-1.0.0"
        plugin_path.mkdir(parents=True)
        
        # Create plugin.json
        manifest = {
            "metadata": {
                "name": "lifecycle-plugin",
                "version": "1.0.0",
                "entry_point": "plugin.py"
            },
            "status": "installed"
        }
        with open(plugin_path / "plugin.json", 'w') as f:
            json.dump(manifest, f)
        
        # Create plugin.py with commands
        with open(plugin_path / "plugin.py", 'w') as f:
            f.write('''
class Plugin:
    def __init__(self, context=None):
        self.context = context
    
    def get_commands(self):
        return {
            "lifecycle-test": self.handle_test,
        }
    
    def handle_test(self, args):
        print("Lifecycle test passed!")
        return 0
''')
        
        # Load plugin
        manager = PluginManager(self.config)
        
        # Initially no commands
        self.assertEqual(len(manager.get_command_extensions()), 0)
        
        # Enable plugin - commands should be registered
        success, _ = manager.enable("lifecycle-plugin")
        self.assertTrue(success)
        
        extensions = manager.get_command_extensions()
        self.assertIn("lifecycle-plugin:lifecycle-test", extensions)
        
        # Disable plugin - commands should be unregistered
        success, _ = manager.disable("lifecycle-plugin")
        self.assertTrue(success)
        
        extensions = manager.get_command_extensions()
        self.assertEqual(len(extensions), 0)


if __name__ == "__main__":
    unittest.main()
