"""
Mission Manager - Handles autonomous mission planning and execution
"""

import json
import os
import time
from typing import Dict, List, Optional, Any
from pathlib import Path
from datetime import datetime

class MissionManager:
    def __init__(self):
        self.current_mission = None
        self.mission_history = []
        self.mission_file = None
        
    async def start_mission(self, description: str, working_directory: Optional[str] = None, gemini_controller=None) -> Dict[str, Any]:
        """
        Start a new autonomous mission
        """
        try:
            # Set up mission
            mission_id = f"mission_{int(time.time())}"
            working_dir = working_directory or os.getcwd()
            
            # Set working directory for Gemini controller
            if gemini_controller and working_directory:
                gemini_controller.set_working_directory(working_directory)
            
            mission = {
                "id": mission_id,
                "description": description,
                "working_directory": working_dir,
                "status": "planning",
                "created_at": datetime.now().isoformat(),
                "steps": [],
                "current_step": 0,
                "completed_steps": 0,
                "results": [],
                "errors": []
            }
            
            # Save mission to file
            mission_file = os.path.join(working_dir, f"{mission_id}.json")
            self.mission_file = mission_file
            self._save_mission(mission)
            
            # Break down mission into steps using Gemini
            if gemini_controller:
                planning_result = await self._plan_mission_steps(description, gemini_controller)
                if planning_result["success"]:
                    mission["steps"] = planning_result.get("steps", [])
                    mission["status"] = "ready"
                else:
                    mission["errors"].append(f"Planning failed: {planning_result.get('error', 'Unknown error')}")
                    mission["status"] = "failed"
            
            self.current_mission = mission
            self._save_mission(mission)
            
            return {
                "success": True,
                "mission_id": mission_id,
                "mission": mission,
                "message": f"Mission '{description}' started with {len(mission['steps'])} steps"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def continue_mission(self, instructions: Optional[str] = None, gemini_controller=None) -> Dict[str, Any]:
        """
        Continue current mission or modify it with new instructions
        """
        if not self.current_mission:
            return {
                "success": False,
                "error": "No active mission to continue"
            }
        
        try:
            mission = self.current_mission
            
            if instructions:
                # Modify mission based on new instructions
                modify_result = await self._modify_mission(instructions, gemini_controller)
                if not modify_result["success"]:
                    return modify_result
            
            # Execute next step
            if mission["current_step"] < len(mission["steps"]):
                step_result = await self._execute_current_step(gemini_controller)
                return step_result
            else:
                mission["status"] = "completed"
                self._save_mission(mission)
                return {
                    "success": True,
                    "message": "Mission completed successfully!",
                    "mission": mission
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get current mission status
        """
        if not self.current_mission:
            return {
                "active_mission": False,
                "message": "No active mission"
            }
        
        mission = self.current_mission
        progress = (mission["completed_steps"] / len(mission["steps"]) * 100) if mission["steps"] else 0
        
        return {
            "active_mission": True,
            "mission_id": mission["id"],
            "description": mission["description"],
            "status": mission["status"],
            "progress_percent": round(progress, 1),
            "current_step": mission["current_step"] + 1,
            "total_steps": len(mission["steps"]),
            "completed_steps": mission["completed_steps"],
            "working_directory": mission["working_directory"],
            "created_at": mission["created_at"],
            "recent_results": mission["results"][-3:] if mission["results"] else [],
            "errors": mission["errors"]
        }
    
    async def _plan_mission_steps(self, description: str, gemini_controller) -> Dict[str, Any]:
        """
        Use Gemini to break down mission into steps
        """
        planning_prompt = f"""
You are a mission planning assistant. Break down this task into clear, actionable steps:

MISSION: {description}

Please respond with a JSON array of steps, where each step has:
- "action": A clear description of what to do
- "type": One of "analyze", "code", "test", "document", "research"
- "expected_result": What should be accomplished

Example format:
[
    {{"action": "Analyze the codebase structure", "type": "analyze", "expected_result": "Understanding of project layout"}},
    {{"action": "Write unit tests for core functions", "type": "test", "expected_result": "Comprehensive test coverage"}}
]

Only respond with the JSON array, no other text.
"""
        
        try:
            result = await gemini_controller.ask(planning_prompt, timeout=30)
            
            if not result["success"]:
                return {
                    "success": False,
                    "error": f"Gemini planning failed: {result.get('error', 'Unknown error')}"
                }
            
            # Try to parse JSON response
            response_text = result["stdout"]
            
            # Clean up response (remove any markdown formatting)
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0]
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0]
            
            steps = json.loads(response_text.strip())
            
            if not isinstance(steps, list):
                return {
                    "success": False,
                    "error": "Gemini did not return a valid step list"
                }
            
            return {
                "success": True,
                "steps": steps,
                "raw_response": result["stdout"]
            }
            
        except json.JSONDecodeError as e:
            return {
                "success": False,
                "error": f"Failed to parse Gemini's planning response as JSON: {e}",
                "raw_response": result.get("stdout", "")
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _execute_current_step(self, gemini_controller) -> Dict[str, Any]:
        """
        Execute the current step of the mission
        """
        mission = self.current_mission
        current_step_index = mission["current_step"]
        
        if current_step_index >= len(mission["steps"]):
            return {
                "success": False,
                "error": "No more steps to execute"
            }
        
        current_step = mission["steps"][current_step_index]
        
        # Create detailed prompt for executing this step
        execution_prompt = f"""
You are executing step {current_step_index + 1} of {len(mission["steps"])} in a mission.

MISSION: {mission["description"]}
CURRENT STEP: {current_step["action"]}
STEP TYPE: {current_step["type"]}
EXPECTED RESULT: {current_step["expected_result"]}

Working directory: {mission["working_directory"]}

Previous steps completed: {mission["completed_steps"]}

Please execute this step. If you need to read files, write code, or perform analysis, describe what you're doing and provide the results.
"""
        
        try:
            # Execute step using Gemini
            result = await gemini_controller.ask_with_files(
                execution_prompt,
                all_files=True  # Give Gemini access to all files for context
            )
            
            step_result = {
                "step_index": current_step_index,
                "step": current_step,
                "executed_at": datetime.now().isoformat(),
                "gemini_result": result,
                "success": result["success"]
            }
            
            # Update mission
            mission["results"].append(step_result)
            
            if result["success"]:
                mission["completed_steps"] += 1
                mission["current_step"] += 1
                
                if mission["current_step"] >= len(mission["steps"]):
                    mission["status"] = "completed"
                else:
                    mission["status"] = "in_progress"
            else:
                mission["errors"].append(f"Step {current_step_index + 1} failed: {result.get('error', 'Unknown error')}")
                mission["status"] = "error"
            
            self._save_mission(mission)
            
            return {
                "success": True,
                "step_result": step_result,
                "mission_status": mission["status"],
                "next_step": mission["current_step"] + 1 if mission["current_step"] < len(mission["steps"]) else None
            }
            
        except Exception as e:
            error_msg = f"Exception executing step {current_step_index + 1}: {str(e)}"
            mission["errors"].append(error_msg)
            mission["status"] = "error"
            self._save_mission(mission)
            
            return {
                "success": False,
                "error": error_msg
            }
    
    async def _modify_mission(self, instructions: str, gemini_controller) -> Dict[str, Any]:
        """
        Modify current mission based on new instructions
        """
        # This could be implemented to adjust mission steps based on new requirements
        # For now, just add instructions as a note
        self.current_mission["modifications"] = self.current_mission.get("modifications", [])
        self.current_mission["modifications"].append({
            "instructions": instructions,
            "added_at": datetime.now().isoformat()
        })
        
        self._save_mission(self.current_mission)
        
        return {
            "success": True,
            "message": f"Mission modified with new instructions: {instructions}"
        }
    
    def _save_mission(self, mission: Dict[str, Any]):
        """
        Save mission to file
        """
        if self.mission_file:
            try:
                with open(self.mission_file, 'w') as f:
                    json.dump(mission, f, indent=2)
            except Exception as e:
                print(f"Warning: Could not save mission to file: {e}")
    
    def load_mission(self, mission_file: str) -> Dict[str, Any]:
        """
        Load a mission from file
        """
        try:
            with open(mission_file, 'r') as f:
                mission = json.load(f)
            
            self.current_mission = mission
            self.mission_file = mission_file
            
            return {
                "success": True,
                "mission": mission,
                "message": f"Mission '{mission['id']}' loaded successfully"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }