"""CLI entry point for the example plugin."""

import click


@click.group()
def main():
    """Example plugin CLI."""
    pass


@main.command()
def info():
    """Show plugin information."""
    click.echo("Example Plugin v0.1.0")
    click.echo("This is a plugin for plugman.")


if __name__ == "__main__":
    main()
