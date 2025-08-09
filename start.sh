#!/bin/bash
# Mercenary Growth Operator - Simple Shell Startup Script

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🎯 Mercenary Growth Operator${NC}"
echo -e "${BLUE}   Autonomous Multi-Channel Growth Agent${NC}"
echo -e "${BLUE}   Version: 1.0.0${NC}"
echo ""

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 is not installed or not in PATH${NC}"
    exit 1
fi

# Check Python version
PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
REQUIRED_VERSION="3.11"

if ! python3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"; then
    echo -e "${RED}❌ Python 3.11+ required. Current: ${PYTHON_VERSION}${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Python version: ${PYTHON_VERSION}${NC}"

# Create necessary directories
echo -e "${BLUE}📁 Creating directories...${NC}"
mkdir -p logs data exports reports temp
echo -e "${GREEN}✅ Directories created${NC}"

# Check for .env file
if [ ! -f .env ]; then
    if [ -f .env.example ]; then
        echo -e "${YELLOW}⚠️  Creating .env from template...${NC}"
        cp .env.example .env
        echo -e "${YELLOW}📝 Please edit .env with your API keys${NC}"
    else
        echo -e "${YELLOW}⚠️  No .env file found${NC}"
    fi
fi

# Check if dependencies are installed
echo -e "${BLUE}🔍 Checking dependencies...${NC}"
if python3 -c "import click, asyncio, pydantic" 2>/dev/null; then
    echo -e "${GREEN}✅ Core dependencies found${NC}"
else
    echo -e "${RED}❌ Missing dependencies${NC}"
    echo -e "${BLUE}Installing dependencies...${NC}"
    
    # Try different installation methods
    if command -v poetry &> /dev/null; then
        echo -e "${BLUE}Using Poetry...${NC}"
        poetry install
    elif [ -f requirements.txt ]; then
        echo -e "${BLUE}Using pip...${NC}"
        python3 -m pip install -r requirements.txt
    else
        echo -e "${RED}❌ No requirements.txt found and Poetry not available${NC}"
        exit 1
    fi
fi

# Parse command line arguments
HOST="localhost"
PORT="8000"
DEBUG=false
CONFIG=""

while [[ $# -gt 0 ]]; do
    case $1 in
        --host)
            HOST="$2"
            shift 2
            ;;
        --port)
            PORT="$2"
            shift 2
            ;;
        --debug)
            DEBUG=true
            shift
            ;;
        --config)
            CONFIG="$2"
            shift 2
            ;;
        -h|--help)
            echo "Usage: $0 [options]"
            echo ""
            echo "Options:"
            echo "  --host HOST     Host to bind to (default: localhost)"
            echo "  --port PORT     Port to bind to (default: 8000)"
            echo "  --debug         Enable debug mode"
            echo "  --config FILE   Configuration file path"
            echo "  -h, --help      Show this help message"
            exit 0
            ;;
        *)
            echo -e "${RED}❌ Unknown option: $1${NC}"
            exit 1
            ;;
    esac
done

# Set up environment variables
if [ "$DEBUG" = true ]; then
    export GROWTH_DEBUG=true
    export GROWTH_LOG_LEVEL=DEBUG
    echo -e "${YELLOW}🐛 Debug mode enabled${NC}"
fi

# Build command
CMD="python3 -m src.cli run --host $HOST --port $PORT"

if [ -n "$CONFIG" ]; then
    CMD="$CMD --config $CONFIG"
fi

if [ "$DEBUG" = true ]; then
    CMD="$CMD --debug"
fi

echo ""
echo -e "${GREEN}🚀 Starting Growth Operator on $HOST:$PORT${NC}"
echo -e "${BLUE}Command: $CMD${NC}"
echo -e "${BLUE}Press Ctrl+C to stop${NC}"
echo ""

# Start the application
exec $CMD