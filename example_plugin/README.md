# Example Plugin for Plugman

This is an example plugin demonstrating how to extend plugman with custom commands.

## Installation

```bash
# Install from local directory
plugman install example-plugin --source ./example_plugin

# Or install in development mode
pip install -e ./example_plugin
```

## Usage

After installation, the following commands become available:

```bash
# Say hello
plugman hello

# Greet someone
plugman greet --name Alice

# Demo plugin capabilities
plugman demo
```

## Structure

```
example_plugin/
├── __init__.py       # Plugin metadata and configuration
├── cli.py            # CLI entry point
├── commands.py       # Commands provided to plugman
└── README.md         # This file
```

## Creating Your Own Plugin

To create a plugman-compatible plugin, you need to:

1. Create a Python package with a `__plugman__` dictionary in `__init__.py`:

```python
__plugman__ = {
    "name": "your-plugin-name",
    "version": "1.0.0",
    "description": "Your plugin description",
    "author": "Your Name",
    "author_email": "your@email.com",
    "dependencies": ["requests>=2.0.0"],  # Optional
    "entry_point": "your_plugin.cli:main",  # Optional
    "commands": {
        "your-command": {
            "function": "your_plugin.module:function_name",
            "help": "Description of your command",
        },
    },
}
```

2. Implement the command functions:

```python
# your_plugin/module.py
import click

def function_name():
    """Your command implementation."""
    click.echo("Hello from your plugin!")
```

3. Install your plugin using `plugman install`.
