"""Core module for plugin management."""

from plugman.core.plugin import Plugin, PluginInfo, PluginState
from plugman.core.manager import PluginManager
from plugman.core.loader import PluginLoader
from plugman.core.dependency import DependencyResolver
from plugman.core.version import VersionChecker, UpdateInfo, PyPIClient

__all__ = [
    "Plugin",
    "PluginInfo",
    "PluginState",
    "PluginManager",
    "PluginLoader",
    "DependencyResolver",
    "VersionChecker",
    "UpdateInfo",
    "PyPIClient",
]
