#!/usr/bin/env python3
"""
Mercenary Growth Operator - Startup Script

This script provides an easy way to start the Growth Operator with
proper configuration and environment setup.
"""

import os
import sys
import argparse
import subprocess
from pathlib import Path


def check_python_version():
    """Check if Python version meets requirements."""
    if sys.version_info < (3, 11):
        print("❌ Error: Python 3.11 or higher is required.")
        print(f"Current version: {sys.version}")
        sys.exit(1)
    print(f"✅ Python version: {sys.version.split()[0]}")


def check_dependencies():
    """Check if required dependencies are installed."""
    try:
        import click
        import asyncio
        import pydantic
        print("✅ Core dependencies found")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Please run: pip install -r requirements.txt")
        return False


def setup_environment():
    """Set up the environment for running the Growth Operator."""
    # Create necessary directories
    directories = ["logs", "data", "exports", "reports", "temp"]
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
    print(f"✅ Created directories: {', '.join(directories)}")

    # Check for .env file
    if not Path(".env").exists():
        if Path(".env.example").exists():
            print("⚠️  No .env file found. Creating from template...")
            subprocess.run(["cp", ".env.example", ".env"])
            print("📝 Please edit .env with your actual API keys and settings")
        else:
            print("⚠️  No .env or .env.example file found")
            print("You may need to create environment configuration manually")


def start_growth_operator(args):
    """Start the Growth Operator with specified arguments."""
    print("\n🚀 Starting Mercenary Growth Operator...")
    print("=" * 50)

    # Build command
    cmd = [sys.executable, "-m", "src.cli", "run"]

    if args.host:
        cmd.extend(["--host", args.host])
    if args.port:
        cmd.extend(["--port", str(args.port)])
    if args.config:
        cmd.extend(["--config", args.config])
    if args.debug:
        cmd.append("--debug")

    # Set environment variables for debug mode
    env = os.environ.copy()
    if args.debug:
        env["GROWTH_DEBUG"] = "true"
        env["GROWTH_LOG_LEVEL"] = "DEBUG"

    try:
        # Run the Growth Operator
        subprocess.run(cmd, env=env)
    except KeyboardInterrupt:
        print("\n🛑 Growth Operator stopped by user")
    except Exception as e:
        print(f"\n❌ Error starting Growth Operator: {e}")
        sys.exit(1)


def main():
    """Main entry point for the startup script."""
    parser = argparse.ArgumentParser(
        description="Mercenary Growth Operator Startup Script",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python start.py                    # Start with default settings
  python start.py --debug           # Start in debug mode
  python start.py --port 9000       # Start on port 9000
  python start.py --config prod.env # Use custom config file

For more options, use: python -m src.cli --help
        """
    )

    parser.add_argument(
        "--host",
        default="localhost",
        help="Host to bind to (default: localhost)"
    )

    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port to bind to (default: 8000)"
    )

    parser.add_argument(
        "--config",
        help="Path to configuration file"
    )

    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug mode"
    )

    parser.add_argument(
        "--skip-checks",
        action="store_true",
        help="Skip dependency and environment checks"
    )

    args = parser.parse_args()

    # Header
    print("🎯 Mercenary Growth Operator")
    print("   Autonomous Multi-Channel Growth Agent")
    print("   Version: 1.0.0")
    print()

    if not args.skip_checks:
        # Run checks
        print("🔍 Running pre-flight checks...")
        check_python_version()

        if not check_dependencies():
            print("\n💡 Quick fix: Run one of these commands:")
            print("   pip install -r requirements.txt")
            print("   make install")
            print("   poetry install")
            sys.exit(1)

        setup_environment()
        print()

    # Start the application
    start_growth_operator(args)


if __name__ == "__main__":
    main()