#!/bin/bash
# Quick Start Script for Feedback Analysis System
# ================================================

set -e

echo "=============================================="
echo "Feedback Analysis System - Quick Start"
echo "=============================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check Python version
echo "Checking Python version..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
REQUIRED_VERSION="3.9"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then 
    echo -e "${RED}Error: Python 3.9 or higher is required (found $PYTHON_VERSION)${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Python version OK: $PYTHON_VERSION${NC}"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    echo -e "${GREEN}✓ Virtual environment created${NC}"
else
    echo -e "${YELLOW}Virtual environment already exists${NC}"
fi
echo ""

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate
echo -e "${GREEN}✓ Virtual environment activated${NC}"
echo ""

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip -q
echo -e "${GREEN}✓ Pip upgraded${NC}"
echo ""

# Install requirements
echo "Installing dependencies..."
pip install -r requirements.txt -q
echo -e "${GREEN}✓ Dependencies installed${NC}"
echo ""

# Create directories
echo "Creating directories..."
mkdir -p data/output data/logs
echo -e "${GREEN}✓ Directories created${NC}"
echo ""

# Check for .env file
if [ ! -f ".env" ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo -e "${YELLOW}⚠ Please edit .env file with your API keys${NC}"
else
    echo -e "${GREEN}✓ .env file exists${NC}"
fi
echo ""

# Test provider
echo "Testing LLM provider..."
python src/main.py test-provider || echo -e "${YELLOW}⚠ Provider test failed. Check your configuration.${NC}"
echo ""

echo "=============================================="
echo -e "${GREEN}Setup complete!${NC}"
echo "=============================================="
echo ""
echo "Next steps:"
echo ""
echo "1. Edit .env file with your API keys (if using cloud providers)"
echo ""
echo "2. Run the demo:"
echo "   make demo"
echo ""
echo "3. Or launch the UI:"
echo "   make ui"
echo ""
echo "4. Or use Docker:"
echo "   docker-compose up -d"
echo ""
echo "For more options, see README.md"
echo ""
