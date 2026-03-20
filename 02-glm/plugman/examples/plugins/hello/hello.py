"""Example hello plugin for plugman."""

import click
from rich.console import Console


console = Console()


@click.command()
@click.option("--name", "-n", default="World", help="Name to greet")
def hello(name: str):
    """Say hello from the hello plugin."""
    console.print(f"[green]Hello, {name}![/green]")
    console.print("[dim]This is a sample plugin for plugman.[/dim]")


@click.command()
def hello_info():
    """Show hello plugin info."""
    console.print("[cyan]Hello Plugin v1.0.0[/cyan]")
    console.print("A simple greeting plugin for demonstration.")
