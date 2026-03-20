"""Commands provided by the example plugin."""

import click


def hello():
    """Say hello from the example plugin."""
    click.echo("Hello from the example plugin!")
    click.echo("This command was dynamically loaded by plugman.")


@click.option("--name", "-n", default="World", help="Name to greet")
def greet(name: str):
    """Greet someone by name."""
    click.echo(f"Hello, {name}!")


def demo():
    """Demonstrate plugin capabilities."""
    click.echo("=== Example Plugin Demo ===")
    click.echo("")
    click.echo("This plugin demonstrates:")
    click.echo("1. Dynamic command loading")
    click.echo("2. Plugin metadata")
    click.echo("3. Isolated plugin loading")
    click.echo("4. Extending plugman CLI")
    click.echo("")
    click.echo("Try these commands:")
    click.echo("  plugman hello")
    click.echo("  plugman greet --name Alice")
