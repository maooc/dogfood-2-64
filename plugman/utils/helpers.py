"""Helper utilities for plugman."""

import os
import sys
import importlib
import importlib.util
from typing import Any, Optional
from pathlib import Path


def get_home_dir() -> Path:
    """Get plugman home directory."""
    return Path.home() / ".plugman"


def get_plugins_dir() -> Path:
    """Get plugins directory."""
    return get_home_dir() / "plugins"


def get_config_dir() -> Path:
    """Get configuration directory."""
    return get_home_dir() / "config"


def ensure_dir(path: Path) -> None:
    """Ensure a directory exists."""
    path.mkdir(parents=True, exist_ok=True)


def import_module_from_path(module_name: str, path: str) -> Any:
    """Import a module from a specific path.
    
    Args:
        module_name: Name of the module to import
        path: Path where the module is located
        
    Returns:
        The imported module
        
    Raises:
        ImportError: If the module cannot be imported
    """
    sys.path.insert(0, path)
    try:
        if module_name in sys.modules:
            del sys.modules[module_name]
        return importlib.import_module(module_name)
    finally:
        sys.path.pop(0)


def load_entry_point(entry_point: str) -> Any:
    """Load an entry point string like 'module.path:func_name'.
    
    Args:
        entry_point: Entry point string
        
    Returns:
        The loaded object
        
    Raises:
        ValueError: If entry point format is invalid
        ImportError: If module cannot be imported
        AttributeError: If attribute cannot be found
    """
    if ":" not in entry_point:
        raise ValueError(f"Invalid entry point format: {entry_point}")
    
    module_path, attr_name = entry_point.split(":", 1)
    
    module = importlib.import_module(module_path)
    return getattr(module, attr_name)


def is_valid_plugin_name(name: str) -> bool:
    """Check if a plugin name is valid.
    
    A valid plugin name:
    - Must start with a letter or underscore
    - Can only contain letters, numbers, and underscores
    - Must be at least 2 characters long
    """
    if len(name) < 2:
        return False
    
    if not (name[0].isalpha() or name[0] == "_"):
        return False
    
    return all(c.isalnum() or c == "_" for c in name)


def format_plugin_info(plugin: Any) -> str:
    """Format plugin information for display.
    
    Args:
        plugin: Plugin object or dictionary
        
    Returns:
        Formatted string with plugin info
    """
    if hasattr(plugin, "to_dict"):
        data = plugin.to_dict()
    else:
        data = dict(plugin)
    
    lines = []
    lines.append(f"Name: {data.get('name', 'N/A')}")
    lines.append(f"Version: {data.get('version', 'N/A')}")
    lines.append(f"Description: {data.get('description', 'N/A')}")
    lines.append(f"Author: {data.get('author', 'N/A')}")
    lines.append(f"Status: {'enabled' if data.get('enabled', False) else 'disabled'}")
    lines.append(f"Installed: {'yes' if data.get('installed', False) else 'no'}")
    
    if data.get("dependencies"):
        lines.append("Dependencies:")
        for dep in data["dependencies"]:
            lines.append(f"  - {dep}")
    
    return "\n".join(lines)


class isolated_import:
    """Context manager for isolated imports.
    
    This context manager allows importing modules in an isolated environment,
    ensuring that the import doesn't pollute the global sys.modules cache.
    
    Example:
        >>> with isolated_import():
        ...     import my_module
        ...     # my_module is imported but not in global sys.modules
    """
    
    def __init__(self):
        self._original_modules = set(sys.modules.keys())
        self._original_path = sys.path.copy()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        # Remove any modules added during the isolated import
        new_modules = set(sys.modules.keys()) - self._original_modules
        for module in new_modules:
            del sys.modules[module]
        
        # Restore original path
        sys.path = self._original_path
        
        # Don't suppress exceptions
        return False
