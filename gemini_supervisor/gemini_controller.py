"""
Gemini CLI Controller - Interface for controlling Gemini CLI subprocess
"""

import asyncio
import subprocess
import json
import os
import tempfile
from typing import Dict, List, Optional, Any
from pathlib import Path

class GeminiController:
    def __init__(self):
        self.last_working_directory = None
        
    async def ask(self, prompt: str, timeout: int = 60) -> Dict[str, Any]:
        """
        Send a simple prompt to Gemini CLI
        """
        try:
            cmd = ['gemini', '-p', prompt]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                stdin=asyncio.subprocess.PIPE,
                cwd=self.last_working_directory
            )
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(input=b""),
                timeout=timeout
            )
            
            return {
                "success": process.returncode == 0,
                "returncode": process.returncode,
                "stdout": stdout.decode('utf-8', errors='replace').strip(),
                "stderr": stderr.decode('utf-8', errors='replace').strip(),
                "command": ' '.join(cmd),
                "working_directory": self.last_working_directory or os.getcwd()
            }
            
        except asyncio.TimeoutError:
            return {
                "success": False,
                "error": f"Gemini CLI timed out after {timeout} seconds",
                "command": ' '.join(cmd)
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "command": ' '.join(cmd)
            }
    
    async def ask_with_files(self, prompt: str, files: List[str] = None, all_files: bool = False) -> Dict[str, Any]:
        """
        Send a prompt to Gemini CLI with file context
        """
        try:
            cmd = ['gemini', '-p', prompt]
            
            if all_files:
                cmd.extend(['--all-files'])
            
            # Change to directory if files are specified
            working_dir = self.last_working_directory
            if files and files[0]:
                # Use directory of first file as working directory
                first_file_path = Path(files[0])
                if first_file_path.is_absolute():
                    working_dir = str(first_file_path.parent)
                else:
                    working_dir = os.getcwd()
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                stdin=asyncio.subprocess.PIPE,
                cwd=working_dir
            )
            
            # If specific files are provided, we can mention them in the prompt
            input_text = ""
            if files and not all_files:
                file_context = "\\n".join([f"File: {f}" for f in files if f])
                input_text = f"Consider these files:\\n{file_context}\\n\\n"
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(input=input_text.encode('utf-8')),
                timeout=60
            )
            
            return {
                "success": process.returncode == 0,
                "returncode": process.returncode,
                "stdout": stdout.decode('utf-8', errors='replace').strip(),
                "stderr": stderr.decode('utf-8', errors='replace').strip(),
                "command": ' '.join(cmd),
                "working_directory": working_dir or os.getcwd(),
                "files_included": files if files else [],
                "all_files_mode": all_files
            }
            
        except asyncio.TimeoutError:
            return {
                "success": False,
                "error": "Gemini CLI timed out after 60 seconds",
                "command": ' '.join(cmd)
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "command": ' '.join(cmd)
            }
    
    async def ask_interactive(self, initial_prompt: str) -> Dict[str, Any]:
        """
        Start an interactive session with Gemini CLI
        """
        try:
            cmd = ['gemini', '-i', initial_prompt]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                stdin=asyncio.subprocess.PIPE,
                cwd=self.last_working_directory
            )
            
            return {
                "success": True,
                "message": "Interactive session started",
                "process_id": process.pid,
                "command": ' '.join(cmd)
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "command": ' '.join(cmd)
            }
    
    def set_working_directory(self, directory: str) -> Dict[str, Any]:
        """
        Set the working directory for future Gemini CLI calls
        """
        try:
            if not os.path.exists(directory):
                return {
                    "success": False,
                    "error": f"Directory does not exist: {directory}"
                }
            
            if not os.path.isdir(directory):
                return {
                    "success": False,
                    "error": f"Path is not a directory: {directory}"
                }
            
            self.last_working_directory = os.path.abspath(directory)
            return {
                "success": True,
                "working_directory": self.last_working_directory,
                "message": f"Working directory set to: {self.last_working_directory}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get current controller status
        """
        return {
            "working_directory": self.last_working_directory or os.getcwd(),
            "gemini_cli_available": self._check_gemini_available(),
            "status": "ready"
        }
    
    def _check_gemini_available(self) -> bool:
        """
        Check if Gemini CLI is available
        """
        try:
            result = subprocess.run(['which', 'gemini'], capture_output=True, text=True)
            return result.returncode == 0
        except Exception:
            return False