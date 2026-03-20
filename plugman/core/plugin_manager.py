"""Main plugin manager implementation."""

import json
import os
import shutil
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Callable, Tuple
import urllib.request
import urllib.error

from .plugin import Plugin, PluginMetadata, PluginDependency, PluginStatus
from .dependency_resolver import DependencyResolver
from .isolated_loader import IsolatedPluginLoader, PluginContext
from ..utils.config import Config
from ..utils.version import Version
from ..utils.logger import get_logger


class PluginManager:
    """Main plugin manager class."""
    
    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.logger = get_logger("plugman.manager")
        
        self.plugin_dir = self.config.get_plugin_dir()
        self.data_dir = self.config.get_data_dir()
        
        self._plugins: Dict[str, Plugin] = {}
        self._loader = IsolatedPluginLoader()
        self._resolver: Optional[DependencyResolver] = None
        self._command_extensions: Dict[str, Callable] = {}
        
        self._load_installed_plugins()
    
    def _load_installed_plugins(self) -> None:
        """Load all installed plugins from the plugin directory."""
        if not self.plugin_dir.exists():
            return
        
        for item in self.plugin_dir.iterdir():
            if item.is_dir():
                plugin = Plugin.load_from_path(item)
                if plugin:
                    self._plugins[plugin.id] = plugin
                    self.logger.debug(f"Loaded plugin: {plugin.id}")
        
        self._resolver = DependencyResolver(self._plugins)
        self.logger.info(f"Loaded {len(self._plugins)} plugins")
    
    def _save_plugin_registry(self) -> None:
        """Save the plugin registry to disk."""
        registry_path = self.data_dir / "registry.json"
        registry = {
            "version": "1.0",
            "updated_at": datetime.now().isoformat(),
            "plugins": {k: v.to_dict() for k, v in self._plugins.items()}
        }
        with open(registry_path, 'w', encoding='utf-8') as f:
            json.dump(registry, f, indent=2, ensure_ascii=False)
    
    def list_plugins(self, status: Optional[PluginStatus] = None) -> List[Plugin]:
        """List all plugins, optionally filtered by status."""
        plugins = list(self._plugins.values())
        if status:
            plugins = [p for p in plugins if p.status == status]
        return sorted(plugins, key=lambda p: p.metadata.name)
    
    def get_plugin(self, name: str, version: Optional[str] = None) -> Optional[Plugin]:
        """Get a plugin by name and optional version."""
        if version:
            plugin_id = f"{name}@{version}"
            return self._plugins.get(plugin_id)
        
        for plugin in self._plugins.values():
            if plugin.metadata.name == name:
                return plugin
        return None
    
    def install(self, source: str, force: bool = False) -> Tuple[bool, str]:
        """
        Install a plugin from various sources.
        
        Args:
            source: Path to plugin (file, directory, or URL)
            force: Force reinstall if already exists
            
        Returns:
            Tuple of (success, message)
        """
        try:
            temp_dir = self.data_dir / "temp"
            temp_dir.mkdir(exist_ok=True)
            
            if source.startswith(('http://', 'https://')):
                local_path = self._download_plugin(source, temp_dir)
            else:
                local_path = Path(source)
            
            if not local_path.exists():
                return False, f"Source not found: {source}"
            
            plugin = self._extract_and_validate(local_path, temp_dir)
            if not plugin:
                return False, "Invalid plugin package"
            
            existing = self.get_plugin(plugin.metadata.name)
            if existing:
                if not force:
                    return False, f"Plugin {plugin.metadata.name} is already installed. Use --force to reinstall."
                self.uninstall(existing.metadata.name)
            
            target_dir = self.plugin_dir / f"{plugin.metadata.name}-{plugin.metadata.version}"
            target_dir.mkdir(parents=True, exist_ok=True)
            
            source_dir = temp_dir / "extracted"
            if source_dir.exists():
                shutil.copytree(source_dir, target_dir, dirs_exist_ok=True)
            
            plugin.path = target_dir
            plugin.installed_at = datetime.now()
            plugin.save_manifest()
            
            self._plugins[plugin.id] = plugin
            self._save_plugin_registry()
            
            if self.config.get("auto_enable", True):
                self.enable(plugin.metadata.name)
            
            return True, f"Successfully installed {plugin.id}"
            
        except Exception as e:
            self.logger.error(f"Installation failed: {e}")
            return False, f"Installation failed: {str(e)}"
        finally:
            if temp_dir.exists():
                shutil.rmtree(temp_dir, ignore_errors=True)
    
    def uninstall(self, name: str) -> Tuple[bool, str]:
        """
        Uninstall a plugin.
        
        Args:
            name: Plugin name
            
        Returns:
            Tuple of (success, message)
        """
        plugin = self.get_plugin(name)
        if not plugin:
            return False, f"Plugin not found: {name}"
        
        dependents = self._get_dependents(plugin)
        if dependents:
            return False, f"Cannot uninstall: required by {', '.join(d.metadata.name for d in dependents)}"
        
        if self._loader.is_loaded(plugin):
            self._loader.unload_plugin(plugin)
        
        if plugin.path.exists():
            shutil.rmtree(plugin.path, ignore_errors=True)
        
        del self._plugins[plugin.id]
        self._save_plugin_registry()
        
        return True, f"Successfully uninstalled {name}"
    
    def enable(self, name: str) -> Tuple[bool, str]:
        """
        Enable a plugin.
        
        Args:
            name: Plugin name
            
        Returns:
            Tuple of (success, message)
        """
        plugin = self.get_plugin(name)
        if not plugin:
            return False, f"Plugin not found: {name}"
        
        if plugin.is_enabled:
            return True, f"Plugin {name} is already enabled"
        
        if self._resolver is None:
            self._resolver = DependencyResolver(self._plugins)
        
        resolved, missing, dep_chain = self._resolver.resolve(plugin)
        if not resolved:
            return False, f"Missing dependencies: {', '.join(missing)}"
        
        for dep in dep_chain:
            if not dep.is_enabled:
                dep.enable()
                dep.save_manifest()
                self.logger.info(f"Auto-enabled dependency: {dep.id}")
        
        context = PluginContext(plugin, plugin.config)
        instance = self._loader.load_plugin(plugin, context)
        
        if instance is None:
            return False, f"Failed to load plugin: {name}"
        
        plugin.enable()
        plugin.save_manifest()
        
        self._register_commands(plugin, instance)
        
        return True, f"Successfully enabled {name}"
    
    def disable(self, name: str) -> Tuple[bool, str]:
        """
        Disable a plugin.
        
        Args:
            name: Plugin name
            
        Returns:
            Tuple of (success, message)
        """
        plugin = self.get_plugin(name)
        if not plugin:
            return False, f"Plugin not found: {name}"
        
        if not plugin.is_enabled:
            return True, f"Plugin {name} is already disabled"
        
        dependents = self._get_enabled_dependents(plugin)
        if dependents:
            return False, f"Cannot disable: required by enabled plugins {', '.join(d.metadata.name for d in dependents)}"
        
        self._loader.unload_plugin(plugin)
        self._unregister_commands(plugin)
        
        plugin.disable()
        plugin.save_manifest()
        
        return True, f"Successfully disabled {name}"
    
    def check_updates(self, name: Optional[str] = None) -> Dict[str, Any]:
        """
        Check for plugin updates.
        
        Args:
            name: Optional specific plugin to check
            
        Returns:
            Dictionary of available updates
        """
        updates = {}
        
        plugins_to_check = [self.get_plugin(name)] if name else list(self._plugins.values())
        
        for plugin in plugins_to_check:
            if plugin is None:
                continue
            
            latest = self._fetch_latest_version(plugin.metadata.name)
            if latest:
                try:
                    current_ver = Version.parse(plugin.metadata.version)
                    latest_ver = Version.parse(latest)
                    
                    if latest_ver > current_ver:
                        updates[plugin.metadata.name] = {
                            "current": str(current_ver),
                            "latest": str(latest_ver),
                        }
                except ValueError:
                    continue
        
        return updates
    
    def get_command_extensions(self) -> Dict[str, Callable]:
        """Get all registered command extensions from plugins."""
        return self._command_extensions.copy()
    
    def _download_plugin(self, url: str, dest_dir: Path) -> Path:
        """Download a plugin from URL."""
        self.logger.info(f"Downloading plugin from {url}")
        
        filename = url.split('/')[-1] or "plugin.zip"
        local_path = dest_dir / filename
        
        try:
            urllib.request.urlretrieve(url, local_path)
            return local_path
        except urllib.error.URLError as e:
            raise Exception(f"Failed to download: {e}")
    
    def _extract_and_validate(self, source: Path, temp_dir: Path) -> Optional[Plugin]:
        """Extract and validate a plugin package."""
        extract_dir = temp_dir / "extracted"
        extract_dir.mkdir(exist_ok=True)
        
        if source.is_file():
            if source.suffix == '.zip':
                with zipfile.ZipFile(source, 'r') as zf:
                    zf.extractall(extract_dir)
            else:
                return None
        elif source.is_dir():
            shutil.copytree(source, extract_dir, dirs_exist_ok=True)
        else:
            return None
        
        manifest_path = extract_dir / "plugin.json"
        if not manifest_path.exists():
            for subdir in extract_dir.iterdir():
                if subdir.is_dir():
                    manifest_path = subdir / "plugin.json"
                    if manifest_path.exists():
                        for item in subdir.iterdir():
                            shutil.move(str(item), str(extract_dir))
                        subdir.rmdir()
                        break
        
        manifest_path = extract_dir / "plugin.json"
        if not manifest_path.exists():
            return None
        
        try:
            with open(manifest_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            metadata = PluginMetadata.from_dict(data.get("metadata", data))
            
            plugin = Plugin(
                metadata=metadata,
                path=extract_dir,
                dependencies=[
                    PluginDependency(**d) for d in data.get("dependencies", [])
                ]
            )
            
            return plugin
            
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            self.logger.error(f"Invalid plugin manifest: {e}")
            return None
    
    def _get_dependents(self, plugin: Plugin) -> List[Plugin]:
        """Get plugins that depend on the given plugin."""
        dependents = []
        for p in self._plugins.values():
            for dep in p.dependencies:
                if dep.name == plugin.metadata.name:
                    dependents.append(p)
                    break
        return dependents
    
    def _get_enabled_dependents(self, plugin: Plugin) -> List[Plugin]:
        """Get enabled plugins that depend on the given plugin."""
        return [p for p in self._get_dependents(plugin) if p.is_enabled]
    
    def _register_commands(self, plugin: Plugin, instance: Any) -> None:
        """Register command extensions from a plugin."""
        if hasattr(instance, 'get_commands'):
            commands = instance.get_commands()
            if isinstance(commands, dict):
                for name, handler in commands.items():
                    full_name = f"{plugin.metadata.name}:{name}"
                    self._command_extensions[full_name] = handler
                    self.logger.debug(f"Registered command: {full_name}")
    
    def _unregister_commands(self, plugin: Plugin) -> None:
        """Unregister command extensions from a plugin."""
        prefix = f"{plugin.metadata.name}:"
        to_remove = [k for k in self._command_extensions.keys() if k.startswith(prefix)]
        for key in to_remove:
            del self._command_extensions[key]
            self.logger.debug(f"Unregistered command: {key}")
    
    def _fetch_latest_version(self, name: str) -> Optional[str]:
        """
        Fetch the latest version of a plugin from registry.
        
        First checks local registry cache, then falls back to remote registry URL
        if configured. Supports both JSON registry files and simple version endpoints.
        
        Args:
            name: Plugin name to look up
            
        Returns:
            Latest version string or None if not found/error
        """
        # First check local cache/registry
        local_registry = self.data_dir / "registry_cache.json"
        if local_registry.exists():
            try:
                with open(local_registry, 'r', encoding='utf-8') as f:
                    cache = json.load(f)
                if name in cache:
                    return cache[name].get("latest_version")
            except (json.JSONDecodeError, IOError) as e:
                self.logger.debug(f"Failed to read local registry cache: {e}")
        
        # Check remote registry if configured
        registry_url = self.config.get("registry_url", "")
        if registry_url:
            try:
                # Try plugin-specific endpoint first
                plugin_url = f"{registry_url.rstrip('/')}/plugins/{name}/latest"
                req = urllib.request.Request(
                    plugin_url,
                    headers={"Accept": "application/json"}
                )
                with urllib.request.urlopen(req, timeout=10) as response:
                    data = json.loads(response.read().decode('utf-8'))
                    return data.get("version") or data.get("latest_version")
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    self.logger.debug(f"Plugin {name} not found in registry")
                else:
                    self.logger.warning(f"Registry error for {name}: {e}")
            except (urllib.error.URLError, json.JSONDecodeError, TimeoutError) as e:
                self.logger.warning(f"Failed to fetch version for {name}: {e}")
        
        return None
    
    def update_registry_cache(self, plugins_data: Dict[str, Dict[str, Any]]) -> None:
        """
        Update the local registry cache with plugin version information.
        
        Args:
            plugins_data: Dictionary mapping plugin names to their metadata
        """
        cache_path = self.data_dir / "registry_cache.json"
        try:
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(plugins_data, f, indent=2, ensure_ascii=False)
            self.logger.debug(f"Updated registry cache with {len(plugins_data)} entries")
        except IOError as e:
            self.logger.error(f"Failed to write registry cache: {e}")
    
    def get_dependency_tree(self, name: str) -> str:
        """Get dependency tree for a plugin."""
        plugin = self.get_plugin(name)
        if not plugin:
            return f"Plugin not found: {name}"
        
        if self._resolver is None:
            return "No resolver available"
        
        return self._resolver.get_dependency_tree(plugin)
