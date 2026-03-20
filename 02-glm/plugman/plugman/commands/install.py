"""Install command for plugman."""

from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.table import Table

from plugman.core.manager import PluginManager, PluginManagerError


console = Console()


@click.command()
@click.argument("source", type=click.Path(exists=True, path_type=Path))
@click.option("--enable", "-e", is_flag=True, help="Enable plugin after installation")
@click.option("--isolated", "-i", is_flag=True, default=True, help="Load plugin in isolated mode")
@click.pass_obj
def install(manager: PluginManager, source: Path, enable: bool, isolated: bool):
    """Install a plugin from SOURCE directory."""
    try:
        console.print(f"[cyan]Installing plugin from {source}...[/cyan]")
        
        plugin = manager.install(source, enable=enable, isolated=isolated)
        
        console.print(f"[green]✓[/green] Plugin [bold]{plugin.name}[/bold] v{plugin.version} installed successfully")
        
        if enable:
            console.print(f"[green]✓[/green] Plugin [bold]{plugin.name}[/bold] enabled")
        
        table = Table(title="Plugin Details")
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="green")
        
        table.add_row("Name", plugin.name)
        table.add_row("Version", plugin.version)
        table.add_row("Description", plugin.info.description or "N/A")
        table.add_row("Author", plugin.info.author or "N/A")
        table.add_row("State", plugin.state.value)
        table.add_row("Path", str(plugin.path))
        
        if plugin.info.dependencies:
            table.add_row("Dependencies", ", ".join(plugin.info.dependencies))
        
        console.print(table)
        
    except PluginManagerError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise click.Abort()
    except Exception as e:
        console.print(f"[red]Unexpected error:[/red] {e}")
        raise click.Abort()
