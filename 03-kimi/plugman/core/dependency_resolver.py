"""Dependency resolution for plugins."""

from typing import Dict, List, Optional, Set, Tuple
from collections import defaultdict
from dataclasses import dataclass

from .plugin import Plugin, PluginDependency
from ..utils.version import Version, VersionConstraint


@dataclass
class DependencyNode:
    """Node in dependency graph."""
    name: str
    version: str
    constraint: str
    plugin: Optional[Plugin] = None


class DependencyResolver:
    """Resolver for plugin dependencies."""
    
    def __init__(self, installed_plugins: Dict[str, Plugin]):
        self.installed = installed_plugins
        self.logger = self._get_logger()
    
    def _get_logger(self):
        from ..utils.logger import get_logger
        return get_logger("plugman.dependency")
    
    def resolve(self, plugin: Plugin) -> Tuple[bool, List[str], List[Plugin]]:
        """
        Resolve dependencies for a plugin.
        
        Returns:
            Tuple of (success, missing_dependencies, resolved_chain)
        """
        resolved: List[Plugin] = []
        missing: List[str] = []
        visited: Set[str] = set()
        
        def resolve_dep(dep: PluginDependency, chain: List[str]) -> bool:
            """Recursively resolve a dependency."""
            dep_key = f"{dep.name}@{dep.version_constraint}"
            
            if dep_key in visited:
                return True
            
            if dep.name in chain:
                self.logger.warning(f"Circular dependency detected: {' -> '.join(chain + [dep.name])}")
                return dep.optional
            
            visited.add(dep_key)
            
            found_plugin = self._find_matching_plugin(dep)
            
            if found_plugin:
                if found_plugin not in resolved:
                    resolved.append(found_plugin)
                    
                    for sub_dep in found_plugin.dependencies:
                        if not resolve_dep(sub_dep, chain + [dep.name]):
                            if not sub_dep.optional:
                                return False
                return True
            else:
                if dep.optional:
                    self.logger.info(f"Optional dependency not found: {dep.name} ({dep.version_constraint})")
                    return True
                else:
                    missing.append(f"{dep.name} ({dep.version_constraint})")
                    return False
        
        all_resolved = True
        for dependency in plugin.dependencies:
            if not resolve_dep(dependency, [plugin.metadata.name]):
                all_resolved = False
        
        return all_resolved, missing, resolved
    
    def _find_matching_plugin(self, dependency: PluginDependency) -> Optional[Plugin]:
        """Find a plugin matching the dependency constraint."""
        for plugin in self.installed.values():
            if plugin.metadata.name == dependency.name:
                try:
                    version = Version.parse(plugin.metadata.version)
                    if version.satisfies(dependency.version_constraint):
                        return plugin
                except ValueError:
                    continue
        return None
    
    def check_conflicts(self) -> List[Tuple[str, List[Plugin]]]:
        """Check for version conflicts among installed plugins."""
        name_to_plugins: Dict[str, List[Plugin]] = defaultdict(list)
        
        for plugin in self.installed.values():
            name_to_plugins[plugin.metadata.name].append(plugin)
        
        conflicts = []
        for name, plugins in name_to_plugins.items():
            if len(plugins) > 1:
                conflicts.append((name, plugins))
        
        return conflicts
    
    def get_dependency_tree(self, plugin: Plugin, depth: int = 0) -> str:
        """Get a string representation of the dependency tree."""
        lines = []
        indent = "  " * depth
        lines.append(f"{indent}{plugin.metadata.name}@{plugin.metadata.version}")
        
        for dep in plugin.dependencies:
            found = self._find_matching_plugin(dep)
            if found:
                lines.extend(self.get_dependency_tree(found, depth + 1).split('\n'))
            else:
                status = " (optional)" if dep.optional else " (missing!)"
                lines.append(f"{indent}  {dep.name}@{dep.version_constraint}{status}")
        
        return '\n'.join(lines)
    
    def topological_sort(self, plugins: List[Plugin]) -> List[Plugin]:
        """
        Perform topological sort on plugins based on dependencies.
        
        Returns plugins in order of dependency (dependencies first).
        """
        in_degree: Dict[str, int] = {p.id: 0 for p in plugins}
        graph: Dict[str, List[str]] = defaultdict(list)
        id_to_plugin: Dict[str, Plugin] = {p.id: p for p in plugins}
        
        for plugin in plugins:
            for dep in plugin.dependencies:
                found = self._find_matching_plugin(dep)
                if found and found.id in id_to_plugin:
                    graph[found.id].append(plugin.id)
                    in_degree[plugin.id] += 1
        
        queue = [p_id for p_id, degree in in_degree.items() if degree == 0]
        result = []
        
        while queue:
            p_id = queue.pop(0)
            result.append(id_to_plugin[p_id])
            
            for dependent_id in graph[p_id]:
                in_degree[dependent_id] -= 1
                if in_degree[dependent_id] == 0:
                    queue.append(dependent_id)
        
        if len(result) != len(plugins):
            self.logger.warning("Circular dependency detected in topological sort")
            remaining = [p for p in plugins if p not in result]
            result.extend(remaining)
        
        return result
