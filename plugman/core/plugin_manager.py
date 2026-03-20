"""Core plugin manager implementation."""

import os
import sys
import importlib
import importlib.util
import subprocess
import shutil
from typing import Dict, List, Optional, Set, Tuple, Any
from pathlib import Path
from packaging.requirements import Requirement
from packaging.version import Version, parse
import yaml

from .plugin import Plugin
from .exceptions import (
    PluginNotFoundError,
    PluginAlreadyInstalledError,
    DependencyResolutionError,
    PluginLoadError,
    PluginValidationError,
    PluginDisabledError,
)

# Global cache for PyPI package information
_pypi_cache: Dict[str, Tuple[Version, bool]] = {}


class PluginManager:
    """Manages plugins including installation, loading, and state tracking."""
    
    def __init__(self, plugins_dir: Optional[str] = None, config_dir: Optional[str] = None):
        """Initialize plugin manager.
        
        Args:
            plugins_dir: Directory to store installed plugins
            config_dir: Directory to store configuration
        """
        self._home_dir = Path.home() / ".plugman"
        self._plugins_dir = Path(plugins_dir) if plugins_dir else self._home_dir / "plugins"
        self._config_dir = Path(config_dir) if config_dir else self._home_dir / "config"
        self._registry_path = self._config_dir / "registry.yaml"
        
        # Create directories
        self._plugins_dir.mkdir(parents=True, exist_ok=True)
        self._config_dir.mkdir(parents=True, exist_ok=True)
        
        # Load plugin registry
        self._registry: Dict[str, Dict[str, Plugin]] = {}  # name -> {version: plugin}
        self._enabled_plugins: Set[str] = set()  # name of enabled plugins
        self._loaded_plugins: Dict[str, Any] = {}  # name -> loaded module
        
        self._load_registry()
        self._load_enabled_plugins()
    
    def _load_registry(self) -> None:
        """Load plugin registry from file."""
        if self._registry_path.exists():
            with open(self._registry_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
                self._registry = {
                    name: {
                        version: Plugin.from_dict(plugin_data)
                        for version, plugin_data in versions.items()
                    }
                    for name, versions in data.get("plugins", {}).items()
                }
    
    def _save_registry(self) -> None:
        """Save plugin registry to file."""
        data = {
            "plugins": {
                name: {
                    version: plugin.to_dict()
                    for version, plugin in versions.items()
                }
                for name, versions in self._registry.items()
            }
        }
        with open(self._registry_path, "w", encoding="utf-8") as f:
            yaml.safe_dump(data, f, default_flow_style=False)
    
    def _load_enabled_plugins(self) -> None:
        """Load list of enabled plugins."""
        enabled_path = self._config_dir / "enabled.yaml"
        if enabled_path.exists():
            with open(enabled_path, "r", encoding="utf-8") as f:
                self._enabled_plugins = set(yaml.safe_load(f) or [])
    
    def _fetch_latest_version_from_pypi(self, package_name: str) -> Tuple[Optional[Version], bool]:
        """Fetch the latest version of a package from PyPI.
        
        Args:
            package_name: Name of the package to check
            
        Returns:
            Tuple of (latest_version, is_prerelease)
            If package not found, returns (None, False)
        """
        global _pypi_cache
        
        if package_name in _pypi_cache:
            return _pypi_cache[package_name]
        
        try:
            import json
            from urllib import request
            
            url = f"https://pypi.org/pypi/{package_name}/json"
            with request.urlopen(url, timeout=5) as response:
                data = json.loads(response.read().decode())
                latest_version_str = data["info"]["version"]
                is_prerelease = Version(latest_version_str).is_prerelease
                latest_version = Version(latest_version_str)
                result = (latest_version, is_prerelease)
                _pypi_cache[package_name] = result
                return result
        except Exception:
            # Silently fail, return None
            return (None, False)
    
    def _parse_command_function(self, func_spec: str, plugin_path: str) -> Optional[Any]:
        """Parse a function specification string like 'module:function' into a callable.
        
        Args:
            func_spec: Function specification in format 'module_name:function_name'
            plugin_path: Path to the plugin directory for import resolution
            
        Returns:
            Callable function or None if parsing failed
        """
        if not func_spec or ":" not in func_spec:
            return None
        
        try:
            module_name, func_name = func_spec.rsplit(":", 1)
            
            # Import the module with plugin path precedence
            sys.path.insert(0, plugin_path)
            try:
                if module_name in sys.modules:
                    del sys.modules[module_name]
                
                module = importlib.import_module(module_name)
                func = getattr(module, func_name, None)
                
                if callable(func):
                    return func
                return None
            finally:
                sys.path.pop(0)
                if module_name in sys.modules:
                    del sys.modules[module_name]
        except Exception:
            return None
    
    def _save_enabled_plugins(self) -> None:
        """Save list of enabled plugins."""
        enabled_path = self._config_dir / "enabled.yaml"
        with open(enabled_path, "w", encoding="utf-8") as f:
            yaml.safe_dump(list(self._enabled_plugins), f)
    
    def get_plugin(self, name: str, version: Optional[str] = None) -> Plugin:
        """Get a plugin by name and optionally version.
        
        If version is None, returns the latest installed version.
        """
        if name not in self._registry:
            raise PluginNotFoundError(name)
        
        versions = self._registry[name]
        if not versions:
            raise PluginNotFoundError(name)
        
        if version:
            if version not in versions:
                raise PluginNotFoundError(name, version)
            return versions[version]
        
        # Return latest version
        return max(versions.values(), key=lambda p: p.version_obj)
    
    def list_plugins(self, installed_only: bool = True, enabled_only: bool = False) -> List[Plugin]:
        """List all plugins.
        
        Args:
            installed_only: Only list installed plugins
            enabled_only: Only list enabled plugins
            
        Returns:
            List of plugins sorted by name and version
        """
        plugins: List[Plugin] = []
        
        for versions in self._registry.values():
            for plugin in versions.values():
                if installed_only and not plugin.installed:
                    continue
                if enabled_only and not plugin.enabled:
                    continue
                plugins.append(plugin)
        
        return sorted(plugins)
    
    def install_plugin(self, name: str, version: Optional[str] = None, source: Optional[str] = None, install_deps: bool = True) -> Plugin:
        """Install a plugin.
        
        Args:
            name: Name of the plugin to install
            version: Optional specific version to install
            source: Optional source path or URL
            install_deps: Whether to install dependencies
            
        Returns:
            The installed plugin
            
        Raises:
            PluginAlreadyInstalledError: If the plugin is already installed
            DependencyResolutionError: If dependency resolution fails
        """
        # Check if already installed
        try:
            existing = self.get_plugin(name, version)
            if existing.installed:
                raise PluginAlreadyInstalledError(name, existing.version)
        except PluginNotFoundError:
            pass
        
        # Create plugin directory
        plugin_dir = self._plugins_dir / name
        plugin_dir.mkdir(exist_ok=True)
        
        # Install via pip
        install_cmd = [sys.executable, "-m", "pip", "install", "--target", str(plugin_dir)]
        if source:
            install_cmd.append(source)
        else:
            pkg_spec = f"{name}=={version}" if version else name
            install_cmd.append(pkg_spec)
        
        try:
            subprocess.run(install_cmd, check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError as e:
            raise DependencyResolutionError(f"Failed to install {name}: {e.stderr}")
        
        # Discover plugin metadata
        plugin = self._discover_plugin_metadata(name, plugin_dir)
        plugin.installed = True
        plugin.path = str(plugin_dir)
        
        # Install dependencies if requested
        if install_deps and plugin.dependencies:
            self._install_plugin_dependencies(plugin)
        
        # Register plugin
        if name not in self._registry:
            self._registry[name] = {}
        self._registry[name][plugin.version] = plugin
        
        self._save_registry()
        
        # Auto-enable new plugins
        self.enable_plugin(name)
        
        return plugin
    
    def _install_plugin_dependencies(self, plugin: Plugin) -> None:
        """Install dependencies for a plugin.
        
        Args:
            plugin: The plugin to install dependencies for
            
        Raises:
            DependencyResolutionError: If dependency installation fails
        """
        if not plugin.dependencies:
            return
        
        plugin_dir = Path(plugin.path) if plugin.path else self._plugins_dir / plugin.name
        plugin_dir.mkdir(exist_ok=True)
        
        for dep in plugin.dependencies:
            try:
                # Check if dependency is already installed
                dep_req = Requirement(dep)
                try:
                    dep_plugin = self.get_plugin(dep_req.name)
                    if dep_plugin.installed and dep_plugin.meets_requirement(dep_req):
                        continue  # Already satisfied
                except PluginNotFoundError:
                    pass
                
                # Install dependency
                install_cmd = [
                    sys.executable, "-m", "pip", "install", 
                    "--target", str(plugin_dir),
                    dep
                ]
                subprocess.run(install_cmd, check=True, capture_output=True, text=True)
            except subprocess.CalledProcessError as e:
                raise DependencyResolutionError(f"Failed to install dependency {dep}: {e.stderr}")
            except Exception as e:
                raise DependencyResolutionError(f"Invalid dependency {dep}: {e}")
    
    def check_plugin_updates(self, plugin: Plugin) -> Dict[str, Any]:
        """Check for available updates for a plugin.
        
        Args:
            plugin: The plugin to check
            
        Returns:
            Dictionary with update information:
            {
                "current_version": Version,
                "latest_version": Optional[Version],
                "update_available": bool,
                "is_prerelease": bool,
                "status": str
            }
        """
        current_version = plugin.version_obj
        latest_version, is_prerelease = self._fetch_latest_version_from_pypi(plugin.name)
        
        result = {
            "current_version": current_version,
            "latest_version": latest_version,
            "update_available": False,
            "is_prerelease": is_prerelease,
            "status": "unknown"
        }
        
        if latest_version is None:
            result["status"] = "not_found"
            return result
        
        if latest_version > current_version:
            result["update_available"] = True
            result["status"] = "update_available"
        elif latest_version == current_version:
            result["status"] = "up_to_date"
        else:
            result["status"] = "ahead_of_latest"
        
        return result
    
    def check_dependencies(self, plugin: Plugin) -> Dict[str, Any]:
        """Check if all dependencies for a plugin are satisfied.
        
        Args:
            plugin: The plugin to check
            
        Returns:
            Dictionary with dependency check results:
            {
                "satisfied": bool,
                "missing": List[Requirement],
                "outdated": List[Tuple[Requirement, Version]],
                "satisfied_deps": List[Tuple[Requirement, Version]]
            }
        """
        missing: List[Requirement] = []
        outdated: List[Tuple[Requirement, Version]] = []
        satisfied: List[Tuple[Requirement, Version]] = []
        
        for dep_str in plugin.dependencies:
            dep_req = Requirement(dep_str)
            try:
                dep_plugin = self.get_plugin(dep_req.name)
                if not dep_plugin.installed:
                    missing.append(dep_req)
                elif dep_plugin.meets_requirement(dep_req):
                    satisfied.append((dep_req, dep_plugin.version_obj))
                else:
                    outdated.append((dep_req, dep_plugin.version_obj))
            except PluginNotFoundError:
                missing.append(dep_req)
        
        return {
            "satisfied": len(missing) == 0 and len(outdated) == 0,
            "missing": missing,
            "outdated": outdated,
            "satisfied_deps": satisfied
        }
    
    def _discover_plugin_metadata(self, name: str, plugin_dir: Path) -> Plugin:
        """Discover plugin metadata from installed package."""
        # Add plugin dir to path temporarily
        sys.path.insert(0, str(plugin_dir))
        
        try:
            # Try to import the plugin
            spec = importlib.util.find_spec(name)
            if spec is None:
                raise PluginValidationError(name, "Could not find plugin module")
            
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)  # type: ignore
            
            # Extract metadata
            version = getattr(module, "__version__", "0.1.0")
            description = getattr(module, "__doc__", "").strip().split("\n")[0] if module.__doc__ else ""
            
            # Look for plugman specific metadata
            plugman_metadata = getattr(module, "__plugman__", {})
            entry_point = plugman_metadata.get("entry_point", f"{name}.cli:main")
            dependencies = plugman_metadata.get("dependencies", [])
            author = plugman_metadata.get("author", "")
            author_email = plugman_metadata.get("author_email", "")
            
            return Plugin(
                name=name,
                version=version,
                description=description,
                author=author,
                author_email=author_email,
                dependencies=dependencies,
                entry_point=entry_point,
            )
        except Exception as e:
            raise PluginValidationError(name, f"Failed to discover metadata: {e}")
        finally:
            sys.path.pop(0)
    
    def uninstall_plugin(self, name: str, version: Optional[str] = None) -> None:
        """Uninstall a plugin.
        
        Args:
            name: Name of the plugin to uninstall
            version: Optional specific version to uninstall
            
        Raises:
            PluginNotFoundError: If the plugin is not found
        """
        plugin = self.get_plugin(name, version)
        if not plugin.installed:
            raise PluginNotFoundError(name, version)
        
        # Disable first
        if plugin.enabled:
            self.disable_plugin(name)
        
        # Remove plugin directory
        if plugin.path:
            shutil.rmtree(plugin.path, ignore_errors=True)
        
        # Remove from registry
        del self._registry[name][plugin.version]
        if not self._registry[name]:
            del self._registry[name]
        
        self._save_registry()
    
    def enable_plugin(self, name: str) -> None:
        """Enable a plugin.
        
        Args:
            name: Name of the plugin to enable
            
        Raises:
            PluginNotFoundError: If the plugin is not found
        """
        plugin = self.get_plugin(name)
        if not plugin.installed:
            raise PluginNotFoundError(name)
        
        # Mark all versions as enabled (for simplicity, we enable by name)
        for p in self._registry[name].values():
            p.enabled = True
        
        self._enabled_plugins.add(name)
        self._save_enabled_plugins()
        self._save_registry()
        
        # Load the plugin
        self._load_plugin(name)
    
    def disable_plugin(self, name: str) -> None:
        """Disable a plugin.
        
        Args:
            name: Name of the plugin to disable
        """
        if name in self._registry:
            for p in self._registry[name].values():
                p.enabled = False
        
        self._enabled_plugins.discard(name)
        self._save_enabled_plugins()
        self._save_registry()
        
        # Unload if loaded
        if name in self._loaded_plugins:
            del self._loaded_plugins[name]
    
    def _load_plugin(self, name: str) -> Any:
        """Load a plugin module.
        
        Args:
            name: Name of the plugin to load
            
        Returns:
            The loaded plugin module
            
        Raises:
            PluginLoadError: If loading fails
            PluginDisabledError: If the plugin is disabled
        """
        if name in self._loaded_plugins:
            return self._loaded_plugins[name]
        
        if name not in self._enabled_plugins:
            raise PluginDisabledError(name)
        
        plugin = self.get_plugin(name)
        if not plugin.path:
            raise PluginLoadError(name, "Plugin path not set")
        
        # Isolated load
        sys.path.insert(0, plugin.path)
        try:
            if name in sys.modules:
                del sys.modules[name]
            
            module = importlib.import_module(name)
            self._loaded_plugins[name] = module
            return module
        except Exception as e:
            raise PluginLoadError(name, str(e))
        finally:
            sys.path.pop(0)
    
    def load_enabled_plugins(self) -> Dict[str, Any]:
        """Load all enabled plugins.
        
        Returns:
            Dictionary of loaded plugin modules
        """
        for name in self._enabled_plugins:
            try:
                self._load_plugin(name)
            except Exception as e:
                print(f"Warning: Failed to load plugin '{name}': {e}", file=sys.stderr)
        
        return self._loaded_plugins
    
    def get_loaded_plugin(self, name: str) -> Any:
        """Get a loaded plugin module.
        
        Args:
            name: Name of the plugin
            
        Returns:
            The loaded plugin module
            
        Raises:
            PluginDisabledError: If the plugin is not loaded
        """
        if name not in self._loaded_plugins:
            raise PluginDisabledError(name)
        return self._loaded_plugins[name]
    
    def resolve_dependencies(self, plugin: Plugin) -> List[Tuple[str, Optional[str]]]:
        """Resolve dependencies for a plugin.
        
        Args:
            plugin: The plugin to resolve dependencies for
            
        Returns:
            List of (name, version) tuples representing dependencies
            
        Raises:
            DependencyResolutionError: If dependency resolution fails
        """
        resolved: List[Tuple[str, Optional[str]]] = []
        
        for req in plugin.dependencies_parsed:
            # Check if dependency is already installed and meets requirements
            try:
                dep_plugin = self.get_plugin(req.name)
                if dep_plugin.installed and dep_plugin.meets_requirement(req):
                    resolved.append((req.name, dep_plugin.version))
                    continue
            except PluginNotFoundError:
                pass
            
            # Need to install this dependency
            resolved.append((req.name, str(req.specifier)))
        
        return resolved
    
    def get_plugin_commands(self) -> Dict[str, Tuple[Any, str]]:
        """Get CLI commands from all loaded plugins.
        
        Returns:
            Dictionary of command names to (command_function, help_text) tuples
        """
        commands = {}
        
        for name, module in self._loaded_plugins.items():
            try:
                # Get plugin info from registry for path access
                try:
                    plugin = self.get_plugin(name)
                    plugin_path = plugin.path or str(self._plugins_dir / name)
                except PluginNotFoundError:
                    plugin_path = str(self._plugins_dir / name)
                
                # Look for plugman commands
                plugman_metadata = getattr(module, "__plugman__", {})
                plugman_commands = plugman_metadata.get("commands", {})
                
                for cmd_name, cmd_info in plugman_commands.items():
                    cmd_func = None
                    cmd_help = ""
                    
                    if isinstance(cmd_info, dict):
                        func_spec = cmd_info.get("function")
                        cmd_help = cmd_info.get("help", "")
                    else:
                        func_spec = cmd_info
                        cmd_help = ""
                    
                    # Parse function spec if it's a string like "module:function"
                    if isinstance(func_spec, str):
                        cmd_func = self._parse_command_function(func_spec, plugin_path)
                    elif callable(func_spec):
                        cmd_func = func_spec
                    
                    if callable(cmd_func):
                        commands[cmd_name] = (cmd_func, cmd_help)
            except Exception as e:
                print(f"Warning: Failed to get commands from plugin '{name}': {e}", file=sys.stderr)
        
        return commands
