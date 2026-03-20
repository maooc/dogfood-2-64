"""Check command for plugman."""

import click
from rich.console import Console
from rich.table import Table

from plugman.core.manager import PluginManager
from plugman.core.version import VersionChecker


console = Console()


@click.command()
@click.argument("plugin_name", required=False)
@click.option("--dependencies", "-d", is_flag=True, help="Check dependency status")
@click.option("--updates", "-u", is_flag=True, help="Check for available updates")
@click.pass_obj
def check(manager: PluginManager, plugin_name: str, dependencies: bool, updates: bool):
    """Check plugin version and dependencies."""
    if plugin_name:
        plugin = manager.get_plugin(plugin_name)
        if not plugin:
            console.print(f"[red]Error:[/red] Plugin '{plugin_name}' not found")
            raise click.Abort()
        
        console.print(f"[cyan]Checking plugin: {plugin_name}[/cyan]")
        
        console.print(f"\n[bold]Version Information:[/bold]")
        console.print(f"  Current version: [green]{plugin.version}[/green]")
        
        if updates:
            console.print(f"\n[bold]Checking for updates...[/bold]")
            update_info = manager.check_updates(plugin_name)
            
            if update_info.error:
                console.print(f"  [yellow]⚠ Could not check updates: {update_info.error}[/yellow]")
            elif update_info.has_update:
                console.print(f"  [yellow]↑ Update available: [bold]{update_info.latest_version}[/bold][/yellow]")
                console.print(f"  [dim]Current: {update_info.current_version} → Latest: {update_info.latest_version}[/dim]")
            else:
                console.print(f"  [green]✓ You have the latest version[/green]")
        
        conflicts = manager.check_dependencies(plugin_name)
        if conflicts:
            console.print(f"\n[bold red]Dependency Conflicts ({len(conflicts)}):[/bold red]")
            for conflict in conflicts:
                console.print(f"  [red]✗[/red] {conflict}")
        else:
            console.print(f"\n[green]✓ All dependencies satisfied[/green]")
        
        if dependencies and plugin.info.dependencies:
            console.print(f"\n[bold]Dependency Updates:[/bold]")
            dep_updates = manager.check_dependency_updates(plugin_name)
            for dep_info in dep_updates:
                if dep_info.error:
                    console.print(f"  [yellow]⚠[/yellow] {dep_info.package_name}: {dep_info.error}")
                elif dep_info.has_update:
                    console.print(f"  [yellow]↑[/yellow] {dep_info.package_name}: {dep_info.current_version} → {dep_info.latest_version}")
                else:
                    console.print(f"  [green]✓[/green] {dep_info.package_name}: {dep_info.latest_version}")
        
        dependents = manager.resolver.get_dependents(plugin_name)
        if dependents:
            console.print(f"\n[bold]Plugins depending on {plugin_name}:[/bold]")
            for dep in dependents:
                dep_plugin = manager.get_plugin(dep)
                if dep_plugin:
                    console.print(f"  • {dep} (v{dep_plugin.version}) [{dep_plugin.state.value}]")
    else:
        plugins = manager.list_plugins()
        if not plugins:
            console.print("[yellow]No plugins installed[/yellow]")
            return
        
        console.print("[cyan]Checking all plugins...[/cyan]\n")
        
        table = Table(title="Plugin Status")
        table.add_column("Name", style="cyan")
        table.add_column("Version", style="green")
        table.add_column("State", style="magenta")
        table.add_column("Dependencies", style="yellow")
        table.add_column("Status", style="white")
        
        if updates:
            table.add_column("Update", style="blue")
        
        all_ok = True
        for plugin in sorted(plugins, key=lambda p: p.name):
            conflicts = manager.check_dependencies(plugin.name)
            dep_count = len(plugin.info.dependencies)
            dep_str = str(dep_count) if dep_count > 0 else "-"
            
            if conflicts:
                status = f"[red]✗ {len(conflicts)} conflicts[/red]"
                all_ok = False
            else:
                status = "[green]✓ OK[/green]"
            
            row = [
                plugin.name,
                plugin.version,
                f"[{'green' if plugin.is_enabled else 'yellow'}]{plugin.state.value}[/{'green' if plugin.is_enabled else 'yellow'}]",
                dep_str,
                status,
            ]
            
            if updates:
                update_info = manager.check_updates(plugin.name)
                if update_info.error:
                    row.append(f"[dim]{update_info.error[:20]}[/dim]")
                elif update_info.has_update:
                    row.append(f"[yellow]↑ {update_info.latest_version}[/yellow]")
                    all_ok = False
                else:
                    row.append("[green]✓[/green]")
            
            table.add_row(*row)
        
        console.print(table)
        
        if all_ok:
            console.print("\n[green]✓ All plugins are healthy[/green]")
        else:
            console.print("\n[yellow]Some plugins have issues or updates available. Use 'plugman info <name>' for details.[/yellow]")
