"""ASURA - AI Driving Companion with Personality and Environment Intelligence

Main entry point for the application.
"""
import click
import asyncio
import uvicorn
from asura.cli import chat, environment, status
from asura.storage.database import init_database


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """
    ASURA - AI Driving Companion

    A vehicle-based AI companion with stable personality and environment intelligence.
    """
    pass


@cli.command()
def init():
    """Initialize database"""
    click.echo("Initializing ASURA database...")
    asyncio.run(init_database())
    click.echo("✓ Database initialized successfully")


@cli.command()
@click.option("--host", default="0.0.0.0", help="Host to bind to")
@click.option("--port", default=8000, help="Port to bind to")
@click.option("--reload", is_flag=True, help="Enable auto-reload")
def serve(host: str, port: int, reload: bool):
    """Start the FastAPI server"""
    click.echo(f"Starting ASURA API server on {host}:{port}")
    asyncio.run(init_database())

    uvicorn.run(
        "asura.api.routes:app",
        host=host,
        port=port,
        reload=reload,
    )


# Register CLI commands from cli module
cli.add_command(chat)
cli.add_command(environment)
cli.add_command(status)


def main():
    """Main entry point"""
    cli()


if __name__ == "__main__":
    main()
