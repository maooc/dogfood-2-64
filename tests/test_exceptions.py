"""Tests for custom exceptions."""

import pytest

from plugman.core import exceptions


class TestExceptions:
    """Test cases for custom exception classes."""
    
    def test_plugman_error_base_class(self):
        """Test that PlugmanError is the base class for all exceptions."""
        assert issubclass(exceptions.PluginNotFoundError, exceptions.PlugmanError)
        assert issubclass(exceptions.PluginAlreadyInstalledError, exceptions.PlugmanError)
        assert issubclass(exceptions.DependencyResolutionError, exceptions.PlugmanError)
        assert issubclass(exceptions.PluginLoadError, exceptions.PlugmanError)
        assert issubclass(exceptions.PluginValidationError, exceptions.PlugmanError)
        assert issubclass(exceptions.PluginDisabledError, exceptions.PlugmanError)
    
    def test_plugin_not_found_error_with_version(self):
        """Test PluginNotFoundError with version."""
        error = exceptions.PluginNotFoundError("my-plugin", "1.0.0")
        assert "Plugin 'my-plugin==1.0.0' not found" in str(error)
        assert error.plugin_name == "my-plugin"
        assert error.version == "1.0.0"
    
    def test_plugin_not_found_error_without_version(self):
        """Test PluginNotFoundError without version."""
        error = exceptions.PluginNotFoundError("my-plugin")
        assert "Plugin 'my-plugin' not found" in str(error)
        assert error.plugin_name == "my-plugin"
        assert error.version is None
    
    def test_plugin_already_installed_error(self):
        """Test PluginAlreadyInstalledError."""
        error = exceptions.PluginAlreadyInstalledError("my-plugin", "1.0.0")
        assert "Plugin 'my-plugin==1.0.0' is already installed" in str(error)
        assert error.plugin_name == "my-plugin"
        assert error.version == "1.0.0"
    
    def test_dependency_resolution_error(self):
        """Test DependencyResolutionError."""
        error = exceptions.DependencyResolutionError("Failed to resolve dependencies")
        assert "Failed to resolve dependencies" in str(error)
    
    def test_plugin_load_error(self):
        """Test PluginLoadError."""
        error = exceptions.PluginLoadError("my-plugin", "Import failed")
        assert "Failed to load plugin 'my-plugin': Import failed" in str(error)
        assert error.plugin_name == "my-plugin"
        assert error.reason == "Import failed"
    
    def test_plugin_validation_error(self):
        """Test PluginValidationError."""
        error = exceptions.PluginValidationError("my-plugin", "Invalid metadata")
        assert "Invalid plugin 'my-plugin': Invalid metadata" in str(error)
        assert error.plugin_name == "my-plugin"
        assert error.reason == "Invalid metadata"
    
    def test_plugin_disabled_error(self):
        """Test PluginDisabledError."""
        error = exceptions.PluginDisabledError("my-plugin")
        assert "Plugin 'my-plugin' is disabled" in str(error)
        assert error.plugin_name == "my-plugin"
    
    def test_exception_hierarchy(self):
        """Test that all exceptions can be caught by base class."""
        exceptions_list = [
            exceptions.PluginNotFoundError("test"),
            exceptions.PluginAlreadyInstalledError("test", "1.0"),
            exceptions.DependencyResolutionError("test"),
            exceptions.PluginLoadError("test", "reason"),
            exceptions.PluginValidationError("test", "reason"),
            exceptions.PluginDisabledError("test"),
        ]
        
        for exc in exceptions_list:
            assert isinstance(exc, exceptions.PlugmanError)
