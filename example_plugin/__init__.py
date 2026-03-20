"""Example plugin for plugman."""

__version__ = "0.1.0"
__author__ = "Plugman Team"

__plugman__ = {
    "name": "example-plugin",
    "version": __version__,
    "description": "An example plugin that extends plugman commands.",
    "author": __author__,
    "author_email": "team@plugman.dev",
    "dependencies": [],
    "entry_point": "example_plugin.cli:main",
    "commands": {
        "hello": {
            "function": "example_plugin.commands:hello",
            "help": "Say hello from the example plugin",
        },
        "greet": {
            "function": "example_plugin.commands:greet",
            "help": "Greet someone by name",
        },
        "demo": {
            "function": "example_plugin.commands:demo",
            "help": "Demonstrate plugin capabilities",
        },
    },
}
