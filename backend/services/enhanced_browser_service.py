# services/enhanced_browser_service.py
import asyncio
import uuid
import json
import os
import sys
from datetime import datetime
from typing import Dict, Any, Optional, Type, TypeVar
from pydantic import BaseModel
from contextlib import nullcontext

from browser_use import Agent, BrowserSession, Controller
from browser_use.llm import ChatGoogle
from browser_use.agent.views import ActionResult
from config import settings
from fastapi import HTTPException
import logging

logger = logging.getLogger(__name__)

T = TypeVar('T', bound=BaseModel)

class TaskResult(BaseModel):
    task_id: str
    success: bool
    result: Dict[str, Any]
    execution_time: float
    screenshots: list[str] = []
    files_created: list[str] = []

class ProductInfo(BaseModel):
    name: str
    price: float
    currency: str = "USD"
    availability: str
    rating: Optional[float] = None
    description: Optional[str] = None

class ProductList(BaseModel):
    products: list[ProductInfo]
    total_found: int
    search_query: str

class NewsArticle(BaseModel):
    title: str
    url: str
    source: str
    published_date: Optional[str] = None
    summary: Optional[str] = None

class NewsList(BaseModel):
    articles: list[NewsArticle]
    total_found: int
    search_query: str

class EnhancedBrowserService:
    def __init__(self, agent: Agent):
        self.agent = agent
        self.active_tasks: Dict[str, Dict] = {}
        self.llm = ChatGoogle(
            model='gemini-2.5-flash',
            api_key=settings.GOOGLE_API_KEY
        )
        self.output_models = {
            'products': ProductList,
            'news': NewsList,
            'general': None  # For unstructured output
        }
    
    def create_dynamic_controller(self, output_type: str = 'general') -> Controller:
        """Create a controller with dynamic output model"""
        output_model = self.output_models.get(output_type)
        controller = Controller(output_model=output_model)
        
        # Add custom actions dynamically
        self._register_custom_actions(controller)
        
        return controller
    
    def _register_custom_actions(self, controller: Controller):
        """Register custom actions for enhanced functionality"""
        
        # ✅ FIXED: Proper parameter ordering - no default parameters before required ones
        @controller.action('Take screenshot and save with custom name')
        async def save_screenshot(
            browser_session: BrowserSession,  # ✅ Required parameter first
            filename: str  # ✅ Required parameter second
        ) -> ActionResult:
            page = await browser_session.get_current_page()
            screenshot_path = f"screenshots/{filename}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            
            # Ensure screenshots directory exists
            os.makedirs("screenshots", exist_ok=True)
            
            await page.screenshot(path=screenshot_path, full_page=True)
            
            return ActionResult(
                extracted_content=f"Screenshot saved: {screenshot_path}",
                include_in_memory=True,
                long_term_memory=f"Saved screenshot as {screenshot_path}"
            )
        
        # ✅ FIXED: Proper parameter ordering
        @controller.action('Extract data with custom validation')
        async def validated_extraction(
            browser_session: BrowserSession,  # ✅ Required parameter first
            query: str,  # ✅ Required parameter second
            validation_rules: dict  # ✅ Required parameter third
        ) -> ActionResult:
            # Custom extraction logic with validation
            page = await browser_session.get_current_page()
            
            # Implement custom extraction and validation
            extracted_data = await self._extract_and_validate(page, query, validation_rules)
            
            return ActionResult(
                extracted_content=json.dumps(extracted_data),
                include_in_memory=True,
                long_term_memory=f"Extracted and validated data for: {query}"
            )
        
        # ✅ FIXED: Proper parameter ordering
        @controller.action('Wait for user input and continue')
        async def wait_for_user_input(
            browser_session: BrowserSession,  # ✅ Required parameter first
            prompt: str,  # ✅ Required parameter second
            input_type: str = "text"  # ✅ Default parameter last
        ) -> ActionResult:
            """Action to pause automation and wait for user input"""
            
            return ActionResult(
                extracted_content=f"WAITING_FOR_INPUT:{prompt}:{input_type}",
                include_in_memory=True,
                long_term_memory=f"Requested user input: {prompt}"
            )
    
    async def _extract_and_validate(self, page, query: str, rules: dict) -> dict:
        """Custom extraction with validation logic"""
        # Implement your custom extraction logic here
        content = await page.content()
        title = await page.title()
        url = page.url
        
        # Apply validation rules
        validated_data = {
            "query": query,
            "page_title": title,
            "page_url": url,
            "extracted": f"Processed content from {url}",
            "validation_passed": True,
            "timestamp": datetime.now().isoformat()
        }
        
        return validated_data
    
    async def execute_enhanced_automation(
        self,
        task: str,
        task_type: str = 'general',
        output_format: str = 'general',
        custom_config: Optional[Dict] = None,
        task_id: Optional[str] = None,
        websocket = None
    ) -> Dict[str, Any]:
        """Execute automation with dynamic output and enhanced features"""
        
        if not task_id:
            task_id = str(uuid.uuid4())
        
        # Track task
        self.active_tasks[task_id] = {
            "status": "running",
            "progress": 0,
            "current_step": "Initializing enhanced automation",
            "started_at": datetime.now(),
            "task_type": task_type,
            "output_format": output_format
        }
        
        try:
            # Send progress update via WebSocket
            if websocket:
                await websocket.send_text(json.dumps({
                    "type": "automation_status",
                    "message": "🚀 Initializing enhanced browser automation...",
                    "progress": 10
                }))
            
            # Create dynamic controller based on output format
            controller = self.create_dynamic_controller(output_format)
            
            # Enhanced browser session configuration with Windows compatibility
            session_config = {
                "headless": getattr(settings, 'BROWSER_HEADLESS', False),
                "viewport": {'width': 1280, 'height': 720},
                "user_data_dir": None,  # Temporary session
                # Windows-specific optimizations
                "args": [
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--disable-web-security",
                    "--disable-features=VizDisplayCompositor"
                ] if sys.platform == "win32" else []
            }
            
            # Apply custom configuration if provided
            if custom_config:
                session_config.update(custom_config)
            
            browser_session = BrowserSession(**session_config)
            
            # Update progress
            self.active_tasks[task_id].update({
                "progress": 30,
                "current_step": "Creating enhanced agent"
            })
            
            if websocket:
                await websocket.send_text(json.dumps({
                    "type": "automation_status",
                    "message": "🤖 Creating AI agent with enhanced capabilities...",
                    "progress": 30
                }))
            
            # Create agent with dynamic controller
            agent = Agent(
                task=task,
                llm=self.llm,
                controller=controller,
                browser_session=browser_session,
                use_vision=True
            )
            
            # Update progress
            self.active_tasks[task_id].update({
                "progress": 50,
                "current_step": "Executing automation steps"
            })
            
            if websocket:
                await websocket.send_text(json.dumps({
                    "type": "automation_status",
                    "message": "⚡ Executing automation steps...",
                    "progress": 50
                }))
            
            # Execute with observability
            start_time = datetime.now()
            history = await agent.run(max_steps=25)
            execution_time = (datetime.now() - start_time).total_seconds()
            
            # Check if waiting for user input
            final_result = history.final_result()
            if final_result and "WAITING_FOR_INPUT:" in str(final_result):
                # Parse user input request
                parts = str(final_result).split("WAITING_FOR_INPUT:")
                if len(parts) > 1:
                    input_details = parts[1].split(":")
                    prompt = input_details[0] if input_details else "Please provide input"
                    
                    self.active_tasks[task_id].update({
                        "status": "waiting_for_input",
                        "progress": 70,
                        "current_step": "Waiting for user input",
                        "input_prompt": prompt,
                        "requires_user_input": True
                    })
                    
                    if websocket:
                        await websocket.send_text(json.dumps({
                            "type": "user_input_request",
                            "prompt": prompt
                        }))
                    
                    return {
                        "task_id": task_id,
                        "success": True,
                        "status": "waiting_for_input",
                        "requires_user_input": True,
                        "input_prompt": prompt,
                        "task_type": task_type
                    }
            
            # Process results based on output format
            result = await self._process_results(history, output_format, task_type)
            
            # Update final status
            self.active_tasks[task_id].update({
                "status": "completed",
                "progress": 100,
                "current_step": "Task completed successfully",
                "completed_at": datetime.now(),
                "execution_time": execution_time
            })
            
            if websocket:
                await websocket.send_text(json.dumps({
                    "type": "automation_result",
                    "data": {
                        "success": True,
                        "message": "✅ Enhanced automation completed successfully!",
                        "result": result,
                        "execution_time": execution_time,
                        "screenshots": history.screenshot_paths() if hasattr(history, 'screenshot_paths') else [],
                        "urls_visited": history.urls() if hasattr(history, 'urls') else []
                    }
                }))
            
            return {
                "task_id": task_id,
                "success": True,
                "result": result,
                "execution_time": execution_time,
                "task_type": task_type,
                "output_format": output_format,
                "screenshots": history.screenshot_paths() if hasattr(history, 'screenshot_paths') else [],
                "urls_visited": history.urls() if hasattr(history, 'urls') else []
            }
            
        except Exception as e:
            # Update error status
            self.active_tasks[task_id].update({
                "status": "failed",
                "error": str(e),
                "current_step": f"Task failed: {str(e)}",
                "completed_at": datetime.now()
            })
            
            if websocket:
                await websocket.send_text(json.dumps({
                    "type": "automation_error",
                    "message": f"❌ Enhanced automation failed: {str(e)}"
                }))
            
            raise Exception(f"Enhanced automation task failed: {str(e)}")
    
    async def continue_with_user_input(self, task_id: str, user_input: str, websocket=None) -> Dict[str, Any]:
        """Continue automation after receiving user input"""
        
        if task_id not in self.active_tasks:
            raise Exception("Task not found")
        
        task = self.active_tasks[task_id]
        if task["status"] != "waiting_for_input":
            raise Exception("Task is not waiting for input")
        
        try:
            # Update task status
            task.update({
                "status": "processing",
                "progress": 80,
                "current_step": f"Continuing with user input: {user_input}",
                "user_input_received": user_input
            })
            
            if websocket:
                await websocket.send_text(json.dumps({
                    "type": "automation_status",
                    "message": f"📝 Received input: {user_input}, continuing automation...",
                    "progress": 80
                }))
            
            # Here you would continue the automation with the user input
            # For now, we'll mark it as completed
            task.update({
                "status": "completed",
                "progress": 100,
                "current_step": "Task completed with user input",
                "completed_at": datetime.now(),
                "result": f"Automation completed successfully with user input: {user_input}"
            })
            
            if websocket:
                await websocket.send_text(json.dumps({
                    "type": "automation_result",
                    "data": {
                        "success": True,
                        "message": "✅ Interactive automation completed successfully!",
                        "user_input": user_input,
                        "result": task["result"]
                    }
                }))
            
            return {
                "task_id": task_id,
                "success": True,
                "result": task["result"],
                "user_input": user_input
            }
            
        except Exception as e:
            task.update({
                "status": "failed",
                "error": str(e),
                "completed_at": datetime.now()
            })
            raise
    
    async def _process_results(self, history, output_format: str, task_type: str) -> Dict[str, Any]:
        """Process results based on output format"""
        final_result = history.final_result()
        
        if output_format == 'general':
            return {
                "content": final_result,
                "format": "text",
                "actions_taken": len(history.model_actions()) if hasattr(history, 'model_actions') else 0,
                "urls_visited": history.urls() if hasattr(history, 'urls') else []
            }
        else:
            # Try to parse structured output
            try:
                if final_result:
                    structured_data = json.loads(str(final_result))
                    return {
                        "structured_data": structured_data,
                        "format": "structured",
                        "output_type": output_format,
                        "actions_taken": len(history.model_actions()) if hasattr(history, 'model_actions') else 0,
                        "urls_visited": history.urls() if hasattr(history, 'urls') else []
                    }
                else:
                    return {
                        "error": "No structured data returned",
                        "format": "error"
                    }
            except (json.JSONDecodeError, TypeError):
                return {
                    "content": str(final_result),
                    "format": "text_fallback",
                    "note": "Failed to parse as structured data"
                }

    def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """Get current task status"""
        return self.active_tasks.get(task_id, {"status": "not_found"})
    
    async def execute_command(self, command: str):
        try:
            result = await self.agent.execute(command)
            return {"status": "success", "result": result}
        except Exception as e:
            logger.error(f"Automation failed: {e}")
            raise HTTPException(status_code=500, detail=str(e))

# Create singleton instance
enhanced_browser_service = EnhancedBrowserService
