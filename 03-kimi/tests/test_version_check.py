"""Tests for version checking functionality."""

import json
import unittest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch, MagicMock
import urllib.error

from plugman.core.plugin_manager import PluginManager
from plugman.core.plugin import Plugin, PluginMetadata
from plugman.utils.config import Config


class TestFetchLatestVersion(unittest.TestCase):
    """Test cases for _fetch_latest_version method."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.plugin_dir = Path(self.temp_dir) / "plugins"
        self.data_dir = Path(self.temp_dir) / "data"
        
        self.config = Config()
        self.config._config["plugin_dir"] = str(self.plugin_dir)
        self.config._config["data_dir"] = str(self.data_dir)
        self.config._config["registry_url"] = ""
        
        self.plugin_dir.mkdir(exist_ok=True)
        self.data_dir.mkdir(exist_ok=True)
        
        self.manager = PluginManager(self.config)
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_fetch_from_local_cache(self):
        """Test fetching version from local cache."""
        # Create cache file
        cache = {
            "test-plugin": {"latest_version": "2.0.0"},
            "other-plugin": {"latest_version": "1.5.0"}
        }
        cache_path = self.data_dir / "registry_cache.json"
        with open(cache_path, 'w') as f:
            json.dump(cache, f)
        
        version = self.manager._fetch_latest_version("test-plugin")
        self.assertEqual(version, "2.0.0")
        
        version = self.manager._fetch_latest_version("other-plugin")
        self.assertEqual(version, "1.5.0")
    
    def test_fetch_not_in_cache(self):
        """Test fetching version when plugin not in cache."""
        cache = {"other-plugin": {"latest_version": "1.0.0"}}
        cache_path = self.data_dir / "registry_cache.json"
        with open(cache_path, 'w') as f:
            json.dump(cache, f)
        
        version = self.manager._fetch_latest_version("nonexistent")
        self.assertIsNone(version)
    
    def test_fetch_no_cache_file(self):
        """Test fetching version when no cache exists."""
        version = self.manager._fetch_latest_version("any-plugin")
        self.assertIsNone(version)
    
    def test_fetch_from_remote_registry(self):
        """Test fetching version from remote registry."""
        self.config._config["registry_url"] = "https://registry.example.com"
        
        response_content = json.dumps({"version": "3.0.0"}).encode('utf-8')
        
        class MockResponse:
            def read(self):
                return response_content
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
        
        with patch('urllib.request.urlopen', return_value=MockResponse()) as mock_urlopen:
            version = self.manager._fetch_latest_version("remote-plugin")
            
            self.assertEqual(version, "3.0.0")
            mock_urlopen.assert_called_once()
            
            # Verify the URL was constructed correctly
            call_args = mock_urlopen.call_args
            request = call_args[0][0]
            self.assertEqual(request.full_url, "https://registry.example.com/plugins/remote-plugin/latest")
    
    def test_fetch_from_remote_alternative_field(self):
        """Test fetching version with alternative field name."""
        self.config._config["registry_url"] = "https://registry.example.com"
        
        response_content = json.dumps({"latest_version": "2.5.0"}).encode('utf-8')
        
        class MockResponse:
            def read(self):
                return response_content
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
        
        with patch('urllib.request.urlopen', return_value=MockResponse()):
            version = self.manager._fetch_latest_version("test-plugin")
            self.assertEqual(version, "2.5.0")
    
    def test_fetch_remote_404(self):
        """Test fetching version when plugin not found (404)."""
        self.config._config["registry_url"] = "https://registry.example.com"
        
        error = urllib.error.HTTPError(
            url="https://registry.example.com/plugins/missing/latest",
            code=404,
            msg="Not Found",
            hdrs={},
            fp=None
        )
        
        with patch('urllib.request.urlopen', side_effect=error):
            version = self.manager._fetch_latest_version("missing")
            self.assertIsNone(version)
    
    def test_fetch_remote_network_error(self):
        """Test fetching version when network error occurs."""
        self.config._config["registry_url"] = "https://registry.example.com"
        
        with patch('urllib.request.urlopen', side_effect=urllib.error.URLError("Connection failed")):
            version = self.manager._fetch_latest_version("test-plugin")
            self.assertIsNone(version)
    
    def test_fetch_remote_timeout(self):
        """Test fetching version when request times out."""
        self.config._config["registry_url"] = "https://registry.example.com"
        
        with patch('urllib.request.urlopen', side_effect=TimeoutError()):
            version = self.manager._fetch_latest_version("test-plugin")
            self.assertIsNone(version)
    
    def test_cache_priority_over_remote(self):
        """Test that local cache takes priority over remote registry."""
        # Set up cache
        cache = {"cached-plugin": {"latest_version": "1.0.0"}}
        cache_path = self.data_dir / "registry_cache.json"
        with open(cache_path, 'w') as f:
            json.dump(cache, f)
        
        # Also set up remote registry
        self.config._config["registry_url"] = "https://registry.example.com"
        
        # Should return cached version without hitting remote
        version = self.manager._fetch_latest_version("cached-plugin")
        self.assertEqual(version, "1.0.0")


class TestUpdateRegistryCache(unittest.TestCase):
    """Test cases for update_registry_cache method."""
    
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
    
    def test_update_cache(self):
        """Test updating registry cache."""
        plugins_data = {
            "plugin-a": {"latest_version": "2.0.0", "url": "https://example.com/a"},
            "plugin-b": {"latest_version": "1.5.0", "url": "https://example.com/b"}
        }
        
        self.manager.update_registry_cache(plugins_data)
        
        cache_path = self.data_dir / "registry_cache.json"
        self.assertTrue(cache_path.exists())
        
        with open(cache_path, 'r') as f:
            cached = json.load(f)
        
        self.assertEqual(cached["plugin-a"]["latest_version"], "2.0.0")
        self.assertEqual(cached["plugin-b"]["latest_version"], "1.5.0")
    
    def test_update_cache_overwrites_existing(self):
        """Test that update overwrites existing cache."""
        # Create initial cache
        initial = {"old-plugin": {"latest_version": "1.0.0"}}
        cache_path = self.data_dir / "registry_cache.json"
        with open(cache_path, 'w') as f:
            json.dump(initial, f)
        
        # Update with new data
        new_data = {"new-plugin": {"latest_version": "2.0.0"}}
        self.manager.update_registry_cache(new_data)
        
        with open(cache_path, 'r') as f:
            cached = json.load(f)
        
        self.assertNotIn("old-plugin", cached)
        self.assertEqual(cached["new-plugin"]["latest_version"], "2.0.0")


class TestCheckUpdatesIntegration(unittest.TestCase):
    """Integration tests for check_updates method."""
    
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
    
    def _create_plugin(self, name: str, version: str) -> Plugin:
        """Helper to create a plugin."""
        meta = PluginMetadata(name=name, version=version)
        plugin = Plugin(metadata=meta, path=self.plugin_dir / name)
        plugin.path.mkdir(parents=True, exist_ok=True)
        plugin.save_manifest()
        return plugin
    
    def test_check_updates_single_plugin(self):
        """Test checking updates for a single plugin."""
        plugin = self._create_plugin("test-plugin", "1.0.0")
        self.manager._plugins[plugin.id] = plugin
        
        # Mock _fetch_latest_version to return newer version
        with patch.object(self.manager, '_fetch_latest_version', return_value="2.0.0"):
            updates = self.manager.check_updates("test-plugin")
        
        self.assertIn("test-plugin", updates)
        self.assertEqual(updates["test-plugin"]["current"], "1.0.0")
        self.assertEqual(updates["test-plugin"]["latest"], "2.0.0")
    
    def test_check_updates_no_updates(self):
        """Test checking updates when no updates available."""
        plugin = self._create_plugin("test-plugin", "2.0.0")
        self.manager._plugins[plugin.id] = plugin
        
        with patch.object(self.manager, '_fetch_latest_version', return_value="2.0.0"):
            updates = self.manager.check_updates("test-plugin")
        
        self.assertEqual(len(updates), 0)
    
    def test_check_updates_all_plugins(self):
        """Test checking updates for all plugins."""
        plugin1 = self._create_plugin("plugin-a", "1.0.0")
        plugin2 = self._create_plugin("plugin-b", "2.0.0")
        self.manager._plugins[plugin1.id] = plugin1
        self.manager._plugins[plugin2.id] = plugin2
        
        def mock_fetch(name):
            return {"plugin-a": "1.5.0", "plugin-b": "2.0.0"}.get(name)
        
        with patch.object(self.manager, '_fetch_latest_version', side_effect=mock_fetch):
            updates = self.manager.check_updates()
        
        self.assertEqual(len(updates), 1)
        self.assertIn("plugin-a", updates)
        self.assertEqual(updates["plugin-a"]["latest"], "1.5.0")
    
    def test_check_updates_invalid_version(self):
        """Test checking updates with invalid version string."""
        plugin = self._create_plugin("test-plugin", "invalid")
        self.manager._plugins[plugin.id] = plugin
        
        with patch.object(self.manager, '_fetch_latest_version', return_value="2.0.0"):
            updates = self.manager.check_updates("test-plugin")
        
        # Should skip invalid versions
        self.assertEqual(len(updates), 0)
    
    def test_check_updates_plugin_not_found(self):
        """Test checking updates for non-existent plugin."""
        updates = self.manager.check_updates("nonexistent")
        self.assertEqual(len(updates), 0)


if __name__ == "__main__":
    unittest.main()
