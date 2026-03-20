"""
Plugman - A local plugin manager with isolation, dependency resolution, and extensible subcommands.
"""

__version__ = "1.0.0"
__author__ = "Plugman Team"

from plugman.core.plugin import Plugin, PluginInfo, PluginState
from plugman.core.manager import PluginManager
from plugman.core.loader import PluginLoader

__all__ = [
    "__version__",
    "__author__",
    "Plugin",
    "PluginInfo",
    "PluginState",
    "PluginManager",
    "PluginLoader",
]
