"""Core module for plugman."""

from .plugin import Plugin
from .plugin_manager import PluginManager
from .exceptions import (
    PlugmanError,
    PluginNotFoundError,
    PluginAlreadyInstalledError,
    DependencyResolutionError,
    PluginLoadError,
    PluginValidationError,
    PluginDisabledError,
)

__all__ = [
    "Plugin",
    "PluginManager",
    "PlugmanError",
    "PluginNotFoundError",
    "PluginAlreadyInstalledError",
    "DependencyResolutionError",
    "PluginLoadError",
    "PluginValidationError",
    "PluginDisabledError",
]
