#!/bin/bash

# Gemini Supervisor - Installation Script
# This script installs the Gemini Supervisor MCP server

set -e

echo "🚀 Installing Gemini Supervisor MCP Server..."

# Check if Python 3 is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 is required but not installed."
    echo "Please install Python 3.8 or later and try again."
    exit 1
fi

# Check Python version
python_version=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
required_version="3.8"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" = "$required_version" ]; then
    echo "✅ Python $python_version detected"
else
    echo "❌ Error: Python $required_version or later is required. Found: $python_version"
    exit 1
fi

# Check if Gemini CLI is installed
if ! command -v gemini &> /dev/null; then
    echo "❌ Error: Gemini CLI is not installed."
    echo "Please install Gemini CLI first:"
    echo "  npm install -g @google/gemini-cli"
    exit 1
fi

echo "✅ Gemini CLI detected: $(which gemini)"

# Install the package
echo "📦 Installing Gemini Supervisor..."
pip3 install -e .

# Check if installation was successful
if python3 -c "import gemini_supervisor" 2>/dev/null; then
    echo "✅ Installation successful!"
else
    echo "❌ Installation failed. Please check the error messages above."
    exit 1
fi

echo ""
echo "🎉 Gemini Supervisor is now installed!"
echo ""
echo "Next steps:"
echo "1. Add this MCP server to your Claude Code configuration:"
echo "   gemini-supervisor: python3 -m gemini_supervisor.server"
echo ""
echo "2. Start using it with Claude Code:"
echo "   - ask_gemini: Send prompts to Gemini CLI"
echo "   - start_mission: Begin autonomous missions"
echo "   - get_mission_status: Check progress"
echo ""
echo "See README.md for detailed usage instructions."