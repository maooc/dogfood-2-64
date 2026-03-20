"""CLI command definitions."""

import argparse
from abc import ABC, abstractmethod
from typing import List, Optional

from ..core.plugin_manager import PluginManager
from ..core.plugin import PluginStatus


class BaseCommand(ABC):
    """Base class for CLI commands."""
    
    name: str = ""
    description: str = ""
    
    def __init__(self, manager: PluginManager):
        self.manager = manager
    
    @abstractmethod
    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Add command-specific arguments to the parser."""
        pass
    
    @abstractmethod
    def execute(self, args: argparse.Namespace) -> int:
        """Execute the command. Returns exit code."""
        pass


class ListCommand(BaseCommand):
    """List installed plugins."""
    
    name = "list"
    description = "List installed plugins"
    
    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--status", "-s",
            choices=["installed", "enabled", "disabled", "error"],
            help="Filter by status"
        )
        parser.add_argument(
            "--verbose", "-v",
            action="store_true",
            help="Show detailed information"
        )
    
    def execute(self, args: argparse.Namespace) -> int:
        status = None
        if args.status:
            status = PluginStatus(args.status)
        
        plugins = self.manager.list_plugins(status)
        
        if not plugins:
            print("No plugins found.")
            return 0
        
        if args.verbose:
            print(f"{'Name':<20} {'Version':<12} {'Status':<12} {'Description'}")
            print("-" * 70)
            for plugin in plugins:
                desc = plugin.metadata.description[:30] + "..." if len(plugin.metadata.description) > 30 else plugin.metadata.description
                print(f"{plugin.metadata.name:<20} {plugin.metadata.version:<12} {plugin.status.value:<12} {desc}")
        else:
            print(f"{'Name':<20} {'Version':<12} {'Status'}")
            print("-" * 45)
            for plugin in plugins:
                print(f"{plugin.metadata.name:<20} {plugin.metadata.version:<12} {plugin.status.value}")
        
        print(f"\nTotal: {len(plugins)} plugin(s)")
        return 0


class InstallCommand(BaseCommand):
    """Install a plugin."""
    
    name = "install"
    description = "Install a plugin from file, directory, or URL"
    
    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "source",
            help="Plugin source (file path, directory, or URL)"
        )
        parser.add_argument(
            "--force", "-f",
            action="store_true",
            help="Force reinstall if already exists"
        )
    
    def execute(self, args: argparse.Namespace) -> int:
        success, message = self.manager.install(args.source, force=args.force)
        print(message)
        return 0 if success else 1


class UninstallCommand(BaseCommand):
    """Uninstall a plugin."""
    
    name = "uninstall"
    description = "Uninstall a plugin"
    
    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "name",
            help="Plugin name"
        )
        parser.add_argument(
            "--force", "-f",
            action="store_true",
            help="Force uninstall even if other plugins depend on it"
        )
    
    def execute(self, args: argparse.Namespace) -> int:
        success, message = self.manager.uninstall(args.name)
        print(message)
        return 0 if success else 1


class EnableCommand(BaseCommand):
    """Enable a plugin."""
    
    name = "enable"
    description = "Enable a plugin"
    
    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "name",
            help="Plugin name"
        )
    
    def execute(self, args: argparse.Namespace) -> int:
        success, message = self.manager.enable(args.name)
        print(message)
        return 0 if success else 1


class DisableCommand(BaseCommand):
    """Disable a plugin."""
    
    name = "disable"
    description = "Disable a plugin"
    
    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "name",
            help="Plugin name"
        )
    
    def execute(self, args: argparse.Namespace) -> int:
        success, message = self.manager.disable(args.name)
        print(message)
        return 0 if success else 1


class InfoCommand(BaseCommand):
    """Show plugin information."""
    
    name = "info"
    description = "Show detailed information about a plugin"
    
    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "name",
            help="Plugin name"
        )
    
    def execute(self, args: argparse.Namespace) -> int:
        plugin = self.manager.get_plugin(args.name)
        
        if not plugin:
            print(f"Plugin not found: {args.name}")
            return 1
        
        print(f"Name:        {plugin.metadata.name}")
        print(f"Version:     {plugin.metadata.version}")
        print(f"Status:      {plugin.status.value}")
        print(f"Description: {plugin.metadata.description or 'N/A'}")
        print(f"Author:      {plugin.metadata.author or 'N/A'}")
        print(f"Email:       {plugin.metadata.email or 'N/A'}")
        print(f"URL:         {plugin.metadata.url or 'N/A'}")
        print(f"License:     {plugin.metadata.license or 'N/A'}")
        print(f"Tags:        {', '.join(plugin.metadata.tags) or 'N/A'}")
        print(f"Path:        {plugin.path}")
        
        if plugin.dependencies:
            print(f"\nDependencies:")
            for dep in plugin.dependencies:
                optional = " (optional)" if dep.optional else ""
                print(f"  - {dep.name} {dep.version_constraint}{optional}")
        
        if plugin.is_enabled and plugin.enabled_at:
            print(f"\nEnabled at:  {plugin.enabled_at}")
        if plugin.installed_at:
            print(f"Installed at: {plugin.installed_at}")
        
        return 0


class CheckCommand(BaseCommand):
    """Check for plugin updates."""
    
    name = "check"
    description = "Check for plugin updates"
    
    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "name",
            nargs="?",
            help="Specific plugin to check (optional)"
        )
        parser.add_argument(
            "--json",
            action="store_true",
            help="Output results as JSON"
        )
    
    def execute(self, args: argparse.Namespace) -> int:
        import json
        
        plugins_to_check = []
        if args.name:
            plugin = self.manager.get_plugin(args.name)
            if not plugin:
                print(f"Plugin not found: {args.name}")
                return 1
            plugins_to_check = [plugin]
        else:
            plugins_to_check = self.manager.list_plugins()
        
        if not plugins_to_check:
            print("No plugins installed.")
            return 0
        
        results = {
            "checked": [],
            "updates_available": {},
            "up_to_date": [],
            "not_found": [],
            "errors": {}
        }
        
        for plugin in plugins_to_check:
            name = plugin.metadata.name
            current_version = plugin.metadata.version
            
            results["checked"].append({
                "name": name,
                "current_version": current_version
            })
            
            try:
                latest = self.manager._fetch_latest_version(name)
                
                if latest is None:
                    results["not_found"].append(name)
                    continue
                
                from ..utils.version import Version
                current_ver = Version.parse(current_version)
                latest_ver = Version.parse(latest)
                
                if latest_ver > current_ver:
                    results["updates_available"][name] = {
                        "current": str(current_ver),
                        "latest": str(latest_ver),
                        "behind": self._count_versions_behind(current_ver, latest_ver)
                    }
                else:
                    results["up_to_date"].append(name)
                    
            except Exception as e:
                results["errors"][name] = str(e)
        
        if args.json:
            print(json.dumps(results, indent=2))
        else:
            self._print_results(results)
        
        return 0 if not results["updates_available"] else 1
    
    def _count_versions_behind(self, current: 'Version', latest: 'Version') -> str:
        """Calculate how many versions behind current is."""
        if latest.major > current.major:
            return f"{latest.major - current.major} major"
        elif latest.minor > current.minor:
            return f"{latest.minor - current.minor} minor"
        elif latest.patch > current.patch:
            return f"{latest.patch - current.patch} patch"
        return ""
    
    def _print_results(self, results: dict) -> None:
        """Print check results in human-readable format."""
        # Updates available
        if results["updates_available"]:
            print("Available updates:")
            print(f"{'Plugin':<20} {'Current':<12} {'Latest':<12} {'Behind'}")
            print("-" * 60)
            for name, info in results["updates_available"].items():
                behind = info.get("behind", "")
                print(f"{name:<20} {info['current']:<12} {info['latest']:<12} {behind}")
            print()
        
        # Up to date
        if results["up_to_date"]:
            if len(results["up_to_date"]) == 1:
                print(f"{results['up_to_date'][0]} is up to date")
            else:
                print(f"{len(results['up_to_date'])} plugins are up to date")
        
        # Not found in registry
        if results["not_found"]:
            if len(results["not_found"]) == 1:
                print(f"{results['not_found'][0]}: not found in registry")
            else:
                print(f"{len(results['not_found'])} plugins not found in registry")
        
        # Errors
        if results["errors"]:
            print("\nErrors during check:")
            for name, error in results["errors"].items():
                print(f"  {name}: {error}")
        
        # Summary if no updates and no errors
        if not results["updates_available"] and not results["errors"]:
            if not results["up_to_date"] and not results["not_found"]:
                print("No plugins to check.")
            elif results["up_to_date"] and not results["not_found"]:
                print("All plugins are up to date!")


class TreeCommand(BaseCommand):
    """Show dependency tree."""
    
    name = "tree"
    description = "Show plugin dependency tree"
    
    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "name",
            help="Plugin name"
        )
    
    def execute(self, args: argparse.Namespace) -> int:
        tree = self.manager.get_dependency_tree(args.name)
        print(tree)
        return 0


class ConfigCommand(BaseCommand):
    """Manage configuration."""
    
    name = "config"
    description = "Manage plugman configuration"
    
    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        subparsers = parser.add_subparsers(dest="config_action")
        
        get_parser = subparsers.add_parser("get", help="Get configuration value")
        get_parser.add_argument("key", help="Configuration key")
        
        set_parser = subparsers.add_parser("set", help="Set configuration value")
        set_parser.add_argument("key", help="Configuration key")
        set_parser.add_argument("value", help="Configuration value")
        
        subparsers.add_parser("list", help="List all configuration")
    
    def execute(self, args: argparse.Namespace) -> int:
        from ..utils.config import Config
        config = Config()
        
        if args.config_action == "get":
            value = config.get(args.key)
            print(f"{args.key} = {value}")
        
        elif args.config_action == "set":
            config.set(args.key, args.value)
            print(f"Set {args.key} = {args.value}")
        
        elif args.config_action == "list":
            from ..utils.config import Config as ConfigClass
            defaults = ConfigClass.DEFAULT_CONFIG
            print("Configuration:")
            for key, default in defaults.items():
                value = config.get(key)
                print(f"  {key} = {value} (default: {default})")
        
        else:
            print("Use 'plugman config get|set|list'")
        
        return 0


def get_all_commands() -> List[type]:
    """Get all available command classes."""
    return [
        ListCommand,
        InstallCommand,
        UninstallCommand,
        EnableCommand,
        DisableCommand,
        InfoCommand,
        CheckCommand,
        TreeCommand,
        ConfigCommand,
    ]
