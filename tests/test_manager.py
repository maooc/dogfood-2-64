"""Tests for plugman plugin manager."""

import pytest
from pathlib import Path
import tempfile
import json
import yaml

from plugman.core.manager import (
    PluginManager,
    PluginManagerError,
    PluginNotFoundError,
    PluginAlreadyInstalledError,
)
from plugman.core.plugin import PluginState


class TestPluginManager:
    """Tests for PluginManager class."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)
    
    @pytest.fixture
    def manager(self, temp_dir):
        """Create a PluginManager instance with temp directory."""
        plugins_dir = temp_dir / "plugins"
        return PluginManager(plugins_dir=plugins_dir)
    
    @pytest.fixture
    def sample_plugin(self, temp_dir):
        """Create a sample plugin directory."""
        plugin_dir = temp_dir / "sample-plugin"
        plugin_dir.mkdir()
        
        plugin_yaml = plugin_dir / "plugin.yaml"
        plugin_yaml.write_text(yaml.dump({
            "name": "sample-plugin",
            "version": "1.0.0",
            "description": "A sample plugin for testing",
            "author": "Test Author",
            "entry_point": "main.py:main",
            "dependencies": [],
        }))
        
        main_py = plugin_dir / "main.py"
        main_py.write_text("def main(): return 'hello'")
        
        return plugin_dir
    
    def test_manager_initialization(self, manager, temp_dir):
        """Test manager initialization."""
        assert manager.plugins_dir == temp_dir / "plugins"
        assert manager.plugins_dir.exists()
        assert manager.plugins == {}
    
    def test_install_plugin(self, manager, sample_plugin):
        """Test installing a plugin."""
        plugin = manager.install(sample_plugin)
        
        assert plugin.name == "sample-plugin"
        assert plugin.version == "1.0.0"
        assert plugin.state == PluginState.INSTALLED
        assert plugin.is_installed
        assert "sample-plugin" in manager.plugins
    
    def test_install_plugin_with_enable(self, manager, sample_plugin):
        """Test installing and enabling a plugin."""
        plugin = manager.install(sample_plugin, enable=True)
        
        assert plugin.is_enabled
        assert plugin.state == PluginState.ENABLED
    
    def test_install_duplicate_plugin(self, manager, sample_plugin):
        """Test installing a duplicate plugin raises error."""
        manager.install(sample_plugin)
        
        with pytest.raises(PluginAlreadyInstalledError):
            manager.install(sample_plugin)
    
    def test_install_nonexistent_plugin(self, manager):
        """Test installing from nonexistent path raises error."""
        with pytest.raises(PluginNotFoundError):
            manager.install(Path("/nonexistent/path"))
    
    def test_uninstall_plugin(self, manager, sample_plugin):
        """Test uninstalling a plugin."""
        manager.install(sample_plugin)
        
        result = manager.uninstall("sample-plugin")
        
        assert result
        assert "sample-plugin" not in manager.plugins
    
    def test_uninstall_nonexistent_plugin(self, manager):
        """Test uninstalling nonexistent plugin raises error."""
        with pytest.raises(PluginNotFoundError):
            manager.uninstall("nonexistent")
    
    def test_enable_plugin(self, manager, sample_plugin):
        """Test enabling a plugin."""
        manager.install(sample_plugin)
        
        plugin = manager.enable("sample-plugin")
        
        assert plugin.is_enabled
    
    def test_enable_nonexistent_plugin(self, manager):
        """Test enabling nonexistent plugin raises error."""
        with pytest.raises(PluginNotFoundError):
            manager.enable("nonexistent")
    
    def test_disable_plugin(self, manager, sample_plugin):
        """Test disabling a plugin."""
        manager.install(sample_plugin, enable=True)
        
        plugin = manager.disable("sample-plugin")
        
        assert plugin.state == PluginState.DISABLED
        assert not plugin.is_enabled
    
    def test_list_plugins(self, manager, sample_plugin, temp_dir):
        """Test listing plugins."""
        plugins = manager.list_plugins()
        assert len(plugins) == 0
        
        manager.install(sample_plugin)
        
        plugins = manager.list_plugins()
        assert len(plugins) == 1
        
        enabled_plugins = manager.list_plugins(state=PluginState.ENABLED)
        assert len(enabled_plugins) == 0
        
        manager.enable("sample-plugin")
        enabled_plugins = manager.list_plugins(state=PluginState.ENABLED)
        assert len(enabled_plugins) == 1
    
    def test_get_plugin(self, manager, sample_plugin):
        """Test getting a plugin by name."""
        manager.install(sample_plugin)
        
        plugin = manager.get_plugin("sample-plugin")
        assert plugin is not None
        assert plugin.name == "sample-plugin"
        
        nonexistent = manager.get_plugin("nonexistent")
        assert nonexistent is None
    
    def test_state_persistence(self, temp_dir, sample_plugin):
        """Test that plugin state is persisted."""
        plugins_dir = temp_dir / "plugins"
        
        manager1 = PluginManager(plugins_dir=plugins_dir)
        manager1.install(sample_plugin)
        manager1.enable("sample-plugin")
        
        manager2 = PluginManager(plugins_dir=plugins_dir)
        
        plugin = manager2.get_plugin("sample-plugin")
        assert plugin is not None
        assert plugin.is_enabled
    
    def test_read_plugin_manifest_yaml(self, manager, temp_dir):
        """Test reading plugin manifest from YAML."""
        plugin_dir = temp_dir / "yaml-plugin"
        plugin_dir.mkdir()
        
        plugin_yaml = plugin_dir / "plugin.yaml"
        plugin_yaml.write_text(yaml.dump({
            "name": "yaml-plugin",
            "version": "2.0.0",
            "description": "YAML plugin",
        }))
        
        info = manager._read_plugin_manifest(plugin_dir)
        
        assert info.name == "yaml-plugin"
        assert info.version == "2.0.0"
    
    def test_read_plugin_manifest_json(self, manager, temp_dir):
        """Test reading plugin manifest from JSON."""
        plugin_dir = temp_dir / "json-plugin"
        plugin_dir.mkdir()
        
        plugin_json = plugin_dir / "plugin.json"
        plugin_json.write_text(json.dumps({
            "name": "json-plugin",
            "version": "3.0.0",
            "description": "JSON plugin",
        }))
        
        info = manager._read_plugin_manifest(plugin_dir)
        
        assert info.name == "json-plugin"
        assert info.version == "3.0.0"
