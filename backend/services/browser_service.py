import asyncio
import uuid
from datetime import datetime
from typing import Dict, Any, Optional
from browser_use import Agent, BrowserSession
from browser_use.llm import ChatGoogle
from config import settings

class BrowserAutomationService:
    def __init__(self):
        self.active_tasks: Dict[str, Dict] = {}
        self.llm = ChatGoogle(
            model='gemini-2.5-flash',
            api_key=settings.GOOGLE_API_KEY
        )
    
    async def execute_automation_task(
        self, 
        task: str, 
        task_id: Optional[str] = None,
        include_screenshot: bool = True
    ) -> Dict[str, Any]:
        """Execute a browser automation task"""
        
        if not task_id:
            task_id = str(uuid.uuid4())
        
        # Update task status
        self.active_tasks[task_id] = {
            "status": "running",
            "progress": 0,
            "current_step": "Initializing browser",
            "started_at": datetime.now()
        }
        
        try:
            # Create browser session
            browser_session = BrowserSession(
                headless=settings.BROWSER_HEADLESS,
                viewport={'width': 1280, 'height': 720}
            )
            
            # Update progress
            self.active_tasks[task_id].update({
                "progress": 20,
                "current_step": "Starting automation task"
            })
            
            # Create agent
            agent = Agent(
                task=task,
                llm=self.llm,
                browser_session=browser_session,
                use_vision=True
            )
            
            # Update progress
            self.active_tasks[task_id].update({
                "progress": 40,
                "current_step": "Executing automation steps"
            })
            
            # Execute the task
            history = await agent.run(max_steps=20)
            
            # Update progress
            self.active_tasks[task_id].update({
                "progress": 80,
                "current_step": "Processing results"
            })
            
            # Collect results
            result = {
                "final_result": history.final_result(),
                "urls_visited": history.urls(),
                "actions_taken": len(history.model_actions()),
                "screenshots": []
            }
            
            # Add screenshots if requested
            if include_screenshot:
                screenshot_paths = history.screenshot_paths()
                result["screenshots"] = screenshot_paths
            
            # Update final status
            self.active_tasks[task_id].update({
                "status": "completed",
                "progress": 100,
                "current_step": "Task completed successfully",
                "completed_at": datetime.now(),
                "execution_time": (datetime.now() - self.active_tasks[task_id]["started_at"]).total_seconds()
            })
            
            return result
            
        except Exception as e:
            # Update error status
            self.active_tasks[task_id].update({
                "status": "failed",
                "error": str(e),
                "current_step": f"Task failed: {str(e)}",
                "completed_at": datetime.now()
            })
            
            raise Exception(f"Automation task failed: {str(e)}")
    
    def get_task_status(self, task_id: str) -> Optional[Dict]:
        """Get the status of a running task"""
        return self.active_tasks.get(task_id)
    
    def list_active_tasks(self) -> Dict[str, Dict]:
        """Get all active tasks"""
        return self.active_tasks

browser_service = BrowserAutomationService()
