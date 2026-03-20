"""Formatting utilities for plugman."""

from typing import List, Optional

from plugman.core.plugin import PluginState


def format_version(version: str, max_length: int = 12) -> str:
    """Format a version string for display."""
    if len(version) <= max_length:
        return version
    return version[:max_length - 3] + "..."


def format_dependencies(dependencies: List[str], max_display: int = 3) -> str:
    """Format a list of dependencies for display."""
    if not dependencies:
        return "-"
    
    if len(dependencies) <= max_display:
        return ", ".join(dependencies)
    
    displayed = dependencies[:max_display]
    remaining = len(dependencies) - max_display
    return f"{', '.join(displayed)}, +{remaining} more"


def format_state(state: PluginState) -> str:
    """Format a plugin state for display with color."""
    state_colors = {
        PluginState.ENABLED: "green",
        PluginState.DISABLED: "red",
        PluginState.INSTALLED: "yellow",
        PluginState.UNINSTALLED: "dim",
    }
    color = state_colors.get(state, "white")
    return f"[{color}]{state.value}[/{color}]"


def truncate(text: str, max_length: int = 50, suffix: str = "...") -> str:
    """Truncate text to max_length."""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix
