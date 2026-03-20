"""Tests for plugman plugin core functionality."""

import json
import pytest
from pathlib import Path
from datetime import datetime
from unittest.mock import patch, Mock

from plugman.core.plugin import Plugin, PluginInfo, PluginState
from plugman.core.version import VersionChecker, VersionInfo, UpdateInfo, PyPIClient
from plugman.core.dependency import DependencyResolver, DependencyConflict


class TestPluginInfo:
    """Tests for PluginInfo class."""
    
    def test_create_plugin_info(self):
        """Test creating a PluginInfo instance."""
        info = PluginInfo(
            name="test-plugin",
            version="1.0.0",
            description="A test plugin",
            author="Test Author",
        )
        
        assert info.name == "test-plugin"
        assert info.version == "1.0.0"
        assert info.description == "A test plugin"
        assert info.author == "Test Author"
        assert info.dependencies == []
    
    def test_plugin_info_to_dict(self):
        """Test converting PluginInfo to dictionary."""
        info = PluginInfo(
            name="test-plugin",
            version="1.0.0",
            dependencies=["click>=8.0.0"],
        )
        
        data = info.to_dict()
        
        assert data["name"] == "test-plugin"
        assert data["version"] == "1.0.0"
        assert data["dependencies"] == ["click>=8.0.0"]
    
    def test_plugin_info_from_dict(self):
        """Test creating PluginInfo from dictionary."""
        data = {
            "name": "test-plugin",
            "version": "2.0.0",
            "description": "Test description",
            "dependencies": ["requests>=2.0.0"],
        }
        
        info = PluginInfo.from_dict(data)
        
        assert info.name == "test-plugin"
        assert info.version == "2.0.0"
        assert info.description == "Test description"
        assert info.dependencies == ["requests>=2.0.0"]
    
    def test_plugin_info_from_yaml(self):
        """Test creating PluginInfo from YAML data."""
        yaml_data = {
            "name": "yaml-plugin",
            "version": "1.5.0",
            "entry_point": "main.py:plugin",
        }
        
        info = PluginInfo.from_yaml(yaml_data)
        
        assert info.name == "yaml-plugin"
        assert info.version == "1.5.0"
        assert info.entry_point == "main.py:plugin"


class TestPlugin:
    """Tests for Plugin class."""
    
    def test_create_plugin(self):
        """Test creating a Plugin instance."""
        info = PluginInfo(name="test", version="1.0.0")
        plugin = Plugin(info=info, state=PluginState.INSTALLED)
        
        assert plugin.name == "test"
        assert plugin.version == "1.0.0"
        assert plugin.state == PluginState.INSTALLED
        assert plugin.is_installed
        assert not plugin.is_enabled
    
    def test_plugin_enabled_state(self):
        """Test plugin enabled state."""
        info = PluginInfo(name="test", version="1.0.0")
        plugin = Plugin(info=info, state=PluginState.ENABLED)
        
        assert plugin.is_enabled
        assert plugin.is_installed
    
    def test_plugin_serialization(self):
        """Test plugin serialization to/from JSON."""
        info = PluginInfo(
            name="test",
            version="1.0.0",
            description="Test plugin",
        )
        plugin = Plugin(
            info=info,
            state=PluginState.ENABLED,
            path=Path("/tmp/test"),
            installed_at="2024-01-01T00:00:00",
        )
        
        json_str = plugin.to_json()
        loaded = Plugin.from_json(json_str)
        
        assert loaded.name == plugin.name
        assert loaded.version == plugin.version
        assert loaded.state == plugin.state
        assert loaded.path == plugin.path


class TestVersionChecker:
    """Tests for VersionChecker class."""
    
    def test_version_comparison(self):
        """Test version comparison."""
        v1 = VersionInfo("1.0.0")
        v2 = VersionInfo("2.0.0")
        
        assert v1 < v2
        assert v2 > v1
        assert v1 == "1.0.0"
    
    def test_version_properties(self):
        """Test version properties."""
        v = VersionInfo("1.2.3")
        
        assert v.major == 1
        assert v.minor == 2
        assert v.patch == 3
    
    def test_compare_versions(self):
        """Test compare static method."""
        assert VersionChecker.compare("1.0.0", "2.0.0") == -1
        assert VersionChecker.compare("2.0.0", "1.0.0") == 1
        assert VersionChecker.compare("1.0.0", "1.0.0") == 0
    
    def test_parse_requirement(self):
        """Test parsing requirement strings."""
        name, constraint = VersionChecker.parse_requirement("click>=8.0.0")
        assert name == "click"
        assert constraint == ">=8.0.0"
        
        name, constraint = VersionChecker.parse_requirement("requests")
        assert name == "requests"
        assert constraint is None
    
    def test_check_version_constraint(self):
        """Test version constraint checking."""
        assert VersionChecker.check_version_constraint("1.5.0", ">=1.0.0")
        assert not VersionChecker.check_version_constraint("0.5.0", ">=1.0.0")
        assert VersionChecker.check_version_constraint("1.0.0", "==1.0.0")
        assert not VersionChecker.check_version_constraint("1.0.1", "==1.0.0")


class TestDependencyResolver:
    """Tests for DependencyResolver class."""
    
    def test_add_plugin(self):
        """Test adding plugins to resolver."""
        resolver = DependencyResolver()
        info = PluginInfo(name="test", version="1.0.0")
        plugin = Plugin(info=info, state=PluginState.INSTALLED)
        
        resolver.add_plugin(plugin)
        
        assert "test" in resolver.installed_plugins
    
    def test_resolve_no_dependencies(self):
        """Test resolving plugin with no dependencies."""
        resolver = DependencyResolver()
        info = PluginInfo(name="test", version="1.0.0", dependencies=[])
        
        order, conflicts = resolver.resolve(info)
        
        assert "test" in order
        assert len(conflicts) == 0
    
    def test_get_dependents(self):
        """Test getting plugins that depend on another."""
        resolver = DependencyResolver()
        
        base_info = PluginInfo(name="base", version="1.0.0")
        base_plugin = Plugin(info=base_info, state=PluginState.ENABLED)
        resolver.add_plugin(base_plugin)
        
        dependent_info = PluginInfo(
            name="dependent",
            version="1.0.0",
            dependencies=["base>=1.0.0"],
        )
        dependent_plugin = Plugin(info=dependent_info, state=PluginState.ENABLED)
        resolver.add_plugin(dependent_plugin)
        
        dependents = resolver.get_dependents("base")
        
        assert "dependent" in dependents
    
    def test_can_uninstall(self):
        """Test checking if plugin can be uninstalled."""
        resolver = DependencyResolver()
        
        base_info = PluginInfo(name="base", version="1.0.0")
        base_plugin = Plugin(info=base_info, state=PluginState.ENABLED)
        resolver.add_plugin(base_plugin)
        
        can_uninstall, blocking = resolver.can_uninstall("base")
        assert can_uninstall
        
        dependent_info = PluginInfo(
            name="dependent",
            version="1.0.0",
            dependencies=["base>=1.0.0"],
        )
        dependent_plugin = Plugin(info=dependent_info, state=PluginState.ENABLED)
        resolver.add_plugin(dependent_plugin)
        
        can_uninstall, blocking = resolver.can_uninstall("base")
        assert not can_uninstall
        assert "dependent" in blocking


class TestPyPIClient:
    """Tests for PyPIClient class."""
    
    def setup_method(self):
        """Clear cache before each test."""
        PyPIClient.clear_cache()
    
    def test_get_latest_version_success(self):
        """Test fetching latest version from PyPI."""
        with patch('urllib.request.urlopen') as mock_urlopen:
            mock_response = Mock()
            mock_response.read.return_value = json.dumps({
                "info": {"version": "8.1.0"}
            }).encode('utf-8')
            mock_response.__enter__ = Mock(return_value=mock_response)
            mock_response.__exit__ = Mock(return_value=False)
            mock_urlopen.return_value = mock_response
            
            version = PyPIClient.get_latest_version("click")
            
            assert version == "8.1.0"
    
    def test_get_latest_version_not_found(self):
        """Test handling package not found on PyPI."""
        import urllib.error
        
        with patch('urllib.request.urlopen') as mock_urlopen:
            mock_urlopen.side_effect = urllib.error.HTTPError(
                "https://pypi.org/pypi/nonexistent/json",
                404, "Not Found", {}, None
            )
            
            version = PyPIClient.get_latest_version("nonexistent-package-xyz")
            
            assert version is None
    
    def test_get_latest_version_cached(self):
        """Test that version is cached."""
        with patch('urllib.request.urlopen') as mock_urlopen:
            mock_response = Mock()
            mock_response.read.return_value = json.dumps({
                "info": {"version": "2.0.0"}
            }).encode('utf-8')
            mock_response.__enter__ = Mock(return_value=mock_response)
            mock_response.__exit__ = Mock(return_value=False)
            mock_urlopen.return_value = mock_response
            
            PyPIClient.get_latest_version("test-package")
            PyPIClient.get_latest_version("test-package")
            
            assert mock_urlopen.call_count == 1
    
    def test_clear_cache(self):
        """Test clearing the cache."""
        PyPIClient._cache["test"] = ("1.0.0", "url")
        
        PyPIClient.clear_cache()
        
        assert len(PyPIClient._cache) == 0


class TestUpdateInfo:
    """Tests for UpdateInfo dataclass."""
    
    def test_update_info_create(self):
        """Test creating UpdateInfo."""
        info = UpdateInfo(
            package_name="click",
            current_version="7.0.0",
            latest_version="8.0.0",
            has_update=True
        )
        
        assert info.package_name == "click"
        assert info.current_version == "7.0.0"
        assert info.latest_version == "8.0.0"
        assert info.has_update is True
        assert info.error is None
    
    def test_update_info_with_error(self):
        """Test UpdateInfo with error."""
        info = UpdateInfo(
            package_name="test",
            current_version="1.0.0",
            latest_version="1.0.0",
            has_update=False,
            error="Network error"
        )
        
        assert info.error == "Network error"
        assert info.has_update is False


class TestVersionCheckerUpdates:
    """Tests for VersionChecker update functionality."""
    
    def setup_method(self):
        """Clear cache before each test."""
        PyPIClient.clear_cache()
    
    def test_check_for_update_available(self):
        """Test checking for update when one is available."""
        with patch.object(PyPIClient, 'get_latest_version', return_value="2.0.0"):
            info = VersionChecker.check_for_update("test-pkg", "1.0.0")
            
            assert info.has_update is True
            assert info.current_version == "1.0.0"
            assert info.latest_version == "2.0.0"
    
    def test_check_for_update_not_available(self):
        """Test checking for update when already latest."""
        with patch.object(PyPIClient, 'get_latest_version', return_value="1.0.0"):
            info = VersionChecker.check_for_update("test-pkg", "1.0.0")
            
            assert info.has_update is False
            assert info.current_version == "1.0.0"
            assert info.latest_version == "1.0.0"
    
    def test_check_for_update_package_not_found(self):
        """Test checking for update when package not found."""
        with patch.object(PyPIClient, 'get_latest_version', return_value=None):
            info = VersionChecker.check_for_update("nonexistent", "1.0.0")
            
            assert info.has_update is False
            assert info.error == "Package not found on PyPI"
    
    def test_check_dependency_updates(self):
        """Test checking updates for dependencies."""
        with patch.object(PyPIClient, 'get_latest_version') as mock_get:
            mock_get.side_effect = ["8.0.0", "3.0.0"]
            
            deps = ["click>=7.0.0", "requests>=2.0.0"]
            results = VersionChecker.check_dependency_updates(deps)
            
            assert len(results) == 2
            assert results[0].package_name == "click"
            assert results[1].package_name == "requests"
    
    def test_check_dependency_updates_empty(self):
        """Test checking updates for empty dependency list."""
        results = VersionChecker.check_dependency_updates([])
        
        assert len(results) == 0
