"""Uninstall command for plugman."""

from typing import Optional

import click
from rich.console import Console

from plugman.core.manager import PluginManager, PluginManagerError


console = Console()


@click.command()
@click.argument("plugin_name")
@click.option("--force", "-f", is_flag=True, help="Force uninstall even if other plugins depend on it")
@click.pass_obj
def uninstall(manager: PluginManager, plugin_name: str, force: bool):
    """Uninstall PLUGIN_NAME."""
    try:
        plugin = manager.get_plugin(plugin_name)
        if not plugin:
            console.print(f"[red]Error:[/red] Plugin '{plugin_name}' not found")
            raise click.Abort()
        
        console.print(f"[cyan]Uninstalling plugin {plugin_name}...[/cyan]")
        
        can_uninstall, blocking = manager.resolver.can_uninstall(plugin_name)
        if not can_uninstall and not force:
            console.print(f"[yellow]Warning:[/yellow] The following enabled plugins depend on {plugin_name}:")
            for blocker in blocking:
                console.print(f"  - {blocker}")
            console.print("[yellow]Use --force to uninstall anyway.[/yellow]")
            raise click.Abort()
        
        manager.uninstall(plugin_name, force=force)
        console.print(f"[green]✓[/green] Plugin [bold]{plugin_name}[/bold] uninstalled successfully")
        
    except PluginManagerError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise click.Abort()
    except Exception as e:
        console.print(f"[red]Unexpected error:[/red] {e}")
        raise click.Abort()
