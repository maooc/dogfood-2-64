"""Example echo plugin for plugman."""

import click
from rich.console import Console
from rich.panel import Panel


console = Console()


@click.command()
@click.argument("text", required=False)
@click.option("--uppercase", "-u", is_flag=True, help="Convert to uppercase")
@click.option("--lowercase", "-l", is_flag=True, help="Convert to lowercase")
@click.option("--repeat", "-r", default=1, help="Number of times to repeat")
def echo(text: str, uppercase: bool, lowercase: bool, repeat: int):
    """Echo text with optional transformations."""
    if not text:
        text = "Hello from echo plugin!"
    
    result = text
    
    if uppercase and lowercase:
        console.print("[yellow]Warning: Both uppercase and lowercase specified. Using uppercase.[/yellow]")
        lowercase = False
    
    if uppercase:
        result = result.upper()
    elif lowercase:
        result = result.lower()
    
    for i in range(repeat):
        console.print(Panel(result, title=f"Echo #{i + 1}", border_style="cyan"))
