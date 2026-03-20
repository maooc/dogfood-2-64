"""Tests for dependency resolver."""

import unittest
from pathlib import Path

from plugman.core.dependency_resolver import DependencyResolver
from plugman.core.plugin import Plugin, PluginMetadata, PluginDependency, PluginStatus


class TestDependencyResolver(unittest.TestCase):
    """Test cases for DependencyResolver."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.plugins = {}
    
    def _create_plugin(self, name: str, version: str, deps: list = None) -> Plugin:
        """Helper to create a plugin."""
        meta = PluginMetadata(name=name, version=version)
        dependencies = []
        if deps:
            for dep_name, constraint in deps:
                dependencies.append(PluginDependency(name=dep_name, version_constraint=constraint))
        
        plugin = Plugin(
            metadata=meta,
            path=Path(f"/tmp/{name}"),
            dependencies=dependencies
        )
        self.plugins[plugin.id] = plugin
        return plugin
    
    def test_resolve_no_dependencies(self):
        """Test resolving plugin with no dependencies."""
        plugin = self._create_plugin("test", "1.0.0")
        resolver = DependencyResolver(self.plugins)
        
        resolved, missing, chain = resolver.resolve(plugin)
        self.assertTrue(resolved)
        self.assertEqual(len(missing), 0)
    
    def test_resolve_simple_dependency(self):
        """Test resolving simple dependency."""
        dep = self._create_plugin("dep", "1.0.0")
        plugin = self._create_plugin("test", "1.0.0", [("dep", ">=1.0.0")])
        
        resolver = DependencyResolver(self.plugins)
        resolved, missing, chain = resolver.resolve(plugin)
        
        self.assertTrue(resolved)
        self.assertEqual(len(missing), 0)
        self.assertEqual(len(chain), 1)
        self.assertEqual(chain[0].metadata.name, "dep")
    
    def test_resolve_missing_dependency(self):
        """Test resolving with missing dependency."""
        plugin = self._create_plugin("test", "1.0.0", [("missing", ">=1.0.0")])
        
        resolver = DependencyResolver(self.plugins)
        resolved, missing, chain = resolver.resolve(plugin)
        
        self.assertFalse(resolved)
        self.assertEqual(len(missing), 1)
    
    def test_resolve_optional_dependency(self):
        """Test resolving with optional missing dependency."""
        plugin = self._create_plugin("test", "1.0.0")
        plugin.dependencies.append(PluginDependency(
            name="optional",
            version_constraint=">=1.0.0",
            optional=True
        ))
        
        resolver = DependencyResolver(self.plugins)
        resolved, missing, chain = resolver.resolve(plugin)
        
        self.assertTrue(resolved)
        self.assertEqual(len(missing), 0)
    
    def test_resolve_version_mismatch(self):
        """Test resolving with version mismatch."""
        dep = self._create_plugin("dep", "1.0.0")
        plugin = self._create_plugin("test", "1.0.0", [("dep", ">=2.0.0")])
        
        resolver = DependencyResolver(self.plugins)
        resolved, missing, chain = resolver.resolve(plugin)
        
        self.assertFalse(resolved)
        self.assertEqual(len(missing), 1)
    
    def test_resolve_transitive_dependency(self):
        """Test resolving transitive dependencies."""
        base = self._create_plugin("base", "1.0.0")
        middle = self._create_plugin("middle", "1.0.0", [("base", ">=1.0.0")])
        top = self._create_plugin("top", "1.0.0", [("middle", ">=1.0.0")])
        
        resolver = DependencyResolver(self.plugins)
        resolved, missing, chain = resolver.resolve(top)
        
        self.assertTrue(resolved)
        self.assertEqual(len(chain), 2)
    
    def test_check_conflicts(self):
        """Test detecting version conflicts."""
        self._create_plugin("test", "1.0.0")
        self._create_plugin("test", "2.0.0")
        
        resolver = DependencyResolver(self.plugins)
        conflicts = resolver.check_conflicts()
        
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0][0], "test")
    
    def test_topological_sort(self):
        """Test topological sorting."""
        c = self._create_plugin("c", "1.0.0")
        b = self._create_plugin("b", "1.0.0", [("c", ">=1.0.0")])
        a = self._create_plugin("a", "1.0.0", [("b", ">=1.0.0")])
        
        resolver = DependencyResolver(self.plugins)
        sorted_plugins = resolver.topological_sort([a, b, c])
        
        names = [p.metadata.name for p in sorted_plugins]
        self.assertEqual(names, ["c", "b", "a"])


if __name__ == "__main__":
    unittest.main()
