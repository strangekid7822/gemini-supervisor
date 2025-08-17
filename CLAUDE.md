# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Gemini Supervisor is an MCP (Model Context Protocol) server that enables Claude to autonomously control and supervise Google's Gemini CLI. The system allows Claude to orchestrate complex multi-step tasks using Gemini's free tier while providing intelligent supervision and decision-making.

## Development Commands

### Installation & Setup
```bash
# Install globally (recommended)
pip3 install .

# Install locally for development
pip3 install -e .

# Add to Claude Code globally
claude mcp add gemini-supervisor gemini-supervisor -s user

# Add to Claude Code locally
claude mcp add gemini-supervisor "python3" -m gemini_supervisor.server -s local
```

### Testing the Server
```bash
# Test the MCP server directly
python3 -m gemini_supervisor.server

# Check Python imports
python3 -c "import gemini_supervisor"

# Verify Gemini CLI availability
gemini --version
which gemini
```

### Prerequisites Verification
```bash
# Ensure Gemini CLI is installed and authenticated
npm install -g @google/gemini-cli
gemini  # Follow authentication prompts
```

## Architecture

### Core Components

**MCP Server (`server.py`)**: Main entry point that implements the MCP protocol, exposing tools for Claude to interact with Gemini CLI. Handles tool registration and request routing.

**Gemini Controller (`gemini_controller.py`)**: Interface layer for Gemini CLI subprocess management. Handles command execution, file context inclusion, and working directory management.

**Mission Manager (`mission_manager.py`)**: Autonomous mission planning and execution engine. Breaks down complex tasks into steps, tracks progress, and manages mission state persistence.

### Data Flow
```
Claude → MCP Server → Gemini Controller → Gemini CLI → Gemini API
   ↑                     ↑
   ├─ Mission Manager ────┘
   └─ Progress tracking & decision making
```

### Available MCP Tools

- `ask_gemini`: Send simple prompts to Gemini CLI
- `ask_gemini_with_files`: Send prompts with file context (specific files or all files)
- `start_mission`: Begin autonomous mission with Claude supervision
- `get_mission_status`: Check current mission progress and status
- `continue_mission`: Resume or modify ongoing missions
- `gemini_help`: Display available functions and examples

### Mission System

Missions are autonomous task execution workflows where:
1. Claude receives a high-level mission description
2. Mission Manager uses Gemini to break it into actionable steps
3. Each step is executed by Gemini with file context
4. Claude reviews results and decides next actions
5. Progress is saved to `mission_<timestamp>.json` files

Mission steps are categorized as: "analyze", "code", "test", "document", "research"

### Working Directory Management

The Gemini Controller maintains a working directory state that persists across calls. When files are specified, the controller automatically adjusts the working directory to the parent directory of the first file path.

## Key Design Patterns

- **Async subprocess management**: All Gemini CLI interactions use asyncio for non-blocking execution
- **Error resilience**: Comprehensive error handling with detailed error reporting
- **State persistence**: Mission state is saved to JSON files for recovery
- **Context-aware execution**: File context is automatically included when using `ask_gemini_with_files`
- **Progressive execution**: Missions execute step-by-step with review between each step

## File Organization

- `gemini_supervisor/`: Main package directory
- `server.py`: MCP server implementation and tool definitions
- `gemini_controller.py`: Gemini CLI interface and subprocess management
- `mission_manager.py`: Autonomous mission planning and execution logic
- `setup.py`: Package configuration with console script entry point
- `requirements.txt`: Python dependencies (mcp, asyncio-subprocess, pathlib2)

## Development Notes

- The system requires Gemini CLI to be installed and authenticated
- Working directory changes persist across tool calls within a session
- Mission files are created in the working directory for each mission
- All Gemini CLI commands include timeout handling (default 60 seconds)
- File context inclusion supports both specific files and all-files mode