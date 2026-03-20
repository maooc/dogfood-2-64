"""Disable command for plugman."""

import click
from rich.console import Console

from plugman.core.manager import PluginManager, PluginManagerError


console = Console()


@click.command()
@click.argument("plugin_name")
@click.pass_obj
def disable(manager: PluginManager, plugin_name: str):
    """Disable PLUGIN_NAME."""
    try:
        plugin = manager.get_plugin(plugin_name)
        if not plugin:
            console.print(f"[red]Error:[/red] Plugin '{plugin_name}' not found")
            raise click.Abort()
        
        if plugin.state.value == "disabled":
            console.print(f"[yellow]Plugin {plugin_name} is already disabled[/yellow]")
            return
        
        console.print(f"[cyan]Disabling plugin {plugin_name}...[/cyan]")
        
        plugin = manager.disable(plugin_name)
        console.print(f"[green]✓[/green] Plugin [bold]{plugin_name}[/bold] disabled successfully")
        
    except PluginManagerError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise click.Abort()
    except Exception as e:
        console.print(f"[red]Unexpected error:[/red] {e}")
        raise click.Abort()
