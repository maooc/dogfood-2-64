"""Tests for the PluginManager class."""

import pytest
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

from plugman.core import PluginManager, Plugin
from plugman.core.exceptions import (
    PluginNotFoundError,
    PluginAlreadyInstalledError,
    DependencyResolutionError,
    PluginLoadError,
    PluginDisabledError,
    PluginValidationError,
)


class TestPluginManager:
    """Test cases for PluginManager class."""
    
    def test_initialization(self, temp_dir):
        """Test PluginManager initialization."""
        plugins_dir = temp_dir / "plugins"
        config_dir = temp_dir / "config"
        
        manager = PluginManager(plugins_dir=str(plugins_dir), config_dir=str(config_dir))
        
        assert manager._plugins_dir == plugins_dir
        assert manager._config_dir == config_dir
        assert manager._registry_path == config_dir / "registry.yaml"
        
        # Check that directories were created
        assert plugins_dir.exists()
        assert config_dir.exists()
    
    def test_get_plugin_not_found(self, plugin_manager):
        """Test getting a non-existent plugin."""
        with pytest.raises(PluginNotFoundError):
            plugin_manager.get_plugin("non-existent-plugin")
    
    def test_get_plugin_latest_version(self, plugin_manager):
        """Test getting the latest version of a plugin."""
        # Add multiple versions of the same plugin
        plugin1 = Plugin(name="test-plugin", version="1.0.0")
        plugin2 = Plugin(name="test-plugin", version="2.0.0")
        
        plugin_manager._registry["test-plugin"] = {
            "1.0.0": plugin1,
            "2.0.0": plugin2,
        }
        
        plugin = plugin_manager.get_plugin("test-plugin")
        assert plugin.version == "2.0.0"
    
    def test_get_plugin_specific_version(self, plugin_manager):
        """Test getting a specific version of a plugin."""
        plugin1 = Plugin(name="test-plugin", version="1.0.0")
        plugin2 = Plugin(name="test-plugin", version="2.0.0")
        
        plugin_manager._registry["test-plugin"] = {
            "1.0.0": plugin1,
            "2.0.0": plugin2,
        }
        
        plugin = plugin_manager.get_plugin("test-plugin", "1.0.0")
        assert plugin.version == "1.0.0"
    
    def test_list_plugins_empty(self, plugin_manager):
        """Test listing plugins when none are installed."""
        plugins = plugin_manager.list_plugins()
        assert len(plugins) == 0
    
    def test_list_plugins_installed(self, plugin_manager):
        """Test listing installed plugins."""
        plugin1 = Plugin(name="plugin-a", version="1.0.0", installed=True)
        plugin2 = Plugin(name="plugin-b", version="1.0.0", installed=False)
        
        plugin_manager._registry = {
            "plugin-a": {"1.0.0": plugin1},
            "plugin-b": {"1.0.0": plugin2},
        }
        
        plugins = plugin_manager.list_plugins(installed_only=True)
        assert len(plugins) == 1
        assert plugins[0].name == "plugin-a"
    
    def test_list_plugins_enabled(self, plugin_manager):
        """Test listing enabled plugins."""
        plugin1 = Plugin(name="plugin-a", version="1.0.0", installed=True, enabled=True)
        plugin2 = Plugin(name="plugin-b", version="1.0.0", installed=True, enabled=False)
        
        plugin_manager._registry = {
            "plugin-a": {"1.0.0": plugin1},
            "plugin-b": {"1.0.0": plugin2},
        }
        plugin_manager._enabled_plugins = {"plugin-a"}
        
        plugins = plugin_manager.list_plugins(enabled_only=True)
        assert len(plugins) == 1
        assert plugins[0].name == "plugin-a"
    
    def test_enable_plugin(self, plugin_manager):
        """Test enabling a plugin."""
        plugin = Plugin(name="test-plugin", version="1.0.0", installed=True, path="/tmp/test")
        plugin_manager._registry["test-plugin"] = {"1.0.0": plugin}
        
        # Mock the load to avoid actual import
        with patch.object(plugin_manager, '_load_plugin') as mock_load:
            plugin_manager.enable_plugin("test-plugin")
            
            assert "test-plugin" in plugin_manager._enabled_plugins
            assert plugin.enabled is True
            mock_load.assert_called_once_with("test-plugin")
    
    def test_disable_plugin(self, plugin_manager):
        """Test disabling a plugin."""
        plugin = Plugin(name="test-plugin", version="1.0.0", installed=True, enabled=True)
        plugin_manager._registry["test-plugin"] = {"1.0.0": plugin}
        plugin_manager._enabled_plugins.add("test-plugin")
        
        plugin_manager.disable_plugin("test-plugin")
        
        assert "test-plugin" not in plugin_manager._enabled_plugins
        assert plugin.enabled is False
    
    def test_resolve_dependencies(self, plugin_manager):
        """Test dependency resolution."""
        # Create a plugin with dependencies
        plugin = Plugin(
            name="test-plugin",
            version="1.0.0",
            dependencies=["requests>=2.0.0", "click>=8.0.0"]
        )
        
        # Add requests as installed
        requests_plugin = Plugin(name="requests", version="2.25.0", installed=True)
        plugin_manager._registry["requests"] = {"2.25.0": requests_plugin}
        
        deps = plugin_manager.resolve_dependencies(plugin)
        
        # requests should be resolved, click should need installation
        assert len(deps) == 2
        assert ("requests", "2.25.0") in deps
        assert any(name == "click" for name, _ in deps)
    
    def test_load_disabled_plugin(self, plugin_manager):
        """Test that loading a disabled plugin raises an error."""
        plugin = Plugin(name="test-plugin", version="1.0.0", installed=True, enabled=False)
        plugin_manager._registry["test-plugin"] = {"1.0.0": plugin}
        
        with pytest.raises(PluginDisabledError):
            plugin_manager._load_plugin("test-plugin")
    
    @patch("subprocess.run")
    def test_install_plugin_already_installed(self, mock_run, plugin_manager):
        """Test that installing an already installed plugin raises an error."""
        plugin = Plugin(name="test-plugin", version="1.0.0", installed=True)
        plugin_manager._registry["test-plugin"] = {"1.0.0": plugin}
        
        with pytest.raises(PluginAlreadyInstalledError):
            plugin_manager.install_plugin("test-plugin", "1.0.0")
        
        mock_run.assert_not_called()
    
    def test_save_and_load_registry(self, plugin_manager):
        """Test saving and loading the plugin registry."""
        plugin = Plugin(name="test-plugin", version="1.0.0", installed=True)
        plugin_manager._registry["test-plugin"] = {"1.0.0": plugin}
        
        # Save and reload
        plugin_manager._save_registry()
        plugin_manager._registry = {}
        plugin_manager._load_registry()
        
        # Verify
        assert "test-plugin" in plugin_manager._registry
        assert plugin_manager._registry["test-plugin"]["1.0.0"].name == "test-plugin"
    
    def test_save_and_load_enabled_plugins(self, plugin_manager):
        """Test saving and loading enabled plugins."""
        plugin_manager._enabled_plugins = {"plugin-a", "plugin-b"}
        
        # Save and reload
        plugin_manager._save_enabled_plugins()
        plugin_manager._enabled_plugins = set()
        plugin_manager._load_enabled_plugins()
        
        # Verify
        assert plugin_manager._enabled_plugins == {"plugin-a", "plugin-b"}
    
    def test_discover_plugin_metadata(self, plugin_manager, mock_plugin_dir):
        """Test discovering plugin metadata."""
        plugin_dir = mock_plugin_dir / "mock_plugin"
        
        # Add the parent directory to path so import works
        sys.path.insert(0, str(mock_plugin_dir))
        try:
            plugin = plugin_manager._discover_plugin_metadata("mock_plugin", plugin_dir)
            
            assert plugin.name == "mock_plugin"
            assert plugin.version == "0.1.0"
            assert plugin.author == "Mock Author"
            assert plugin.entry_point == "mock_plugin.cli:main"
        finally:
            sys.path.pop(0)
