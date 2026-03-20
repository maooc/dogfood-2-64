"""List command for plugman."""

from typing import Optional

import click
from rich.console import Console
from rich.table import Table

from plugman.core.manager import PluginManager
from plugman.core.plugin import PluginState


console = Console()


@click.command("list")
@click.option("--state", "-s", type=click.Choice(["installed", "enabled", "disabled"]), help="Filter by state")
@click.option("--all", "-a", "show_all", is_flag=True, help="Show all details")
@click.pass_obj
def list_plugins(manager: PluginManager, state: Optional[str], show_all: bool):
    """List all installed plugins."""
    filter_state = PluginState(state) if state else None
    plugins = manager.list_plugins(state=filter_state)
    
    if not plugins:
        console.print("[yellow]No plugins found[/yellow]")
        return
    
    table = Table(title=f"Installed Plugins ({len(plugins)})")
    table.add_column("Name", style="cyan", no_wrap=True)
    table.add_column("Version", style="green")
    table.add_column("State", style="magenta")
    
    if show_all:
        table.add_column("Description", style="dim")
        table.add_column("Dependencies", style="yellow")
    
    state_colors = {
        PluginState.ENABLED: "green",
        PluginState.DISABLED: "red",
        PluginState.INSTALLED: "yellow",
        PluginState.UNINSTALLED: "dim",
    }
    
    for plugin in sorted(plugins, key=lambda p: p.name):
        state_color = state_colors.get(plugin.state, "white")
        
        if show_all:
            deps = ", ".join(plugin.info.dependencies) if plugin.info.dependencies else "-"
            table.add_row(
                plugin.name,
                plugin.version,
                f"[{state_color}]{plugin.state.value}[/{state_color}]",
                plugin.info.description or "-",
                deps,
            )
        else:
            table.add_row(
                plugin.name,
                plugin.version,
                f"[{state_color}]{plugin.state.value}[/{state_color}]",
            )
    
    console.print(table)
