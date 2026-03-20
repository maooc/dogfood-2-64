"""Tests for plugin manager."""

import unittest
import tempfile
import shutil
from pathlib import Path

from plugman.core.plugin_manager import PluginManager
from plugman.core.plugin import Plugin, PluginMetadata, PluginStatus
from plugman.utils.config import Config


class TestPluginManager(unittest.TestCase):
    """Test cases for PluginManager."""
    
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
    
    def _create_test_plugin_dir(self, name: str, version: str = "1.0.0") -> Path:
        """Helper to create a test plugin directory."""
        plugin_dir = self.plugin_dir / f"{name}-{version}"
        plugin_dir.mkdir(parents=True, exist_ok=True)
        
        manifest = {
            "metadata": {
                "name": name,
                "version": version,
                "description": f"Test plugin {name}",
                "entry_point": "plugin.py"
            },
            "status": "installed"
        }
        
        import json
        with open(plugin_dir / "plugin.json", "w") as f:
            json.dump(manifest, f)
        
        with open(plugin_dir / "plugin.py", "w") as f:
            f.write(f'# Test plugin {name}\n')
        
        return plugin_dir
    
    def test_init_empty(self):
        """Test initializing with no plugins."""
        manager = PluginManager(self.config)
        self.assertEqual(len(manager.list_plugins()), 0)
    
    def test_list_plugins(self):
        """Test listing plugins."""
        self._create_test_plugin_dir("test1")
        self._create_test_plugin_dir("test2")
        
        manager = PluginManager(self.config)
        plugins = manager.list_plugins()
        
        self.assertEqual(len(plugins), 2)
        names = [p.metadata.name for p in plugins]
        self.assertIn("test1", names)
        self.assertIn("test2", names)
    
    def test_get_plugin(self):
        """Test getting a specific plugin."""
        self._create_test_plugin_dir("test", "1.0.0")
        
        manager = PluginManager(self.config)
        plugin = manager.get_plugin("test")
        
        self.assertIsNotNone(plugin)
        self.assertEqual(plugin.metadata.name, "test")
        self.assertEqual(plugin.metadata.version, "1.0.0")
    
    def test_get_plugin_not_found(self):
        """Test getting non-existent plugin."""
        manager = PluginManager(self.config)
        plugin = manager.get_plugin("nonexistent")
        
        self.assertIsNone(plugin)
    
    def test_uninstall(self):
        """Test uninstalling a plugin."""
        self._create_test_plugin_dir("test")
        
        manager = PluginManager(self.config)
        success, message = manager.uninstall("test")
        
        self.assertTrue(success)
        self.assertIsNone(manager.get_plugin("test"))
    
    def test_uninstall_not_found(self):
        """Test uninstalling non-existent plugin."""
        manager = PluginManager(self.config)
        success, message = manager.uninstall("nonexistent")
        
        self.assertFalse(success)
    
    def test_enable_disable(self):
        """Test enabling and disabling a plugin."""
        self._create_test_plugin_dir("test")
        
        manager = PluginManager(self.config)
        
        success, _ = manager.enable("test")
        self.assertTrue(success)
        
        plugin = manager.get_plugin("test")
        self.assertTrue(plugin.is_enabled)
        
        success, _ = manager.disable("test")
        self.assertTrue(success)
        
        plugin = manager.get_plugin("test")
        self.assertFalse(plugin.is_enabled)


if __name__ == "__main__":
    unittest.main()
