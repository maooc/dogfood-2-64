# Plugman - Local Plugin Manager

Plugman is a command-line tool for managing local Python plugins. It provides a simple way to install, uninstall, enable, disable, and manage plugins with support for dependency resolution and isolated loading.

## Features

- 📦 **Plugin Installation**: Install plugins from PyPI or local sources
- 🔄 **Version Management**: Support for specific versions and updates
- 📋 **Dependency Resolution**: Automatic dependency checking and installation
- 🔌 **Enable/Disable**: Toggle plugins without uninstalling them
- 🚀 **Isolated Loading**: Plugins are loaded in isolation to prevent conflicts
- 🔧 **Extensible CLI**: Plugins can extend the `plugman` command with custom subcommands
- 📝 **Metadata Discovery**: Automatic discovery of plugin metadata

## Installation

```bash
pip install plugman
```

Or install from source:

```bash
git clone https://github.com/yourusername/plugman.git
cd plugman
pip install -e .
```

## Usage

### Basic Commands

```bash
# Install a plugin
plugman install my-plugin

# Install specific version
plugman install my-plugin --version 1.0.0

# Install from local source
plugman install my-plugin --source ./path/to/plugin

# Uninstall a plugin
plugman uninstall my-plugin

# Enable/disable a plugin
plugman enable my-plugin
plugman disable my-plugin

# List installed plugins
plugman list

# List all plugins (including disabled)
plugman list --all

# Show detailed information about a plugin
plugman info my-plugin

# Check for updates and dependencies
plugman check
```

### Plugin-Provided Commands

Plugins can extend the `plugman` CLI with custom commands. After installing a plugin that provides commands, they will be automatically available:

```bash
# After installing a plugin with a "hello" command
plugman hello
```

## Creating a Plugin

To create a plugman-compatible plugin, your Python package should include metadata in its `__init__.py`:

```python
# my_plugin/__init__.py
"""My awesome plugin."""

__version__ = "1.0.0"

__plugman__ = {
    # Entry point for the plugin (optional)
    "entry_point": "my_plugin.cli:main",
    
    # Dependencies (optional)
    "dependencies": [
        "requests>=2.0.0",
        "click>=8.0.0",
    ],
    
    # Author information (optional)
    "author": "Your Name",
    "author_email": "your@email.com",
    
    # Custom commands to add to plugman CLI (optional)
    "commands": {
        "my-command": {
            "function": "my_plugin.commands:my_command",
            "help": "Description of my command",
        },
        "another-command": {
            "function": "my_plugin.commands:another_command",
            "help": "Another command description",
        },
    },
}
```

### Example Command Implementation

```python
# my_plugin/commands.py
import click

def my_command():
    """This command will be available as `plugman my-command`."""
    click.echo("Hello from my plugin!")

def another_command():
    """Another example command."""
    click.echo("This is another command!")
```

## Configuration

Plugman stores its data in `~/.plugman/`:

- `~/.plugman/plugins/`: Installed plugins
- `~/.plugman/config/`: Configuration and plugin registry

## Development

### Setup Development Environment

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install development dependencies
pip install -e ".[dev]"
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=plugman

# Run specific test file
pytest tests/test_plugin_manager.py -v
```

### Code Quality

```bash
# Format code
black plugman/ tests/

# Lint
flake8 plugman/ tests/
```

## Architecture

### Core Components

1. **Plugin**: Data model representing a plugin with metadata and state
2. **PluginManager**: Core manager handling installation, loading, and state
3. **CLI**: Click-based command-line interface with dynamic command loading

### Key Features Explained

#### Isolated Loading

Plugins are loaded in isolation using a custom import mechanism that:
- Adds the plugin's directory to `sys.path` temporarily
- Removes the plugin from `sys.modules` after loading to prevent conflicts
- Restores the original `sys.path` after loading

#### Dynamic CLI Extension

The `PlugmanCLI` class extends `click.Group` to:
- Load enabled plugins on startup
- Discover commands provided by plugins
- Make plugin commands available as subcommands under `plugman`

#### Dependency Resolution

Dependencies are resolved by:
1. Checking if the dependency is already installed
2. Verifying if the installed version meets requirements
3. Returning a list of dependencies that need installation

## License

MIT License. See [LICENSE](LICENSE) for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Support

If you encounter any issues or have questions, please file an issue on the GitHub repository.
