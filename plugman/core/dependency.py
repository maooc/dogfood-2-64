"""Dependency resolution for plugins."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple
from collections import defaultdict

from plugman.core.plugin import Plugin, PluginInfo
from plugman.core.version import VersionChecker


@dataclass
class DependencyNode:
    """Node in dependency graph."""
    name: str
    version: str
    dependencies: List[str] = field(default_factory=list)
    dependents: List[str] = field(default_factory=list)


@dataclass
class DependencyConflict:
    """Represents a dependency conflict."""
    plugin_name: str
    required_by: str
    required_version: str
    installed_version: Optional[str] = None
    
    def __str__(self) -> str:
        msg = f"Conflict: {self.plugin_name}"
        if self.installed_version:
            msg += f" (installed: {self.installed_version})"
        msg += f" required by {self.required_by}"
        if self.required_version:
            msg += f" needs {self.required_version}"
        return msg


class DependencyResolver:
    """Resolve plugin dependencies with topological sorting."""
    
    def __init__(self):
        self.graph: Dict[str, DependencyNode] = {}
        self.installed_plugins: Dict[str, Plugin] = {}
    
    def add_plugin(self, plugin: Plugin) -> None:
        """Add a plugin to the resolver."""
        self.installed_plugins[plugin.name] = plugin
        node = DependencyNode(
            name=plugin.name,
            version=plugin.version,
            dependencies=list(plugin.info.dependencies),
        )
        self.graph[plugin.name] = node
    
    def remove_plugin(self, plugin_name: str) -> None:
        """Remove a plugin from the resolver."""
        if plugin_name in self.installed_plugins:
            del self.installed_plugins[plugin_name]
        if plugin_name in self.graph:
            del self.graph[plugin_name]
    
    def resolve(self, plugin_info: PluginInfo) -> Tuple[List[str], List[DependencyConflict]]:
        """
        Resolve dependencies for a plugin.
        Returns (install_order, conflicts).
        """
        conflicts: List[DependencyConflict] = []
        install_order: List[str] = []
        visited: Set[str] = set()
        temp_visited: Set[str] = set()
        
        def visit(name: str, version_constraint: Optional[str], required_by: str) -> bool:
            if name in temp_visited:
                return True
            
            if name in visited:
                if name in self.installed_plugins:
                    installed = self.installed_plugins[name]
                    if version_constraint and not VersionChecker.check_version_constraint(
                        installed.version, version_constraint
                    ):
                        conflicts.append(DependencyConflict(
                            plugin_name=name,
                            required_by=required_by,
                            required_version=version_constraint,
                            installed_version=installed.version,
                        ))
                return True
            
            temp_visited.add(name)
            
            if name in self.installed_plugins:
                visited.add(name)
                temp_visited.discard(name)
                return True
            
            visited.add(name)
            temp_visited.discard(name)
            install_order.append(name)
            return True
        
        for dep in plugin_info.dependencies:
            pkg_name, constraint = VersionChecker.parse_requirement(dep)
            visit(pkg_name, constraint, plugin_info.name)
        
        if plugin_info.name not in visited:
            install_order.append(plugin_info.name)
        
        return install_order, conflicts
    
    def check_circular_dependencies(self, plugin_info: PluginInfo) -> List[List[str]]:
        """Check for circular dependencies."""
        cycles: List[List[str]] = []
        visited: Set[str] = set()
        rec_stack: Set[str] = set()
        path: List[str] = []
        
        def dfs(name: str, deps: List[str]) -> None:
            visited.add(name)
            rec_stack.add(name)
            path.append(name)
            
            for dep in deps:
                pkg_name, _ = VersionChecker.parse_requirement(dep)
                if pkg_name not in visited:
                    if pkg_name in self.graph:
                        dfs(pkg_name, self.graph[pkg_name].dependencies)
                elif pkg_name in rec_stack:
                    cycle_start = path.index(pkg_name)
                    cycles.append(path[cycle_start:] + [pkg_name])
            
            path.pop()
            rec_stack.discard(name)
        
        dfs(plugin_info.name, plugin_info.dependencies)
        return cycles
    
    def get_dependents(self, plugin_name: str) -> List[str]:
        """Get all plugins that depend on the given plugin."""
        dependents: List[str] = []
        for name, plugin in self.installed_plugins.items():
            for dep in plugin.info.dependencies:
                pkg_name, _ = VersionChecker.parse_requirement(dep)
                if pkg_name == plugin_name:
                    dependents.append(name)
        return dependents
    
    def can_uninstall(self, plugin_name: str) -> Tuple[bool, List[str]]:
        """
        Check if a plugin can be safely uninstalled.
        Returns (can_uninstall, blocking_plugins).
        """
        dependents = self.get_dependents(plugin_name)
        enabled_dependents = [
            name for name in dependents
            if name in self.installed_plugins and 
            self.installed_plugins[name].is_enabled
        ]
        return len(enabled_dependents) == 0, enabled_dependents
    
    def topological_sort(self, plugins: List[Plugin]) -> List[str]:
        """Sort plugins in dependency order."""
        result: List[str] = []
        visited: Set[str] = set()
        temp_visited: Set[str] = set()
        
        def visit(plugin: Plugin) -> None:
            if plugin.name in temp_visited:
                raise ValueError(f"Circular dependency detected involving {plugin.name}")
            if plugin.name in visited:
                return
            
            temp_visited.add(plugin.name)
            
            for dep in plugin.info.dependencies:
                pkg_name, _ = VersionChecker.parse_requirement(dep)
                if pkg_name in {p.name for p in plugins}:
                    dep_plugin = next(p for p in plugins if p.name == pkg_name)
                    visit(dep_plugin)
            
            temp_visited.discard(plugin.name)
            visited.add(plugin.name)
            result.append(plugin.name)
        
        for plugin in plugins:
            if plugin.name not in visited:
                visit(plugin)
        
        return result
