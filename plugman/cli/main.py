"""Main CLI entry point."""

import argparse
import sys
from typing import List, Optional

from ..core.plugin_manager import PluginManager
from ..utils.config import Config
from ..utils.logger import get_logger
from .commands import get_all_commands, BaseCommand


def create_parser() -> argparse.ArgumentParser:
    """Create the argument parser."""
    parser = argparse.ArgumentParser(
        prog="plugman",
        description="A local plugin manager with dependency resolution and isolated loading",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  plugman list                    List all installed plugins
  plugman install ./my-plugin     Install a plugin from local directory
  plugman install https://...     Install a plugin from URL
  plugman enable my-plugin        Enable a plugin
  plugman disable my-plugin       Disable a plugin
  plugman uninstall my-plugin     Uninstall a plugin
  plugman info my-plugin          Show plugin information
  plugman check                   Check for updates
  plugman tree my-plugin          Show dependency tree
        """
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 0.1.0"
    )
    
    parser.add_argument(
        "--config",
        help="Path to configuration file"
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose output"
    )
    
    return parser


def setup_subcommands(parser: argparse.ArgumentParser, manager: PluginManager) -> dict:
    """Setup subcommands from built-in commands and plugin extensions."""
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    command_map = {}
    
    for cmd_class in get_all_commands():
        cmd_instance = cmd_class(manager)
        cmd_parser = subparsers.add_parser(
            cmd_class.name,
            help=cmd_class.description
        )
        cmd_instance.add_arguments(cmd_parser)
        command_map[cmd_class.name] = cmd_instance
    
    extensions = manager.get_command_extensions()
    for cmd_name, handler in extensions.items():
        if cmd_name not in command_map:
            cmd_parser = subparsers.add_parser(
                cmd_name,
                help=f"Extension command from plugin"
            )
            command_map[cmd_name] = handler
    
    return command_map


def main(args: Optional[List[str]] = None) -> int:
    """Main entry point."""
    parser = create_parser()
    
    parsed_args, remaining = parser.parse_known_args(args)
    
    config = Config(parsed_args.config) if parsed_args.config else Config()
    
    if parsed_args.verbose:
        import logging
        logging.getLogger("plugman").setLevel(logging.DEBUG)
    
    logger = get_logger("plugman.cli")
    
    try:
        manager = PluginManager(config)
    except Exception as e:
        print(f"Failed to initialize plugin manager: {e}", file=sys.stderr)
        return 1
    
    command_map = setup_subcommands(parser, manager)
    
    parsed_args = parser.parse_args(args)
    
    if not getattr(parsed_args, 'command', None):
        parser.print_help()
        return 0
    
    command = command_map.get(parsed_args.command)
    
    if command is None:
        print(f"Unknown command: {parsed_args.command}", file=sys.stderr)
        return 1
    
    try:
        if isinstance(command, BaseCommand):
            return command.execute(parsed_args)
        else:
            return command(parsed_args)
    except KeyboardInterrupt:
        print("\nOperation cancelled", file=sys.stderr)
        return 130
    except Exception as e:
        logger.error(f"Command failed: {e}")
        if parsed_args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
