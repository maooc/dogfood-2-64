"""Tests for the Plugin class."""

import pytest
from packaging.requirements import Requirement
from packaging.version import Version

from plugman.core import Plugin


class TestPlugin:
    """Test cases for Plugin class."""
    
    def test_plugin_creation(self, sample_plugin_data):
        """Test creating a plugin from data."""
        plugin = Plugin.from_dict(sample_plugin_data)
        
        assert plugin.name == sample_plugin_data["name"]
        assert plugin.version == sample_plugin_data["version"]
        assert plugin.description == sample_plugin_data["description"]
        assert plugin.author == sample_plugin_data["author"]
        assert plugin.dependencies == sample_plugin_data["dependencies"]
        assert plugin.enabled == sample_plugin_data["enabled"]
        assert plugin.installed == sample_plugin_data["installed"]
    
    def test_plugin_to_dict(self, sample_plugin):
        """Test converting plugin to dictionary."""
        plugin_dict = sample_plugin.to_dict()
        
        assert plugin_dict["name"] == sample_plugin.name
        assert plugin_dict["version"] == sample_plugin.version
        assert plugin_dict["description"] == sample_plugin.description
    
    def test_plugin_version_obj(self, sample_plugin):
        """Test version object property."""
        assert isinstance(sample_plugin.version_obj, Version)
        assert str(sample_plugin.version_obj) == sample_plugin.version
    
    def test_plugin_dependencies_parsed(self, sample_plugin):
        """Test parsed dependencies property."""
        deps = sample_plugin.dependencies_parsed
        assert len(deps) == 1
        assert isinstance(deps[0], Requirement)
        assert deps[0].name == "requests"
    
    def test_plugin_meets_requirement(self):
        """Test checking if plugin meets a requirement."""
        plugin = Plugin(name="test-plugin", version="2.1.0")
        
        # Test matching requirement
        req = Requirement("test-plugin>=2.0.0")
        assert plugin.meets_requirement(req)
        
        # Test non-matching requirement
        req = Requirement("test-plugin>=3.0.0")
        assert not plugin.meets_requirement(req)
        
        # Test different name
        req = Requirement("other-plugin>=2.0.0")
        assert not plugin.meets_requirement(req)
    
    def test_plugin_comparison(self):
        """Test plugin comparison."""
        plugin1 = Plugin(name="plugin-a", version="1.0.0")
        plugin2 = Plugin(name="plugin-a", version="2.0.0")
        plugin3 = Plugin(name="plugin-b", version="1.0.0")
        
        assert plugin1 < plugin2
        assert plugin2 > plugin1
        assert plugin1 < plugin3
        assert plugin3 > plugin2
    
    def test_plugin_equality(self):
        """Test plugin equality."""
        plugin1 = Plugin(name="test-plugin", version="1.0.0", description="First")
        plugin2 = Plugin(name="test-plugin", version="1.0.0", description="Second")
        plugin3 = Plugin(name="test-plugin", version="2.0.0")
        plugin4 = Plugin(name="other-plugin", version="1.0.0")
        
        # Same name and version should be equal regardless of other fields
        assert plugin1 == plugin2
        assert hash(plugin1) == hash(plugin2)
        
        # Different version or name should not be equal
        assert plugin1 != plugin3
        assert plugin1 != plugin4
    
    def test_plugin_post_init(self):
        """Test that __post_init__ correctly parses version and dependencies."""
        plugin = Plugin(
            name="test",
            version="1.2.3",
            dependencies=["requests>=2.0", "click>=8.0"]
        )
        
        assert isinstance(plugin.version_obj, Version)
        assert len(plugin.dependencies_parsed) == 2
        assert all(isinstance(d, Requirement) for d in plugin.dependencies_parsed)
    
    def test_plugin_default_values(self):
        """Test plugin default values."""
        plugin = Plugin(name="test-plugin", version="1.0.0")
        
        assert plugin.description == ""
        assert plugin.author == ""
        assert plugin.author_email == ""
        assert plugin.dependencies == []
        assert plugin.entry_point == ""
        assert plugin.enabled is False
        assert plugin.installed is False
        assert plugin.metadata == {}
        assert plugin.path is None
