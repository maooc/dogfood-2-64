"""Enable command for plugman."""

import click
from rich.console import Console

from plugman.core.manager import PluginManager, PluginManagerError


console = Console()


@click.command()
@click.argument("plugin_name")
@click.option("--isolated", "-i", is_flag=True, default=True, help="Load plugin in isolated mode")
@click.pass_obj
def enable(manager: PluginManager, plugin_name: str, isolated: bool):
    """Enable PLUGIN_NAME."""
    try:
        plugin = manager.get_plugin(plugin_name)
        if not plugin:
            console.print(f"[red]Error:[/red] Plugin '{plugin_name}' not found")
            raise click.Abort()
        
        if plugin.is_enabled:
            console.print(f"[yellow]Plugin {plugin_name} is already enabled[/yellow]")
            return
        
        console.print(f"[cyan]Enabling plugin {plugin_name}...[/cyan]")
        
        plugin = manager.enable(plugin_name, isolated=isolated)
        console.print(f"[green]✓[/green] Plugin [bold]{plugin_name}[/bold] enabled successfully")
        
        command = manager.get_command(plugin_name)
        if command:
            console.print(f"[dim]Plugin command loaded: {type(command).__name__}[/dim]")
        
    except PluginManagerError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise click.Abort()
    except Exception as e:
        console.print(f"[red]Unexpected error:[/red] {e}")
        raise click.Abort()
