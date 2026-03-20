"""Isolated plugin loading mechanism."""

import importlib.util
import sys
import types
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Type
import logging

from .plugin import Plugin, PluginStatus


class PluginContext:
    """Context provided to plugins during execution."""
    
    def __init__(self, plugin: Plugin, config: Dict[str, Any]):
        self.plugin = plugin
        self.config = config
        self._logger: Optional[logging.Logger] = None
    
    @property
    def logger(self) -> logging.Logger:
        """Get plugin logger."""
        if self._logger is None:
            from ..utils.logger import get_logger
            self._logger = get_logger(f"plugman.plugin.{self.plugin.metadata.name}")
        return self._logger
    
    def get_data_path(self) -> Path:
        """Get plugin-specific data directory."""
        data_dir = self.plugin.path / "data"
        data_dir.mkdir(exist_ok=True)
        return data_dir


class IsolatedPluginLoader:
    """Loader for plugins in isolated environments."""
    
    def __init__(self):
        self.loaded_plugins: Dict[str, Any] = {}
        self.hooks: Dict[str, List[Callable]] = {
            'pre_load': [],
            'post_load': [],
            'pre_unload': [],
            'post_unload': [],
        }
        self.logger = self._get_logger()
    
    def _get_logger(self):
        from ..utils.logger import get_logger
        return get_logger("plugman.loader")
    
    def load_plugin(self, plugin: Plugin, context: Optional[PluginContext] = None) -> Optional[Any]:
        """
        Load a plugin in an isolated environment.
        
        Args:
            plugin: The plugin to load
            context: Optional context for the plugin
            
        Returns:
            The loaded plugin module/instance or None if loading failed
        """
        if plugin.id in self.loaded_plugins:
            self.logger.debug(f"Plugin {plugin.id} already loaded")
            return self.loaded_plugins[plugin.id]
        
        if not plugin.entry_file.exists():
            self.logger.error(f"Plugin entry file not found: {plugin.entry_file}")
            plugin.status = PluginStatus.ERROR
            return None
        
        self._run_hooks('pre_load', plugin)
        
        try:
            module = self._load_module(plugin)
            
            instance = self._initialize_plugin(module, plugin, context)
            
            self.loaded_plugins[plugin.id] = instance
            
            self._run_hooks('post_load', plugin, instance)
            
            self.logger.info(f"Successfully loaded plugin: {plugin.id}")
            return instance
            
        except Exception as e:
            self.logger.error(f"Failed to load plugin {plugin.id}: {e}")
            plugin.status = PluginStatus.ERROR
            return None
    
    def unload_plugin(self, plugin: Plugin) -> bool:
        """
        Unload a plugin.
        
        Args:
            plugin: The plugin to unload
            
        Returns:
            True if successfully unloaded
        """
        if plugin.id not in self.loaded_plugins:
            return True
        
        self._run_hooks('pre_unload', plugin, self.loaded_plugins[plugin.id])
        
        try:
            instance = self.loaded_plugins[plugin.id]
            
            if hasattr(instance, 'unload'):
                instance.unload()
            elif hasattr(instance, 'cleanup'):
                instance.cleanup()
            elif hasattr(instance, 'shutdown'):
                instance.shutdown()
            
            del self.loaded_plugins[plugin.id]
            
            self._run_hooks('post_unload', plugin)
            
            self.logger.info(f"Successfully unloaded plugin: {plugin.id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error unloading plugin {plugin.id}: {e}")
            return False
    
    def _load_module(self, plugin: Plugin) -> types.ModuleType:
        """Load plugin as a Python module."""
        module_name = f"plugman_isolated_plugin.{plugin.metadata.name}"
        
        if module_name in sys.modules:
            del sys.modules[module_name]
        
        spec = importlib.util.spec_from_file_location(
            module_name,
            plugin.entry_file
        )
        
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load module from {plugin.entry_file}")
        
        module = importlib.util.module_from_spec(spec)
        
        sys.modules[module_name] = module
        
        spec.loader.exec_module(module)
        
        return module
    
    def _initialize_plugin(self, module: types.ModuleType, plugin: Plugin, 
                          context: Optional[PluginContext]) -> Any:
        """Initialize the plugin from its module."""
        if hasattr(module, 'Plugin'):
            plugin_class = getattr(module, 'Plugin')
            if context:
                return plugin_class(context)
            return plugin_class()
        
        elif hasattr(module, 'initialize'):
            init_func = getattr(module, 'initialize')
            if context:
                return init_func(context)
            return init_func()
        
        elif hasattr(module, 'setup'):
            setup_func = getattr(module, 'setup')
            if context:
                return setup_func(context)
            return setup_func()
        
        else:
            return module
    
    def register_hook(self, hook_name: str, callback: Callable) -> None:
        """Register a hook callback."""
        if hook_name in self.hooks:
            self.hooks[hook_name].append(callback)
        else:
            raise ValueError(f"Unknown hook: {hook_name}")
    
    def unregister_hook(self, hook_name: str, callback: Callable) -> None:
        """Unregister a hook callback."""
        if hook_name in self.hooks and callback in self.hooks[hook_name]:
            self.hooks[hook_name].remove(callback)
    
    def _run_hooks(self, hook_name: str, *args, **kwargs) -> None:
        """Run all callbacks for a hook."""
        for callback in self.hooks.get(hook_name, []):
            try:
                callback(*args, **kwargs)
            except Exception as e:
                self.logger.error(f"Hook {hook_name} failed: {e}")
    
    def get_loaded_plugins(self) -> Dict[str, Any]:
        """Get all loaded plugins."""
        return self.loaded_plugins.copy()
    
    def is_loaded(self, plugin: Plugin) -> bool:
        """Check if a plugin is loaded."""
        return plugin.id in self.loaded_plugins
    
    def unload_all(self) -> None:
        """Unload all loaded plugins."""
        for plugin_id in list(self.loaded_plugins.keys()):
            self.logger.info(f"Unloading plugin: {plugin_id}")
