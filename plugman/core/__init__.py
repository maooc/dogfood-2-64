"""Core module for plugman."""

from .plugin_manager import PluginManager
from .plugin import Plugin, PluginMetadata
from .dependency_resolver import DependencyResolver
from .isolated_loader import IsolatedPluginLoader

__all__ = [
    "PluginManager",
    "Plugin",
    "PluginMetadata",
    "DependencyResolver",
    "IsolatedPluginLoader",
]
