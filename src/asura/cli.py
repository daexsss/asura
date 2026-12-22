"""CLI interface for ASURA"""
import asyncio
import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown

from asura.conversation.service import ConversationService
from asura.storage.database import init_database
from asura.config.settings import settings


console = Console()


@click.group()
def cli():
    """ASURA - AI Driving Companion with Personality and Environment Intelligence"""
    pass


@cli.command()
def chat():
    """Start interactive chat with ASURA"""
    asyncio.run(interactive_chat())


@cli.command()
def environment():
    """Show current environment state"""
    asyncio.run(show_environment())


@cli.command()
def status():
    """Show system status"""
    show_status()


async def interactive_chat():
    """Interactive chat session"""
    # Initialize
    await init_database()

    console.print(Panel.fit(
        "[bold cyan]ASURA[/bold cyan] - AI Driving Companion\n"
        "Type your messages below. Commands:\n"
        "  /env - Show current environment\n"
        "  /exit - Exit chat\n"
        "  /help - Show this help",
        title="Welcome",
        border_style="cyan"
    ))

    # Check configuration
    if not settings.llm_api_key:
        console.print("[yellow]⚠ Warning: LLM_API_KEY not set. Using mock mode.[/yellow]")

    if settings.use_mock_providers:
        console.print("[yellow]⚠ Using mock environment providers (no real weather data).[/yellow]")

    console.print()

    # Initialize service
    try:
        service = ConversationService()
    except Exception as e:
        console.print(f"[red]Error initializing service: {e}[/red]")
        return

    session_id = "cli_session"

    # Collect initial environment
    console.print("[dim]Collecting initial environment data...[/dim]")
    try:
        await service.refresh_environment()
        console.print("[green]✓[/green] Environment data ready\n")
    except Exception as e:
        console.print(f"[yellow]Warning: Could not collect environment: {e}[/yellow]\n")

    # Chat loop
    while True:
        try:
            # Get user input
            user_input = console.input("[bold blue]You:[/bold blue] ")

            if not user_input.strip():
                continue

            # Handle commands
            if user_input.strip() == "/exit":
                console.print("\n[cyan]Goodbye![/cyan]")
                break

            if user_input.strip() == "/help":
                console.print(Panel(
                    "/env - Show current environment\n"
                    "/exit - Exit chat\n"
                    "/help - Show this help",
                    title="Commands",
                    border_style="cyan"
                ))
                continue

            if user_input.strip() == "/env":
                await display_environment(service)
                continue

            # Process message
            console.print("[dim]Processing...[/dim]", end="\r")

            try:
                result = await service.handle_user_message(
                    session_id=session_id,
                    text=user_input,
                )

                # Clear "Processing..." line
                console.print(" " * 20, end="\r")

                # Display response
                response = result.get("response", "")
                console.print(f"[bold cyan]ASURA:[/bold cyan] {response}")

                # Show warnings if any
                warnings = result.get("guard_warnings", [])
                if warnings:
                    console.print(f"[dim yellow]⚠ Warnings: {', '.join(warnings)}[/dim yellow]")

                console.print()

            except Exception as e:
                console.print(f"[red]Error: {e}[/red]\n")

        except KeyboardInterrupt:
            console.print("\n\n[cyan]Goodbye![/cyan]")
            break
        except EOFError:
            console.print("\n\n[cyan]Goodbye![/cyan]")
            break


async def display_environment(service: ConversationService):
    """Display current environment"""
    try:
        env = await service.get_current_environment()

        if not env:
            console.print("[yellow]No environment data available[/yellow]")
            return

        # Create table
        table = Table(title="Current Environment", show_header=True, header_style="bold cyan")
        table.add_column("Category", style="cyan")
        table.add_column("Data", style="white")

        # Location
        location = env.get("location", {})
        table.add_row(
            "Location",
            f"{location.get('latitude', 'N/A'):.4f}, {location.get('longitude', 'N/A'):.4f}"
        )

        # Weather
        weather = env.get("weather")
        if weather:
            weather_info = []
            if weather.get("temperature") is not None:
                weather_info.append(f"Temp: {weather['temperature']}°C")
            if weather.get("weather"):
                weather_info.append(f"Condition: {weather['weather']}")
            if weather.get("visibility") is not None:
                weather_info.append(f"Visibility: {weather['visibility']}m")
            if weather.get("aqi") is not None:
                weather_info.append(f"AQI: {weather['aqi']}")

            table.add_row("Weather", " | ".join(weather_info) if weather_info else "N/A")

        # Astronomy
        astronomy = env.get("astronomy")
        if astronomy:
            astro_info = []
            if astronomy.get("sunset"):
                astro_info.append(f"Sunset: {astronomy['sunset'][11:16]}")
            if astronomy.get("minutes_to_sunset") is not None:
                mins = astronomy["minutes_to_sunset"]
                if mins > 0:
                    astro_info.append(f"In {mins:.0f} min")

            table.add_row("Astronomy", " | ".join(astro_info) if astro_info else "N/A")

        console.print(table)
        console.print()

    except Exception as e:
        console.print(f"[red]Error displaying environment: {e}[/red]")


async def show_environment():
    """Show current environment command"""
    await init_database()
    service = ConversationService()

    console.print("[dim]Collecting environment data...[/dim]\n")
    await service.refresh_environment()
    await display_environment(service)


def show_status():
    """Show system status"""
    table = Table(title="ASURA System Status", show_header=True, header_style="bold cyan")
    table.add_column("Component", style="cyan")
    table.add_column("Status", style="white")

    # LLM Configuration
    llm_status = "✓ Configured" if settings.llm_api_key else "✗ Not configured"
    table.add_row("LLM", llm_status)
    table.add_row("  Model", settings.llm_model)
    table.add_row("  Base URL", settings.llm_base_url)

    # Weather Provider
    weather_status = "Mock" if settings.use_mock_providers else "Caiyun API"
    if not settings.use_mock_providers and not settings.caiyun_api_token:
        weather_status = "✗ Not configured (falling back to mock)"
    table.add_row("Weather Provider", weather_status)

    # Location
    table.add_row(
        "Location",
        f"{settings.default_latitude:.4f}, {settings.default_longitude:.4f}"
    )

    # Database
    table.add_row("Database", settings.database_path)

    console.print(table)


if __name__ == "__main__":
    cli()
