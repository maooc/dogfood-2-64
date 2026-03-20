"""Main CLI entry point for plugman."""

from pathlib import Path
from typing import Any, Dict, Optional

import click
from rich.console import Console

from plugman.core.manager import PluginManager
from plugman.commands import (
    install,
    uninstall,
    enable,
    disable,
    list_plugins,
    info,
    check,
)


console = Console()

_manager: Optional[PluginManager] = None
_plugin_commands: Dict[str, click.Command] = {}


def _get_manager() -> PluginManager:
    """Get or create the plugin manager."""
    global _manager
    if _manager is None:
        _manager = PluginManager()
    return _manager


def _load_plugin_commands() -> None:
    """Load plugin commands from manager."""
    global _plugin_commands
    manager = _get_manager()
    
    for plugin_name, plugin in manager.plugins.items():
        if plugin.is_enabled and plugin_name not in _plugin_commands:
            command = manager.get_command(plugin_name)
            if command and isinstance(command, click.Command):
                _plugin_commands[plugin_name] = command


class PluginGroup(click.Group):
    """Custom group that supports dynamic plugin commands."""
    
    def get_command(self, ctx: click.Context, cmd_name: str) -> Optional[click.Command]:
        """Get command, checking plugin commands first."""
        _load_plugin_commands()
        if cmd_name in _plugin_commands:
            return _plugin_commands[cmd_name]
        return super().get_command(ctx, cmd_name)
    
    def list_commands(self, ctx: click.Context) -> list:
        """List all commands including plugin commands."""
        _load_plugin_commands()
        base_commands = super().list_commands(ctx)
        plugin_commands = list(_plugin_commands.keys())
        return sorted(set(base_commands + plugin_commands))


@click.group(cls=PluginGroup, help="Plugman - A local plugin manager")
@click.option(
    "--plugins-dir",
    "-p",
    type=click.Path(path_type=Path),
    default=None,
    help="Custom plugins directory"
)
@click.version_option(version="1.0.0", prog_name="plugman")
@click.pass_context
def cli(ctx: click.Context, plugins_dir: Optional[Path]):
    """Plugman - A local plugin manager with isolation, dependency resolution, and extensible subcommands."""
    global _manager
    _manager = PluginManager(plugins_dir=plugins_dir)
    ctx.obj = _manager


cli.add_command(install)
cli.add_command(uninstall)
cli.add_command(enable)
cli.add_command(disable)
cli.add_command(list_plugins, name="list")
cli.add_command(info)
cli.add_command(check)


def main():
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
