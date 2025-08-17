#!/usr/bin/env python3
"""
MCP Server for supervising Gemini CLI
Allows Claude to control and orchestrate Gemini CLI operations
"""

import asyncio
import json
import sys
from typing import Any, Dict, List, Optional

from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.types import (
    Tool,
    TextContent,
    CallToolResult,
)

from .gemini_controller import GeminiController
from .mission_manager import MissionManager

class GeminiSupervisorServer:
    def __init__(self):
        self.server = Server("gemini-supervisor")
        self.gemini = GeminiController()
        self.mission_manager = MissionManager()
        self.setup_handlers()

    def setup_handlers(self):
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            return [
                Tool(
                    name="ask_gemini",
                    description="Send a prompt to Gemini CLI and get response",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "prompt": {
                                "type": "string",
                                "description": "The prompt to send to Gemini CLI"
                            },
                            "timeout": {
                                "type": "number",
                                "description": "Timeout in seconds (default: 60)",
                                "default": 60
                            }
                        },
                        "required": ["prompt"]
                    }
                ),
                Tool(
                    name="ask_gemini_with_files",
                    description="Send a prompt to Gemini CLI with file context",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "prompt": {
                                "type": "string",
                                "description": "The prompt to send to Gemini CLI"
                            },
                            "files": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of file paths to include in context"
                            },
                            "all_files": {
                                "type": "boolean",
                                "description": "Include all files in current directory",
                                "default": False
                            }
                        },
                        "required": ["prompt"]
                    }
                ),
                Tool(
                    name="start_mission",
                    description="Start a new autonomous mission with Gemini CLI",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "mission_description": {
                                "type": "string",
                                "description": "Description of the mission to accomplish"
                            },
                            "working_directory": {
                                "type": "string",
                                "description": "Directory to work in (optional)"
                            }
                        },
                        "required": ["mission_description"]
                    }
                ),
                Tool(
                    name="get_mission_status",
                    description="Get current mission status and progress",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                ),
                Tool(
                    name="continue_mission",
                    description="Continue current mission with next steps",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "instructions": {
                                "type": "string",
                                "description": "Additional instructions or modifications"
                            }
                        }
                    }
                ),
                Tool(
                    name="gemini_help",
                    description="Show available Gemini Supervisor functions and usage examples",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                )
            ]

        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> CallToolResult:
            try:
                if name == "ask_gemini":
                    result = await self.gemini.ask(
                        prompt=arguments["prompt"],
                        timeout=arguments.get("timeout", 60)
                    )
                    return CallToolResult(
                        content=[TextContent(type="text", text=json.dumps(result, indent=2))]
                    )
                
                elif name == "ask_gemini_with_files":
                    result = await self.gemini.ask_with_files(
                        prompt=arguments["prompt"],
                        files=arguments.get("files", []),
                        all_files=arguments.get("all_files", False)
                    )
                    return CallToolResult(
                        content=[TextContent(type="text", text=json.dumps(result, indent=2))]
                    )
                
                elif name == "start_mission":
                    result = await self.mission_manager.start_mission(
                        description=arguments["mission_description"],
                        working_directory=arguments.get("working_directory"),
                        gemini_controller=self.gemini
                    )
                    return CallToolResult(
                        content=[TextContent(type="text", text=json.dumps(result, indent=2))]
                    )
                
                elif name == "get_mission_status":
                    result = self.mission_manager.get_status()
                    return CallToolResult(
                        content=[TextContent(type="text", text=json.dumps(result, indent=2))]
                    )
                
                elif name == "continue_mission":
                    result = await self.mission_manager.continue_mission(
                        instructions=arguments.get("instructions"),
                        gemini_controller=self.gemini
                    )
                    return CallToolResult(
                        content=[TextContent(type="text", text=json.dumps(result, indent=2))]
                    )
                
                elif name == "gemini_help":
                    help_text = """# Gemini Supervisor Help

## Available Functions:

**ask_gemini** - Send prompt to Gemini CLI
• Usage: ask_gemini "What is the capital of France?"

**ask_gemini_with_files** - Send prompt with file context  
• Usage: ask_gemini_with_files "Explain this code" files=["main.py"]
• Usage: ask_gemini_with_files "Review codebase" all_files=true

**start_mission** - Begin autonomous mission
• Usage: start_mission "Create comprehensive documentation for this project"

**get_mission_status** - Check mission progress
• Usage: get_mission_status

**continue_mission** - Resume/modify mission
• Usage: continue_mission "Also add code examples"

**gemini_help** - Show this help
• Usage: gemini_help

## Mission Examples:
• "Document this codebase with API docs and examples"
• "Review code for bugs and suggest improvements"  
• "Create complete test suite for this project"
• "Analyze architecture and create technical overview"
"""
                    return CallToolResult(
                        content=[TextContent(type="text", text=help_text)]
                    )
                
                else:
                    return CallToolResult(
                        content=[TextContent(type="text", text=f"Unknown tool: {name}")]
                    )

            except Exception as e:
                return CallToolResult(
                    content=[TextContent(type="text", text=f"Error: {str(e)}")]
                )

    async def run(self):
        # Initialize the server
        init_options = InitializationOptions(
            server_name="gemini-supervisor",
            server_version="0.1.0",
            capabilities={}
        )
        
        # Run the server using stdio transport
        from mcp.server.stdio import stdio_server
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                init_options
            )

async def main():
    server = GeminiSupervisorServer()
    await server.run()

def cli_main():
    """Entry point for console script"""
    asyncio.run(main())

if __name__ == "__main__":
    asyncio.run(main())