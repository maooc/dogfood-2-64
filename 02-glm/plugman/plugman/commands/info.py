"""Info command for plugman."""

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from plugman.core.manager import PluginManager


console = Console()


@click.command()
@click.argument("plugin_name")
@click.pass_obj
def info(manager: PluginManager, plugin_name: str):
    """Show detailed information about PLUGIN_NAME."""
    plugin = manager.get_plugin(plugin_name)
    if not plugin:
        console.print(f"[red]Error:[/red] Plugin '{plugin_name}' not found")
        raise click.Abort()
    
    info = plugin.info
    
    console.print(Panel(f"[bold cyan]{info.name}[/bold cyan] v{info.version}", title="Plugin Info"))
    
    table = Table(show_header=False, box=None)
    table.add_column("Property", style="yellow")
    table.add_column("Value", style="white")
    
    table.add_row("Name:", info.name)
    table.add_row("Version:", info.version)
    table.add_row("State:", plugin.state.value)
    table.add_row("Description:", info.description or "N/A")
    table.add_row("Author:", info.author or "N/A")
    table.add_row("Entry Point:", info.entry_point or "N/A")
    table.add_row("Path:", str(plugin.path) if plugin.path else "N/A")
    table.add_row("Installed At:", plugin.installed_at or "N/A")
    table.add_row("Enabled At:", plugin.enabled_at or "N/A")
    
    if info.homepage:
        table.add_row("Homepage:", info.homepage)
    if info.license:
        table.add_row("License:", info.license)
    if info.python_version:
        table.add_row("Python Version:", info.python_version)
    
    console.print(table)
    
    if info.dependencies:
        console.print("\n[bold]Dependencies:[/bold]")
        dep_table = Table(show_header=False, box=None)
        dep_table.add_column("Dependency", style="green")
        for dep in info.dependencies:
            dep_table.add_row(f"  • {dep}")
        console.print(dep_table)
    
    if info.keywords:
        console.print(f"\n[bold]Keywords:[/bold] {', '.join(info.keywords)}")
    
    conflicts = manager.check_dependencies(plugin_name)
    if conflicts:
        console.print("\n[bold red]Dependency Conflicts:[/bold red]")
        for conflict in conflicts:
            console.print(f"  [red]•[/red] {conflict}")
    else:
        console.print("\n[green]✓ No dependency conflicts[/green]")
