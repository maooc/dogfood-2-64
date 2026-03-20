"""Tests for version checking functionality."""

import pytest
from unittest.mock import patch, MagicMock
from packaging.version import Version

from plugman.core import PluginManager, Plugin


class TestVersionCheck:
    """Test cases for version checking functionality."""
    
    def test_check_plugin_updates_up_to_date(self, plugin_manager):
        """Test checking updates when plugin is up to date."""
        plugin = Plugin(name="requests", version="2.31.0", installed=True, path="/tmp/test")
        
        with patch.object(plugin_manager, '_fetch_latest_version_from_pypi') as mock_fetch:
            mock_fetch.return_value = (Version("2.31.0"), False)
            
            result = plugin_manager.check_plugin_updates(plugin)
            
            assert result["current_version"] == Version("2.31.0")
            assert result["latest_version"] == Version("2.31.0")
            assert result["update_available"] is False
            assert result["status"] == "up_to_date"
            mock_fetch.assert_called_once_with("requests")
    
    def test_check_plugin_updates_update_available(self, plugin_manager):
        """Test checking updates when an update is available."""
        plugin = Plugin(name="requests", version="2.28.0", installed=True, path="/tmp/test")
        
        with patch.object(plugin_manager, '_fetch_latest_version_from_pypi') as mock_fetch:
            mock_fetch.return_value = (Version("2.31.0"), False)
            
            result = plugin_manager.check_plugin_updates(plugin)
            
            assert result["update_available"] is True
            assert result["status"] == "update_available"
    
    def test_check_plugin_updates_not_found(self, plugin_manager):
        """Test checking updates when plugin is not found on PyPI."""
        plugin = Plugin(name="my-custom-private-plugin", version="1.0.0", installed=True, path="/tmp/test")
        
        with patch.object(plugin_manager, '_fetch_latest_version_from_pypi') as mock_fetch:
            mock_fetch.return_value = (None, False)
            
            result = plugin_manager.check_plugin_updates(plugin)
            
            assert result["latest_version"] is None
            assert result["update_available"] is False
            assert result["status"] == "not_found"
    
    def test_check_plugin_updates_ahead_of_latest(self, plugin_manager):
        """Test checking updates when plugin version is ahead of latest."""
        plugin = Plugin(name="requests", version="3.0.0", installed=True, path="/tmp/test")
        
        with patch.object(plugin_manager, '_fetch_latest_version_from_pypi') as mock_fetch:
            mock_fetch.return_value = (Version("2.31.0"), False)
            
            result = plugin_manager.check_plugin_updates(plugin)
            
            assert result["update_available"] is False
            assert result["status"] == "ahead_of_latest"
    
    def test_fetch_latest_version_from_pypi_caching(self, plugin_manager):
        """Test that PyPI version fetching uses caching."""
        with patch('plugman.core.plugin_manager._pypi_cache', {}) as mock_cache:
            with patch('urllib.request.urlopen') as mock_urlopen:
                # Mock response
                mock_response = MagicMock()
                mock_response.read.return_value = b'{"info": {"version": "2.31.0"}}'
                mock_urlopen.return_value.__enter__.return_value = mock_response
                
                # First call - should make HTTP request
                result1 = plugin_manager._fetch_latest_version_from_pypi("requests")
                
                # Second call - should use cache
                result2 = plugin_manager._fetch_latest_version_from_pypi("requests")
                
                assert mock_urlopen.call_count == 1  # Only one HTTP request
                assert result1 == result2


class TestDependencyCheck:
    """Test cases for dependency checking functionality."""
    
    def test_check_dependencies_all_satisfied(self, plugin_manager):
        """Test checking dependencies when all are satisfied."""
        plugin = Plugin(
            name="test-plugin",
            version="1.0.0",
            dependencies=["requests>=2.0.0", "click>=8.0.0"],
            installed=True,
            path="/tmp/test",
        )
        
        # Add satisfied dependencies to registry
        requests_plugin = Plugin(name="requests", version="2.31.0", installed=True)
        click_plugin = Plugin(name="click", version="8.1.0", installed=True)
        
        plugin_manager._registry["requests"] = {"2.31.0": requests_plugin}
        plugin_manager._registry["click"] = {"8.1.0": click_plugin}
        
        result = plugin_manager.check_dependencies(plugin)
        
        assert result["satisfied"] is True
        assert len(result["missing"]) == 0
        assert len(result["outdated"]) == 0
        assert len(result["satisfied_deps"]) == 2
    
    def test_check_dependencies_missing(self, plugin_manager):
        """Test checking dependencies when some are missing."""
        plugin = Plugin(
            name="test-plugin",
            version="1.0.0",
            dependencies=["requests>=2.0.0", "missing-package>=1.0.0"],
            installed=True,
            path="/tmp/test",
        )
        
        # Add only requests to registry
        requests_plugin = Plugin(name="requests", version="2.31.0", installed=True)
        plugin_manager._registry["requests"] = {"2.31.0": requests_plugin}
        
        result = plugin_manager.check_dependencies(plugin)
        
        assert result["satisfied"] is False
        assert len(result["missing"]) == 1
        assert str(result["missing"][0]) == "missing-package>=1.0.0"
        assert len(result["outdated"]) == 0
        assert len(result["satisfied_deps"]) == 1
    
    def test_check_dependencies_outdated(self, plugin_manager):
        """Test checking dependencies when some are outdated."""
        plugin = Plugin(
            name="test-plugin",
            version="1.0.0",
            dependencies=["requests>=2.30.0"],
            installed=True,
            path="/tmp/test",
        )
        
        # Add outdated version
        requests_plugin = Plugin(name="requests", version="2.28.0", installed=True)
        plugin_manager._registry["requests"] = {"2.28.0": requests_plugin}
        
        result = plugin_manager.check_dependencies(plugin)
        
        assert result["satisfied"] is False
        assert len(result["missing"]) == 0
        assert len(result["outdated"]) == 1
        assert str(result["outdated"][0][0]) == "requests>=2.30.0"  # The requirement
        assert result["outdated"][0][1] == Version("2.28.0")  # Current version
    
    def test_check_dependencies_not_installed(self, plugin_manager):
        """Test checking dependencies when dependency exists but is not installed."""
        plugin = Plugin(
            name="test-plugin",
            version="1.0.0",
            dependencies=["requests>=2.0.0"],
            installed=True,
            path="/tmp/test",
        )
        
        # Add but mark as not installed
        requests_plugin = Plugin(name="requests", version="2.31.0", installed=False)
        plugin_manager._registry["requests"] = {"2.31.0": requests_plugin}
        
        result = plugin_manager.check_dependencies(plugin)
        
        assert result["satisfied"] is False
        assert len(result["missing"]) == 1
        assert len(result["outdated"]) == 0
        assert len(result["satisfied_deps"]) == 0


class TestCommandParsing:
    """Test cases for command function parsing."""
    
    def test_parse_command_function_valid(self, plugin_manager, mock_plugin_dir):
        """Test parsing a valid command function string."""
        plugin_path = str(mock_plugin_dir)
        
        func = plugin_manager._parse_command_function("mock_plugin.commands:hello", plugin_path)
        
        assert callable(func)
        # Function should have the correct name or be from the correct module
    
    def test_parse_command_function_invalid_format(self, plugin_manager):
        """Test parsing an invalid command function string."""
        func = plugin_manager._parse_command_function("invalid_format", "/tmp")
        assert func is None
        
        func = plugin_manager._parse_command_function("", "/tmp")
        assert func is None
        
        func = plugin_manager._parse_command_function(None, "/tmp")
        assert func is None
    
    def test_parse_command_function_nonexistent_module(self, plugin_manager):
        """Test parsing a command function with non-existent module."""
        func = plugin_manager._parse_command_function("nonexistent.module:function", "/tmp")
        assert func is None
    
    def test_parse_command_function_nonexistent_function(self, plugin_manager, mock_plugin_dir):
        """Test parsing a command function with non-existent function."""
        plugin_path = str(mock_plugin_dir)
        
        func = plugin_manager._parse_command_function("mock_plugin.commands:nonexistent_func", plugin_path)
        assert func is None
    
    def test_parse_command_function_not_callable(self, plugin_manager, mock_plugin_dir):
        """Test parsing a command function that is not callable."""
        plugin_path = str(mock_plugin_dir)
        
        # Point to a variable instead of a function
        func = plugin_manager._parse_command_function("mock_plugin:__version__", plugin_path)
        assert func is None
