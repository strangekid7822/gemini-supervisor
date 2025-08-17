#!/bin/bash

# 🚀 Gemini Supervisor - One-Command Installer
# Installs everything needed and configures Claude Code automatically

set -e

echo "🤖 Gemini Supervisor - One-Command Setup"
echo "========================================="
echo ""

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to install Node.js if needed
install_nodejs() {
    if command_exists node; then
        echo "✅ Node.js already installed: $(node --version)"
        return
    fi
    
    echo "📦 Installing Node.js..."
    if [[ "$OSTYPE" == "darwin"* ]]; then
        if command_exists brew; then
            brew install node
        else
            echo "❌ Please install Homebrew first: https://brew.sh"
            exit 1
        fi
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        curl -fsSL https://deb.nodesource.com/setup_lts.x | sudo -E bash -
        sudo apt-get install -y nodejs
    else
        echo "❌ Unsupported OS. Please install Node.js manually: https://nodejs.org"
        exit 1
    fi
}

# Function to install Python if needed
check_python() {
    if command_exists python3; then
        python_version=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
        echo "✅ Python $python_version detected"
    else
        echo "❌ Python 3.8+ required. Install from: https://python.org"
        exit 1
    fi
}

# Function to install Gemini CLI
install_gemini_cli() {
    if command_exists gemini; then
        echo "✅ Gemini CLI already installed"
        return
    fi
    
    echo "📦 Installing Gemini CLI..."
    npm install -g @google/gemini-cli
    
    if command_exists gemini; then
        echo "✅ Gemini CLI installed successfully"
    else
        echo "❌ Failed to install Gemini CLI"
        exit 1
    fi
}

# Function to setup authentication
setup_gemini_auth() {
    echo ""
    echo "🔐 Setting up Gemini authentication..."
    echo "This will open your browser for Google login."
    echo "Choose 'Login with Google' for the free tier."
    echo ""
    read -p "Press Enter to continue..."
    
    gemini || true  # Don't exit if this fails
}

# Function to install Gemini Supervisor
install_supervisor() {
    echo "📦 Installing Gemini Supervisor..."
    
    # Clone if not already present
    if [ ! -f "setup.py" ]; then
        echo "Cloning repository..."
        git clone https://github.com/strangekid7822/gemini-supervisor.git
        cd gemini-supervisor
    fi
    
    # Install the package
    pip3 install -e .
    
    # Verify installation
    if python3 -c "import gemini_supervisor" 2>/dev/null; then
        echo "✅ Gemini Supervisor installed successfully"
    else
        echo "❌ Failed to install Gemini Supervisor"
        exit 1
    fi
}

# Function to configure Claude Code
configure_claude_code() {
    echo "🔧 Configuring Claude Code..."
    
    # Try to add to Claude Code
    if command_exists claude; then
        claude mcp add gemini-supervisor "python3" -m gemini_supervisor.server -s user 2>/dev/null || {
            echo "📝 Please add this to your Claude Code MCP configuration:"
            echo ""
            echo '"gemini-supervisor": {'
            echo '  "command": "python3",'
            echo '  "args": ["-m", "gemini_supervisor.server"]'
            echo '}'
            echo ""
        }
    else
        echo "📝 Please add this to your Claude Code MCP configuration:"
        echo ""
        echo '"gemini-supervisor": {'
        echo '  "command": "python3",'
        echo '  "args": ["-m", "gemini_supervisor.server"]'
        echo '}'
        echo ""
    fi
}

# Main installation flow
main() {
    echo "Checking prerequisites..."
    check_python
    install_nodejs
    install_gemini_cli
    
    echo ""
    setup_gemini_auth
    
    echo ""
    install_supervisor
    
    echo ""
    configure_claude_code
    
    echo ""
    echo "🎉 Installation Complete!"
    echo ""
    echo "You can now use these commands in Claude Code:"
    echo "• ask_gemini \"What is the capital of France?\""
    echo "• start_mission \"Document this codebase\""
    echo "• get_mission_status"
    echo ""
    echo "See README.md for more examples and usage."
}

# Run main function
main "$@"