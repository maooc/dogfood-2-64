"""Main CLI interface for plugman."""

import click
import sys
from typing import Optional

from plugman.core.plugin_manager import PluginManager
from plugman.core.exceptions import PlugmanError


class PlugmanCLI(click.Group):
    """Custom Click group that dynamically loads plugin commands."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._plugin_manager: Optional[PluginManager] = None
    
    @property
    def plugin_manager(self) -> PluginManager:
        """Get or create plugin manager instance."""
        if self._plugin_manager is None:
            self._plugin_manager = PluginManager()
            # Load enabled plugins to get their commands
            self._plugin_manager.load_enabled_plugins()
        return self._plugin_manager
    
    def list_commands(self, ctx: click.Context) -> list:
        """List all commands including plugin commands."""
        commands = super().list_commands(ctx)
        
        # Add plugin commands
        plugin_commands = self.plugin_manager.get_plugin_commands()
        commands.extend(plugin_commands.keys())
        
        return sorted(commands)
    
    def get_command(self, ctx: click.Context, cmd_name: str) -> Optional[click.Command]:
        """Get a command, checking plugin commands first."""
        # Check plugin commands first
        plugin_commands = self.plugin_manager.get_plugin_commands()
        if cmd_name in plugin_commands:
            cmd_func, cmd_help = plugin_commands[cmd_name]
            return click.command(name=cmd_name, help=cmd_help)(cmd_func)
        
        return super().get_command(ctx, cmd_name)
    
    def invoke(self, ctx: click.Context) -> None:
        """Invoke the command, ensuring plugin manager is in the context."""
        ctx.obj = ctx.obj or {}
        ctx.obj["plugin_manager"] = self.plugin_manager
        return super().invoke(ctx)


@click.group(cls=PlugmanCLI)
@click.version_option()
@click.pass_context
def cli(ctx: click.Context) -> None:
    """Plugman - A local plugin manager command line tool."""
    # Plugin manager is already set by invoke method
    pass


@cli.command()
@click.argument("name")
@click.option("--version", "-v", help="Specific version to install")
@click.option("--source", "-s", help="Source path or URL")
@click.pass_context
def install(ctx: click.Context, name: str, version: Optional[str], source: Optional[str]) -> None:
    """Install a plugin."""
    manager = ctx.obj["plugin_manager"]
    try:
        plugin = manager.install_plugin(name, version, source)
        click.echo(f"Successfully installed {plugin.name}=={plugin.version}")
    except PlugmanError as e:
        click.echo(f"Error: {e.message}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("name")
@click.option("--version", "-v", help="Specific version to uninstall")
@click.pass_context
def uninstall(ctx: click.Context, name: str, version: Optional[str]) -> None:
    """Uninstall a plugin."""
    manager = ctx.obj["plugin_manager"]
    try:
        manager.uninstall_plugin(name, version)
        click.echo(f"Successfully uninstalled {name}")
    except PlugmanError as e:
        click.echo(f"Error: {e.message}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("name")
@click.pass_context
def enable(ctx: click.Context, name: str) -> None:
    """Enable a plugin."""
    manager = ctx.obj["plugin_manager"]
    try:
        manager.enable_plugin(name)
        click.echo(f"Enabled plugin: {name}")
    except PlugmanError as e:
        click.echo(f"Error: {e.message}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("name")
@click.pass_context
def disable(ctx: click.Context, name: str) -> None:
    """Disable a plugin."""
    manager = ctx.obj["plugin_manager"]
    manager.disable_plugin(name)
    click.echo(f"Disabled plugin: {name}")


@cli.command("list")
@click.option("--all", "-a", is_flag=True, help="Show all plugins including not installed")
@click.option("--enabled", "-e", is_flag=True, help="Show only enabled plugins")
@click.pass_context
def list_plugins(ctx: click.Context, all: bool, enabled: bool) -> None:
    """List installed plugins."""
    manager = ctx.obj["plugin_manager"]
    plugins = manager.list_plugins(installed_only=not all, enabled_only=enabled)
    
    if not plugins:
        click.echo("No plugins found")
        return
    
    click.echo(f"{'Name':<20} {'Version':<12} {'Status':<10} {'Description'}")
    click.echo("-" * 80)
    for plugin in plugins:
        status = "enabled" if plugin.enabled else "disabled"
        click.echo(f"{plugin.name:<20} {plugin.version:<12} {status:<10} {plugin.description}")


@cli.command()
@click.argument("name")
@click.pass_context
def info(ctx: click.Context, name: str) -> None:
    """Show detailed information about a plugin."""
    manager = ctx.obj["plugin_manager"]
    try:
        plugin = manager.get_plugin(name)
        
        click.echo(f"Name: {plugin.name}")
        click.echo(f"Version: {plugin.version}")
        click.echo(f"Description: {plugin.description}")
        click.echo(f"Author: {plugin.author}")
        click.echo(f"Email: {plugin.author_email}")
        click.echo(f"Status: {'enabled' if plugin.enabled else 'disabled'}")
        click.echo(f"Installed: {'yes' if plugin.installed else 'no'}")
        click.echo(f"Path: {plugin.path or 'N/A'}")
        
        if plugin.dependencies:
            click.echo("Dependencies:")
            for dep in plugin.dependencies:
                click.echo(f"  - {dep}")
    except PlugmanError as e:
        click.echo(f"Error: {e.message}", err=True)
        sys.exit(1)


@cli.command()
@click.option("--updates/--no-updates", default=True, help="Check for available updates")
@click.option("--deps/--no-deps", default=True, help="Check dependencies")
@click.pass_context
def check(ctx: click.Context, updates: bool, deps: bool) -> None:
    """Check for plugin updates and dependencies."""
    manager = ctx.obj["plugin_manager"]
    plugins = manager.list_plugins()
    
    if not plugins:
        click.echo("No plugins installed")
        return
    
    exit_code = 0
    
    if updates:
        click.echo("\n=== Checking for updates ===")
        click.echo(f"{'Plugin':<20} {'Current':<12} {'Latest':<12} {'Status'}")
        click.echo("-" * 60)
        
        for plugin in plugins:
            update_info = manager.check_plugin_updates(plugin)
            current = str(update_info["current_version"])
            latest = str(update_info["latest_version"]) if update_info["latest_version"] else "N/A"
            
            if update_info["status"] == "update_available":
                status = click.style("UPDATE AVAILABLE", fg="yellow")
                exit_code = 2
            elif update_info["status"] == "up_to_date":
                status = click.style("up to date", fg="green")
            elif update_info["status"] == "not_found":
                status = click.style("not on PyPI", fg="blue")
            else:
                status = update_info["status"]
            
            click.echo(f"{plugin.name:<20} {current:<12} {latest:<12} {status}")
    
    if deps:
        click.echo("\n=== Checking dependencies ===")
        click.echo(f"{'Plugin':<20} {'Status'} {'Details'}")
        click.echo("-" * 60)
        
        for plugin in plugins:
            dep_info = manager.check_dependencies(plugin)
            if dep_info["satisfied"]:
                status = click.style("OK", fg="green")
                details = f"{len(dep_info['satisfied_deps'])} dependencies satisfied"
            else:
                status = click.style("ISSUES", fg="red")
                exit_code = 1
                issues = []
                if dep_info["missing"]:
                    issues.append(f"{len(dep_info['missing'])} missing")
                if dep_info["outdated"]:
                    issues.append(f"{len(dep_info['outdated'])} outdated")
                details = ", ".join(issues)
            
            click.echo(f"{plugin.name:<20} {status} {details}")
            
            # Show details for issues
            if not dep_info["satisfied"]:
                if dep_info["missing"]:
                    click.echo(f"  Missing: {', '.join(str(r) for r in dep_info['missing'])}")
                if dep_info["outdated"]:
                    for req, current in dep_info["outdated"]:
                        click.echo(f"  Outdated: {req} (current: {current})")
    
    click.echo("\n" + "=" * 60)
    if exit_code == 0:
        click.echo(click.style("All checks passed!", fg="green"))
    elif exit_code == 1:
        click.echo(click.style("Dependency issues found!", fg="red"))
    else:
        click.echo(click.style("Updates available!", fg="yellow"))
    
    sys.exit(exit_code)


if __name__ == "__main__":
    cli()
