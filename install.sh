#!/bin/bash

# TTS Streamer Installation Script
# Copyright 2025 Eusebio Mercado
# Licensed under Apache 2.0

set -e

echo "=========================================="
echo "  TTS Streamer Installation"
echo "  Powered by Kokoro-82M"
echo "=========================================="
echo ""

# Detect OS
OS="$(uname -s)"
case "${OS}" in
    Linux*)     MACHINE=Linux;;
    Darwin*)    MACHINE=Mac;;
    CYGWIN*)    MACHINE=Windows;;
    MINGW*)     MACHINE=Windows;;
    *)          MACHINE="UNKNOWN:${OS}"
esac

echo "Detected OS: ${MACHINE}"
echo ""

# Check Python version
echo "Checking Python version..."
PYTHON_CMD=""
if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
elif command -v python &> /dev/null; then
    PYTHON_CMD="python"
else
    echo "❌ Error: Python not found. Please install Python 3.9 or higher."
    exit 1
fi

PYTHON_VERSION=$($PYTHON_CMD --version 2>&1 | awk '{print $2}')
echo "Found Python: $PYTHON_VERSION"

# Verify Python version >= 3.9
PYTHON_MAJOR=$($PYTHON_CMD -c 'import sys; print(sys.version_info.major)')
PYTHON_MINOR=$($PYTHON_CMD -c 'import sys; print(sys.version_info.minor)')

if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 9 ]); then
    echo "❌ Error: Python 3.9 or higher is required. Found $PYTHON_VERSION"
    exit 1
fi
echo "✓ Python version OK"
echo ""

# Install espeak-ng
echo "Checking espeak-ng..."
if command -v espeak-ng &> /dev/null; then
    echo "✓ espeak-ng is already installed"
else
    echo "Installing espeak-ng..."
    case "${MACHINE}" in
        Mac)
            if command -v brew &> /dev/null; then
                brew install espeak
                echo "✓ espeak-ng installed via Homebrew"
            else
                echo "❌ Error: Homebrew not found. Please install Homebrew first:"
                echo "   /bin/bash -c \"\$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\""
                exit 1
            fi
            ;;
        Linux)
            if command -v apt-get &> /dev/null; then
                sudo apt-get update
                sudo apt-get install -y espeak-ng
                echo "✓ espeak-ng installed via apt-get"
            elif command -v yum &> /dev/null; then
                sudo yum install -y espeak-ng
                echo "✓ espeak-ng installed via yum"
            else
                echo "❌ Error: Package manager not found. Please install espeak-ng manually."
                exit 1
            fi
            ;;
        Windows)
            echo "⚠️  Windows detected. Please install espeak-ng manually:"
            echo "   1. Go to: https://github.com/espeak-ng/espeak-ng/releases"
            echo "   2. Download the latest .msi installer"
            echo "   3. Run the installer"
            echo ""
            read -p "Press Enter after installing espeak-ng to continue..."
            ;;
        *)
            echo "❌ Error: Unsupported OS. Please install espeak-ng manually."
            exit 1
            ;;
    esac
fi
echo ""

# Create virtual environment (optional but recommended)
echo "Setting up Python environment..."
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    $PYTHON_CMD -m venv venv
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi

# Activate virtual environment
echo "Activating virtual environment..."
case "${MACHINE}" in
    Windows)
        source venv/Scripts/activate
        ;;
    *)
        source venv/bin/activate
        ;;
esac
echo "✓ Virtual environment activated"
echo ""

# Upgrade pip
echo "Upgrading pip..."
$PYTHON_CMD -m pip install --upgrade pip --quiet
echo "✓ pip upgraded"
echo ""

# Install Python dependencies
echo "Installing Python dependencies..."
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
    echo "✓ Python dependencies installed"
else
    echo "❌ Error: requirements.txt not found"
    exit 1
fi
echo ""

# Create necessary directories
echo "Creating directories..."
mkdir -p audio
mkdir -p voices
echo "✓ Directories created"
echo ""

# Download models (will happen automatically on first run)
echo "=========================================="
echo "  Installation Complete!"
echo "=========================================="
echo ""
echo "To start TTS Streamer:"
echo ""
case "${MACHINE}" in
    Windows)
        echo "  1. Activate virtual environment: venv\\Scripts\\activate"
        ;;
    *)
        echo "  1. Activate virtual environment: source venv/bin/activate"
        ;;
esac
echo "  2. Start server: python web_interface.py"
echo "  3. Open browser: http://localhost:8080"
echo ""
echo "Note: Models will be downloaded automatically on first run (~200MB)"
echo ""
echo "For more information, see README_TTS_STREAMER.md"
echo ""
