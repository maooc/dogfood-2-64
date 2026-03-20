"""Commands module for plugman CLI."""

from plugman.commands.install import install
from plugman.commands.uninstall import uninstall
from plugman.commands.enable import enable
from plugman.commands.disable import disable
from plugman.commands.list import list_plugins
from plugman.commands.info import info
from plugman.commands.check import check

__all__ = [
    "install",
    "uninstall",
    "enable",
    "disable",
    "list_plugins",
    "info",
    "check",
]
