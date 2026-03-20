"""Main plugin manager implementation."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
import shutil
import yaml

from plugman.core.plugin import Plugin, PluginInfo, PluginState
from plugman.core.loader import PluginLoader
from plugman.core.dependency import DependencyResolver, DependencyConflict
from plugman.core.version import VersionChecker, UpdateInfo


class PluginManagerError(Exception):
    """Base exception for plugin manager errors."""
    pass


class PluginNotFoundError(PluginManagerError):
    """Plugin not found error."""
    pass


class PluginAlreadyInstalledError(PluginManagerError):
    """Plugin already installed error."""
    pass


class DependencyConflictError(PluginManagerError):
    """Dependency conflict error."""
    pass


class PluginManager:
    """Main plugin manager class."""
    
    def __init__(self, plugins_dir: Optional[Path] = None):
        self.plugins_dir = plugins_dir or Path.home() / ".plugman" / "plugins"
        self.plugins_dir.mkdir(parents=True, exist_ok=True)
        
        self.state_file = self.plugins_dir / "plugins_state.json"
        self.loader = PluginLoader(self.plugins_dir)
        self.resolver = DependencyResolver()
        
        self.plugins: Dict[str, Plugin] = {}
        self._commands: Dict[str, Any] = {}
        
        self._load_state()
    
    def _load_state(self) -> None:
        """Load plugin state from disk."""
        if not self.state_file.exists():
            return
        
        try:
            with open(self.state_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            for name, plugin_data in data.get("plugins", {}).items():
                plugin = Plugin.from_dict(plugin_data)
                self.plugins[name] = plugin
                self.resolver.add_plugin(plugin)
                
                if plugin.is_enabled and plugin.info.entry_point:
                    try:
                        command = self.loader.load_entry_point(
                            plugin.path, 
                            plugin.info.entry_point, 
                            isolated=True
                        )
                        self._commands[name] = command
                    except Exception:
                        pass
        except (json.JSONDecodeError, KeyError) as e:
            pass
    
    def _save_state(self) -> None:
        """Save plugin state to disk."""
        data = {
            "version": "1.0",
            "plugins": {name: plugin.to_dict() for name, plugin in self.plugins.items()}
        }
        
        with open(self.state_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
    
    def _read_plugin_manifest(self, plugin_path: Path) -> PluginInfo:
        """Read plugin manifest (plugin.yaml, plugin.json, or pyproject.toml)."""
        plugin_yaml = plugin_path / "plugin.yaml"
        plugin_json = plugin_path / "plugin.json"
        pyproject_toml = plugin_path / "pyproject.toml"
        
        if plugin_yaml.exists():
            with open(plugin_yaml, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            return PluginInfo.from_yaml(data or {})
        
        if plugin_json.exists():
            with open(plugin_json, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return PluginInfo.from_dict(data)
        
        if pyproject_toml.exists():
            try:
                import tomllib
            except ImportError:
                import tomli as tomllib
            
            with open(pyproject_toml, 'rb') as f:
                data = tomllib.load(f)
            
            project = data.get("project", {})
            return PluginInfo(
                name=project.get("name", plugin_path.name),
                version=project.get("version", "0.0.0"),
                description=project.get("description", ""),
                author=project.get("authors", [{}])[0].get("name", "") if project.get("authors") else "",
                dependencies=project.get("dependencies", []),
                python_version=project.get("requires-python"),
                homepage=project.get("urls", {}).get("homepage"),
                license=project.get("license", {}).get("text", "") if isinstance(project.get("license"), dict) else project.get("license", ""),
            )
        
        raise ValueError(f"No plugin manifest found in {plugin_path}")
    
    def install(
        self, 
        source: Path, 
        enable: bool = False,
        isolated: bool = True
    ) -> Plugin:
        """
        Install a plugin from a source directory.
        
        Args:
            source: Path to plugin source directory
            enable: Whether to enable the plugin after installation
            isolated: Whether to load the plugin in isolated mode
            
        Returns:
            The installed Plugin object
        """
        if not source.exists():
            raise PluginNotFoundError(f"Plugin source not found: {source}")
        
        plugin_info = self._read_plugin_manifest(source)
        
        if plugin_info.name in self.plugins:
            raise PluginAlreadyInstalledError(f"Plugin already installed: {plugin_info.name}")
        
        install_order, conflicts = self.resolver.resolve(plugin_info)
        if conflicts:
            raise DependencyConflictError(
                f"Dependency conflicts: {'; '.join(str(c) for c in conflicts)}"
            )
        
        dest_path = self.loader.install_plugin_files(source, plugin_info.name)
        
        plugin = Plugin(
            info=plugin_info,
            state=PluginState.INSTALLED,
            path=dest_path,
            installed_at=datetime.now().isoformat(),
        )
        
        self.plugins[plugin_info.name] = plugin
        self.resolver.add_plugin(plugin)
        
        if enable:
            self.enable(plugin_info.name, isolated=isolated)
        
        self._save_state()
        return plugin
    
    def uninstall(self, plugin_name: str, force: bool = False) -> bool:
        """
        Uninstall a plugin.
        
        Args:
            plugin_name: Name of the plugin to uninstall
            force: Force uninstall even if other plugins depend on it
            
        Returns:
            True if successful
        """
        if plugin_name not in self.plugins:
            raise PluginNotFoundError(f"Plugin not found: {plugin_name}")
        
        plugin = self.plugins[plugin_name]
        
        can_uninstall, blocking = self.resolver.can_uninstall(plugin_name)
        if not can_uninstall and not force:
            raise PluginManagerError(
                f"Cannot uninstall {plugin_name}: enabled plugins depend on it: {', '.join(blocking)}"
            )
        
        if plugin.is_enabled:
            self.disable(plugin_name)
        
        self.loader.remove_plugin_files(plugin_name)
        self.loader.unload_module(f"plugman_plugin_{plugin_name}")
        
        del self.plugins[plugin_name]
        self.resolver.remove_plugin(plugin_name)
        
        if plugin_name in self._commands:
            del self._commands[plugin_name]
        
        self._save_state()
        return True
    
    def enable(self, plugin_name: str, isolated: bool = True) -> Plugin:
        """
        Enable a plugin.
        
        Args:
            plugin_name: Name of the plugin to enable
            isolated: Whether to load the plugin in isolated mode
            
        Returns:
            The enabled Plugin object
        """
        if plugin_name not in self.plugins:
            raise PluginNotFoundError(f"Plugin not found: {plugin_name}")
        
        plugin = self.plugins[plugin_name]
        
        if plugin.is_enabled:
            return plugin
        
        if not plugin.path or not plugin.path.exists():
            raise PluginNotFoundError(f"Plugin files not found: {plugin_name}")
        
        entry_point = plugin.info.entry_point
        if entry_point:
            try:
                command = self.loader.load_entry_point(
                    plugin.path, 
                    entry_point, 
                    isolated=isolated
                )
                self._commands[plugin_name] = command
            except Exception as e:
                raise PluginManagerError(f"Failed to load plugin entry point: {e}")
        
        plugin.state = PluginState.ENABLED
        plugin.enabled_at = datetime.now().isoformat()
        
        self._save_state()
        return plugin
    
    def disable(self, plugin_name: str) -> Plugin:
        """
        Disable a plugin.
        
        Args:
            plugin_name: Name of the plugin to disable
            
        Returns:
            The disabled Plugin object
        """
        if plugin_name not in self.plugins:
            raise PluginNotFoundError(f"Plugin not found: {plugin_name}")
        
        plugin = self.plugins[plugin_name]
        
        if plugin.state == PluginState.DISABLED:
            return plugin
        
        self.loader.unload_module(f"plugman_plugin_{plugin_name}")
        
        if plugin_name in self._commands:
            del self._commands[plugin_name]
        
        plugin.state = PluginState.DISABLED
        plugin.enabled_at = None
        
        self._save_state()
        return plugin
    
    def get_plugin(self, plugin_name: str) -> Optional[Plugin]:
        """Get a plugin by name."""
        return self.plugins.get(plugin_name)
    
    def list_plugins(self, state: Optional[PluginState] = None) -> List[Plugin]:
        """List all plugins, optionally filtered by state."""
        plugins = list(self.plugins.values())
        if state:
            plugins = [p for p in plugins if p.state == state]
        return plugins
    
    def get_command(self, plugin_name: str) -> Optional[Any]:
        """Get the command object for an enabled plugin."""
        return self._commands.get(plugin_name)
    
    def get_all_commands(self) -> Dict[str, Any]:
        """Get all loaded plugin commands."""
        return self._commands.copy()
    
    def check_updates(self, plugin_name: str) -> Optional[UpdateInfo]:
        """
        Check if a plugin has updates available from PyPI.
        
        Args:
            plugin_name: Name of the plugin to check
            
        Returns:
            UpdateInfo if plugin exists, None otherwise
        """
        plugin = self.get_plugin(plugin_name)
        if not plugin:
            return None
        
        return VersionChecker.check_for_update(
            plugin_name,
            plugin.version
        )
    
    def check_all_updates(self) -> Dict[str, UpdateInfo]:
        """
        Check updates for all installed plugins.
        
        Returns:
            Dictionary mapping plugin names to UpdateInfo
        """
        results = {}
        for plugin_name, plugin in self.plugins.items():
            results[plugin_name] = VersionChecker.check_for_update(
                plugin_name,
                plugin.version
            )
        return results
    
    def check_dependency_updates(self, plugin_name: str) -> List[UpdateInfo]:
        """
        Check for updates of plugin dependencies.
        
        Args:
            plugin_name: Name of the plugin
            
        Returns:
            List of UpdateInfo for each dependency
        """
        plugin = self.get_plugin(plugin_name)
        if not plugin:
            return []
        
        return VersionChecker.check_dependency_updates(plugin.info.dependencies)
    
    def check_dependencies(self, plugin_name: str) -> List[DependencyConflict]:
        """Check for dependency conflicts in a plugin."""
        plugin = self.get_plugin(plugin_name)
        if not plugin:
            return []
        
        _, conflicts = self.resolver.resolve(plugin.info)
        return conflicts
    
    def cleanup(self) -> None:
        """Cleanup resources."""
        self.loader.cleanup()
