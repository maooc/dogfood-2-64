"""Tests for plugin models."""

import unittest
import tempfile
import json
from pathlib import Path
from datetime import datetime

from plugman.core.plugin import Plugin, PluginMetadata, PluginDependency, PluginStatus


class TestPluginMetadata(unittest.TestCase):
    """Test cases for PluginMetadata."""
    
    def test_create(self):
        """Test creating metadata."""
        meta = PluginMetadata(
            name="test-plugin",
            version="1.0.0",
            description="A test plugin",
            author="Test Author"
        )
        self.assertEqual(meta.name, "test-plugin")
        self.assertEqual(meta.version, "1.0.0")
        self.assertEqual(meta.description, "A test plugin")
    
    def test_to_dict(self):
        """Test converting to dictionary."""
        meta = PluginMetadata(
            name="test",
            version="1.0.0",
            tags=["test", "plugin"]
        )
        data = meta.to_dict()
        self.assertEqual(data["name"], "test")
        self.assertEqual(data["tags"], ["test", "plugin"])
    
    def test_from_dict(self):
        """Test creating from dictionary."""
        data = {
            "name": "test",
            "version": "1.0.0",
            "description": "Test",
            "unknown_field": "should be ignored"
        }
        meta = PluginMetadata.from_dict(data)
        self.assertEqual(meta.name, "test")
        self.assertEqual(meta.description, "Test")


class TestPlugin(unittest.TestCase):
    """Test cases for Plugin."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.plugin_path = Path(self.temp_dir)
    
    def tearDown(self):
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_create(self):
        """Test creating a plugin."""
        meta = PluginMetadata(name="test", version="1.0.0")
        plugin = Plugin(metadata=meta, path=self.plugin_path)
        
        self.assertEqual(plugin.metadata.name, "test")
        self.assertEqual(plugin.id, "test@1.0.0")
        self.assertFalse(plugin.is_enabled)
    
    def test_enable_disable(self):
        """Test enabling and disabling."""
        meta = PluginMetadata(name="test", version="1.0.0")
        plugin = Plugin(metadata=meta, path=self.plugin_path)
        
        plugin.enable()
        self.assertTrue(plugin.is_enabled)
        self.assertIsNotNone(plugin.enabled_at)
        
        plugin.disable()
        self.assertFalse(plugin.is_enabled)
        self.assertIsNone(plugin.enabled_at)
    
    def test_save_and_load(self):
        """Test saving and loading plugin manifest."""
        meta = PluginMetadata(name="test", version="1.0.0")
        plugin = Plugin(
            metadata=meta,
            path=self.plugin_path,
            dependencies=[PluginDependency(name="dep1", version_constraint=">=1.0.0")]
        )
        
        plugin.save_manifest()
        
        loaded = Plugin.load_from_path(self.plugin_path)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.metadata.name, "test")
        self.assertEqual(len(loaded.dependencies), 1)
    
    def test_load_invalid_path(self):
        """Test loading from invalid path."""
        invalid_path = Path("/nonexistent/path")
        result = Plugin.load_from_path(invalid_path)
        self.assertIsNone(result)
    
    def test_to_dict(self):
        """Test converting to dictionary."""
        meta = PluginMetadata(name="test", version="1.0.0")
        plugin = Plugin(metadata=meta, path=self.plugin_path)
        
        data = plugin.to_dict()
        self.assertEqual(data["metadata"]["name"], "test")
        self.assertEqual(data["status"], "installed")


if __name__ == "__main__":
    unittest.main()
