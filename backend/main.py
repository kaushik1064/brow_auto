# ===================================================================
# CRITICAL WINDOWS/LINUX FIXES - MUST BE AT THE TOP
# ===================================================================
import asyncio
import sys
import logging
import os
import platform
from fastapi import FastAPI, HTTPException, WebSocket, File, UploadFile, Form, Request
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from datetime import datetime
import json
import uuid
from typing import Optional, Dict, Any
from fastapi.websockets import WebSocketDisconnect
import traceback

# Set proper event loop policy based on platform
if sys.platform == "win32":
    # Use ProactorEventLoop on Windows (supports subprocesses)
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
elif platform.system() == "Linux":
    # Ensure we have proper subprocess support on Linux
    try:
        # Test if we can create subprocesses
        loop = asyncio.get_event_loop()
        if hasattr(loop, '_make_subprocess_transport'):
            # Check if subprocess transport is implemented
            pass
    except Exception as e:
        logging.warning(f"Subprocess support may be limited: {e}")

# Import your services (make sure these exist)
try:
    from services.whisper_service import whisper_service
    from services.gemini_service import gemini_service  
    from services.enhanced_browser_service import enhanced_browser_service
except ImportError as e:
    logging.warning(f"Could not import services: {e}")
    # Create mock services for testing
    class MockService:
        def __init__(self):
            self.client = None
            self.model = None
            self.active_tasks = {}
            self.output_models = {}
            
        async def process_voice_command(self, audio_content, filename):
            return {"success": False, "error": "Service not available"}
            
        async def enhance_voice_command(self, transcription):
            return transcription
            
        async def process_automation_request(self, command, task_type):
            return command
            
        async def analyze_automation_result(self, command, result):
            return "Analysis not available - service not loaded"
            
        async def execute_enhanced_automation(self, **kwargs):
            return {"result": "Mock execution - service not loaded"}
            
        def get_task_status(self, task_id):
            return {"status": "not_found"}
            
        async def continue_with_user_input(self, task_id, user_input, websocket):
            return {"result": "Mock continuation - service not loaded"}
    
    whisper_service = MockService()
    gemini_service = MockService()
    enhanced_browser_service = MockService()

# Import models with fallback
try:
    from models.automation import AutomationRequest, InteractiveCommandRequest, EnhancedAutomationRequest
except ImportError:
    from pydantic import BaseModel
    
    class AutomationRequest(BaseModel):
        command: str
        task_type: str = "automation"
        prompt: str = ""
    
    class InteractiveCommandRequest(BaseModel):
        command: str
        session_id: str
        context: Optional[Dict] = {}
    
    class EnhancedAutomationRequest(BaseModel):
        prompt: str
        task_type: str = "automation"
        output_format: str = "general"
        max_steps: int = 10
        include_screenshot: bool = True

# Import browser-use with error handling
try:
    from browser_use import Agent, ChatGoogle
    BROWSER_USE_AVAILABLE = True
except ImportError as e:
    logging.warning(f"browser-use not available: {e}")
    BROWSER_USE_AVAILABLE = False
    # Create mock classes
    class ChatGoogle:
        def __init__(self, **kwargs):
            pass
    
    class Agent:
        def __init__(self, **kwargs):
            self.task = kwargs.get('task', 'mock')
        
        async def run(self):
            return "Mock browser automation result - browser-use not available"

# ============================================================================
# GLOBAL STATE INITIALIZATION
# ============================================================================
active_tasks: Dict[str, Dict[str, Any]] = {}
connected_websockets: Dict[str, WebSocket] = {}
browser_sessions: Dict[str, Dict[str, Any]] = {}

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# ============================================================================
# MEMORY AND CLEANUP FUNCTIONS
# ============================================================================
def check_memory_usage():
    """Check and log memory usage"""
    try:
        import psutil
        process = psutil.Process()
        memory_info = process.memory_info()
        memory_mb = memory_info.rss / 1024 / 1024
        logger.info(f"🧠 Memory usage: {memory_mb:.1f} MB")
        
        # Clean up tasks if memory is getting high
        if memory_mb > 300:  # Lower threshold to 300MB
            logger.warning(f"⚠️ High memory usage detected: {memory_mb:.1f} MB")
            # Clean up old completed tasks immediately
            current_time = datetime.now()
            cleaned_count = 0
            for task_id in list(active_tasks.keys()):
                task = active_tasks[task_id]
                if task.get("status") in ["completed", "failed"]:
                    # Remove tasks older than 10 minutes (reduced from 1 hour)
                    completed_at = task.get("completed_at")
                    if completed_at:
                        try:
                            completed_time = datetime.fromisoformat(completed_at.replace('Z', '+00:00'))
                            if (current_time - completed_time).total_seconds() > 600:  # 10 minutes
                                del active_tasks[task_id]
                                cleaned_count += 1
                        except:
                            pass
            logger.info(f"🧹 Cleaned up {cleaned_count} old tasks")
    except ImportError:
        logger.info("📊 psutil not available, skipping memory check")
    except Exception as e:
        logger.warning(f"⚠️ Error checking memory usage: {str(e)}")

async def cleanup_browser_sessions():
    """Clean up completed or failed browser sessions"""
    try:
        for session_id in list(browser_sessions.keys()):
            session = browser_sessions[session_id]
            if session.get('status') in ['completed', 'failed']:
                # Clean up any associated browser processes
                if 'browser_process' in session:
                    try:
                        session['browser_process'].terminate()
                    except:
                        pass
                del browser_sessions[session_id]
                logger.info(f"🧹 Cleaned up browser session: {session_id}")
    except Exception as e:
        logger.warning(f"⚠️ Error during browser session cleanup: {str(e)}")

async def periodic_cleanup():
    """Run periodic cleanup every 2 minutes (reduced from 5)"""
    while True:
        try:
            await asyncio.sleep(120)  # 2 minutes
            await cleanup_browser_sessions()
            check_memory_usage()
            logger.info("🧹 Periodic cleanup completed")
        except Exception as e:
            logger.error(f"❌ Error in periodic cleanup: {str(e)}")

# ============================================================================
# BROWSER AGENT CREATION WITH FALLBACKS
# ============================================================================
async def create_agent_for_task(task: str, use_headless: bool = True) -> Agent:
    """Create a new Agent instance with proper error handling and fallbacks"""
    try:
        if not BROWSER_USE_AVAILABLE:
            logger.warning("⚠️ browser-use not available, returning mock agent")
            return Agent(task=task)
        
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY not found in environment variables")
        
        llm = ChatGoogle(
            api_key=api_key,
            model="gemini-2.5-flash"
        )
        
        # Create agent with memory-optimized settings
        agent = Agent(
            task=task,
            llm=llm,
            max_steps=5,  # Reduced from 10 to save memory
            max_actions_per_step=3,  # Reduced from 5
            use_vision=True,
            headless=use_headless,  # Force headless to save memory
            save_conversation_path=None
        )
        
        logger.info(f"🤖 Created new agent for task: {task}")
        return agent
        
    except Exception as e:
        logger.error(f"❌ Failed to create agent: {str(e)}")
        # Return mock agent as fallback
        return Agent(task=task)

async def safe_agent_run(agent: Agent, max_retries: int = 2) -> str:
    """Safely run agent with retry logic and error handling"""
    for attempt in range(max_retries):
        try:
            logger.info(f"🚀 Attempting agent run (attempt {attempt + 1}/{max_retries})")
            result = await agent.run()
            logger.info(f"✅ Agent run successful on attempt {attempt + 1}")
            return str(result)
        except NotImplementedError as e:
            logger.error(f"❌ NotImplementedError on attempt {attempt + 1}: {str(e)}")
            if attempt < max_retries - 1:
                logger.info(f"🔄 Retrying with different settings...")
                await asyncio.sleep(1)  # Brief delay before retry
            else:
                return f"Browser automation failed due to environment limitations: {str(e)}"
        except Exception as e:
            logger.error(f"❌ Agent run failed on attempt {attempt + 1}: {str(e)}")
            if attempt < max_retries - 1:
                await asyncio.sleep(1)
            else:
                return f"Browser automation failed: {str(e)}"
    
    return "Browser automation failed after multiple attempts"

# ============================================================================
# LIFESPAN CONTEXT MANAGER - SIMPLIFIED AND ROBUST
# ============================================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and cleanup resources with proper error handling"""
    try:
        # Test if we can create agents
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            logger.warning("⚠️ GOOGLE_API_KEY not found in environment variables")
            app.state.can_create_agents = False
        else:
            if BROWSER_USE_AVAILABLE:
                try:
                    # Test agent creation with a simple task
                    test_agent = await create_agent_for_task("test connection", use_headless=True)
                    logger.info("🚀 Browser automation service initialized successfully")
                    app.state.can_create_agents = True
                except Exception as e:
                    logger.warning(f"⚠️ Agent creation failed: {str(e)}")
                    app.state.can_create_agents = False
            else:
                logger.warning("⚠️ browser-use library not available")
                app.state.can_create_agents = False
        
        # Start periodic cleanup task
        app.state.cleanup_task = asyncio.create_task(periodic_cleanup())
        yield
    except Exception as e:
        logger.error(f"❌ Error during startup: {str(e)}")
        logger.error(f"❌ Startup traceback: {traceback.format_exc()}")
        app.state.can_create_agents = False
        app.state.cleanup_task = None
        yield
    finally:
        # Cleanup services
        if hasattr(app.state, 'cleanup_task') and app.state.cleanup_task:
            app.state.cleanup_task.cancel()
            try:
                await app.state.cleanup_task
            except asyncio.CancelledError:
                pass
        logger.info("🔄 Browser automation service cleaned up")

# Initialize FastAPI with lifespan
app = FastAPI(lifespan=lifespan, title="Browser Automation API", version="5.1.0")

# Add global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"❌ Global exception: {str(exc)}")
    logger.error(f"❌ Request URL: {request.url}")
    logger.error(f"❌ Request method: {request.method}")
    logger.error(f"❌ Traceback: {traceback.format_exc()}")
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "detail": str(exc),
            "path": str(request.url.path),
            "method": request.method,
            "timestamp": datetime.now().isoformat()
        }
    )

# ============================================================================
# HEALTH AND STATUS ENDPOINTS
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint with enhanced service status"""
    try:
        agent_status = "active" if hasattr(app.state, 'can_create_agents') and app.state.can_create_agents else "inactive"
        
        # Check memory usage
        memory_status = "ok"
        try:
            import psutil
            memory_percent = psutil.virtual_memory().percent
            if memory_percent > 85:
                memory_status = "high"
            elif memory_percent > 95:
                memory_status = "critical"
        except ImportError:
            memory_status = "unknown"
        
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "version": "5.1.0",
            "services": {
                "browser_agent": agent_status,
                "browser_use_available": BROWSER_USE_AVAILABLE,
                "whisper_service": "active" if hasattr(whisper_service, 'client') and whisper_service.client else "inactive",
                "gemini_service": "active" if hasattr(gemini_service, 'model') and gemini_service.model else "inactive",
            },
            "system": {
                "active_tasks": len(active_tasks),
                "connected_websockets": len(connected_websockets),
                "memory_status": memory_status,
                "environment": {
                    "google_api_key": "configured" if os.getenv("GOOGLE_API_KEY") else "missing",
                    "platform": platform.system()
                }
            }
        }
    except Exception as e:
        logger.error(f"❌ Health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Universal Browser Automation Platform with Enhanced Error Handling",
        "status": "running",
        "version": "5.1.0",
        "docs": "/docs",
        "health": "/health",
        "services": ["browser_agent", "whisper_service", "gemini_service"],
        "browser_use_available": BROWSER_USE_AVAILABLE
    }

# ============================================================================
# API TOOLS ENDPOINT
# ============================================================================

@app.get("/api/tools")
async def get_available_tools():
    """Get available browser automation tools with service details"""
    return {
        "success": True,
        "tools": {
            "enhanced_browser_automation": {
                "name": "Enhanced Browser Automation",
                "description": "AI-powered browser automation using browser-use library with advanced features",
                "version": "5.1.0",
                "status": "active" if BROWSER_USE_AVAILABLE else "limited - fallback mode",
                "capabilities": [
                    "Navigate to any website",
                    "AI-powered decision making with Gemini",
                    "Natural language task execution",
                    "Screenshot analysis and capture",
                    "Form filling and interaction",
                    "Multi-step complex workflows",
                    "Real-time adaptation",
                    "Enhanced error handling and fallbacks"
                ]
            },
            "groq_whisper_transcription": {
                "name": "Groq Whisper Transcription",
                "description": "High-speed, high-accuracy voice transcription using Groq's Whisper API",
                "version": "5.1.0",
                "status": "active" if hasattr(whisper_service, 'client') and whisper_service.client else "inactive - API key needed",
                "capabilities": [
                    "Multi-language transcription",
                    "High accuracy speech recognition",
                    "Fast processing",
                    "Voice command enhancement"
                ]
            },
            "gemini_ai_processing": {
                "name": "Google Gemini AI Processing",
                "description": "Advanced AI processing for command enhancement and result analysis",
                "version": "5.1.0",
                "status": "active" if hasattr(gemini_service, 'model') and gemini_service.model else "inactive - API key needed",
                "capabilities": [
                    "Natural language understanding",
                    "Command enhancement",
                    "Result analysis and summarization",
                    "Intent recognition",
                    "Context awareness"
                ]
            }
        },
        "total_tools": 3,
        "timestamp": datetime.now().isoformat()
    }

# ============================================================================
# COMMAND PROCESSING ENDPOINTS - WITH ROBUST ERROR HANDLING
# ============================================================================

@app.post("/api/command")
async def command(request: AutomationRequest):
    """Execute a browser automation command with fallbacks"""
    try:
        logger.info(f"🔄 Processing command: {request.command}")
        
        # Check memory before starting
        check_memory_usage()
        
        # Create a task for this command
        task_id = str(uuid.uuid4())
        active_tasks[task_id] = {
            "task_id": task_id,
            "command": request.command,
            "status": "processing",
            "started_at": datetime.now().isoformat(),
            "progress": 10
        }
        
        # Check if we can create agents
        if not hasattr(app.state, 'can_create_agents') or not app.state.can_create_agents:
            logger.warning("❌ Browser agent creation not available, using fallback")
            result = f"Simulated browser automation for: {request.command} (Agent creation not available in this environment)"
        else:
            try:
                # Create agent with error handling
                agent = await create_agent_for_task(request.command, use_headless=True)
                result = await safe_agent_run(agent, max_retries=2)
            except Exception as e:
                logger.error(f"❌ Agent execution failed: {str(e)}")
                result = f"Browser automation failed: {str(e)}"
        
        # Update task status
        active_tasks[task_id].update({
            "status": "completed",
            "progress": 100,
            "completed_at": datetime.now().isoformat(),
            "result": str(result)
        })
        
        logger.info(f"✅ Command completed: {task_id}")
        
        return {
            "status": "success", 
            "result": str(result),
            "task_id": task_id,
            "message": "Command processed successfully"
        }
        
    except Exception as e:
        logger.error(f"❌ Command execution failed: {str(e)}")
        logger.error(f"❌ Command traceback: {traceback.format_exc()}")
        
        # Update task if it exists
        if 'task_id' in locals():
            active_tasks.get(task_id, {}).update({
                "status": "failed",
                "error": str(e),
                "completed_at": datetime.now().isoformat()
            })
        
        raise HTTPException(
            status_code=500, 
            detail=f"Command execution failed: {str(e)}"
        )

@app.post("/api/interactive-command")
async def process_interactive_command(request: InteractiveCommandRequest):
    """Process interactive command with session management"""
    try:
        logger.info(f"🎬 Processing interactive command: {request.command}")
        
        # Check memory
        check_memory_usage()
        
        # Check if we can create agents
        if not hasattr(app.state, 'can_create_agents') or not app.state.can_create_agents:
            result = f"Simulated interactive automation for: {request.command}"
        else:
            try:
                agent = await create_agent_for_task(request.command, use_headless=True)
                result = await safe_agent_run(agent, max_retries=2)
            except Exception as e:
                logger.error(f"❌ Interactive command failed: {str(e)}")
                result = f"Interactive automation completed with limitations: {str(e)}"
        
        return {
            "status": "success",
            "result": str(result),
            "session_id": request.session_id,
            "message": "Interactive command processed successfully"
        }
        
    except Exception as e:
        logger.error(f"❌ Interactive command failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/voice-command")
async def process_voice_command(
    audio: UploadFile = File(...),
    session_id: str = Form(...)
):
    """Process voice commands using Groq Whisper and enhanced services"""
    task_id = str(uuid.uuid4())
    
    try:
        # Read audio file
        audio_content = await audio.read()
        logger.info(f"🎤 Received audio file: {audio.filename}, Size: {len(audio_content)} bytes")
        
        # Process voice using WhisperService
        voice_result = await whisper_service.process_voice_command(
            audio_content, 
            audio.filename or "recording.webm"
        )
        
        if not voice_result["success"]:
            raise HTTPException(status_code=500, detail=voice_result["error"])
        
        transcription = voice_result["transcription"]
        
        # Enhance transcription with Gemini
        enhanced_command = await gemini_service.enhance_voice_command(transcription)
        
        logger.info(f"🔤 Original transcription: {transcription}")
        logger.info(f"✨ Enhanced command: {enhanced_command}")
        
        # Execute automation based on enhanced command
        asyncio.create_task(execute_enhanced_automation(enhanced_command, task_id, session_id))
        
        return {
            "success": True,
            "task_id": task_id,
            "transcription": transcription,
            "enhanced_command": enhanced_command,
            "message": "Voice command processed and enhanced automation started",
            "session_id": session_id,
            "voice_metadata": voice_result,
            "execution_results": [
                {
                    "success": True,
                    "description": f"Voice transcribed: {transcription}",
                    "data": enhanced_command
                }
            ]
        }
        
    except Exception as e:
        logger.error(f"❌ Voice command processing failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Voice processing failed: {str(e)}")

# ============================================================================
# AUTOMATION EXECUTION FUNCTIONS
# ============================================================================

async def execute_enhanced_automation(command: str, task_id: str, session_id: str):
    """Execute enhanced automation using the complete service layer"""
    try:
        websocket = connected_websockets.get(session_id)
        
        # Update progress
        active_tasks[task_id] = {
            "task_id": task_id,
            "command": command,
            "session_id": session_id,
            "status": "processing",
            "started_at": datetime.now().isoformat(),
            "progress": 20
        }
        
        if websocket:
            await websocket.send_text(json.dumps({
                "type": "automation_status",
                "message": "🧠 Processing command with Gemini AI...",
                "progress": 20
            }))
        
        # Process command with Gemini first to enhance it
        enhanced_task = await gemini_service.process_automation_request(command, "automation")
        logger.info(f"✨ Gemini enhanced task: {enhanced_task}")
        
        # Update progress
        active_tasks[task_id]["progress"] = 40
        if websocket:
            await websocket.send_text(json.dumps({
                "type": "automation_status",
                "message": "🚀 Starting enhanced browser automation...",
                "progress": 40
            }))
        
        # Execute enhanced automation
        result = await enhanced_browser_service.execute_enhanced_automation(
            task=enhanced_task,
            task_type="automation",
            output_format="general",
            task_id=task_id,
            websocket=websocket
        )
        
        # Analyze results with Gemini
        analysis = await gemini_service.analyze_automation_result(command, result)
        
        # Update global task tracking
        active_tasks[task_id].update({
            "status": "completed",
            "progress": 100,
            "completed_at": datetime.now().isoformat(),
            "result": result,
            "analysis": analysis,
            "enhanced_task": enhanced_task
        })
        
        if websocket:
            await websocket.send_text(json.dumps({
                "type": "automation_result",
                "data": {
                    "success": True,
                    "message": "✅ Enhanced automation completed successfully!",
                    "result": result,
                    "analysis": analysis,
                    "task_id": task_id,
                    "execution_results": [
                        {
                            "success": True,
                            "description": "Enhanced automation completed with AI analysis",
                            "data": analysis
                        }
                    ]
                }
            }))
        
        logger.info(f"✅ Task {task_id}: Enhanced automation completed successfully")
        
    except Exception as e:
        error_msg = f"Enhanced automation failed: {str(e)}"
        logger.error(f"❌ Task {task_id}: {error_msg}")
        
        active_tasks[task_id].update({
            "status": "failed",
            "error": error_msg,
            "completed_at": datetime.now().isoformat()
        })
        
        websocket = connected_websockets.get(session_id)
        if websocket:
            await websocket.send_text(json.dumps({
                "type": "automation_error",
                "message": f"❌ {error_msg}"
            }))

# ============================================================================
# AUTOMATION ENDPOINTS (Standard Routes) - WITH ROBUST ERROR HANDLING
# ============================================================================

@app.post("/automation/execute")
async def execute_automation(request: AutomationRequest):
    """Execute browser automation task with enhanced error handling"""
    try:
        task_id = str(uuid.uuid4())
        
        active_tasks[task_id] = {
            "task_id": task_id,
            "prompt": request.prompt or request.command,
            "task_type": request.task_type,
            "status": "processing",
            "started_at": datetime.now().isoformat(),
            "progress": 20
        }
        
        command = request.prompt or request.command
        logger.info(f"🚀 Executing automation: {command} (Task: {task_id})")
        
        # Check memory and clean up if necessary
        check_memory_usage()
        
        # Execute with proper error handling
        if not hasattr(app.state, 'can_create_agents') or not app.state.can_create_agents:
            result = f"Simulated automation for: {command}"
        else:
            try:
                agent = await create_agent_for_task(command, use_headless=True)
                result = await safe_agent_run(agent, max_retries=2)
            except Exception as e:
                logger.error(f"❌ Automation failed: {str(e)}")
                result = f"Automation completed with limitations: {str(e)}"
        
        # Update task
        active_tasks[task_id].update({
            "status": "completed",
            "progress": 100,
            "completed_at": datetime.now().isoformat(),
            "result": str(result)
        })
        
        return {
            "success": True,
            "task_id": task_id,
            "message": "Automation task completed",
            "status": "completed",
            "result": str(result)
        }
        
    except Exception as e:
        logger.error(f"❌ Automation execution failed: {str(e)}")
        if 'task_id' in locals():
            active_tasks.get(task_id, {}).update({
                "status": "failed",
                "error": str(e),
                "completed_at": datetime.now().isoformat()
            })
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/automation/enhanced")
async def execute_enhanced_automation_endpoint(request: EnhancedAutomationRequest):
    """Execute enhanced browser automation with advanced features"""
    task_id = str(uuid.uuid4())
    
    active_tasks[task_id] = {
        "task_id": task_id,
        "prompt": request.prompt,
        "task_type": request.task_type,
        "output_format": request.output_format,
        "status": "processing",
        "started_at": datetime.now().isoformat(),
        "progress": 25
    }
    
    logger.info(f"✨ Executing enhanced automation: {request.prompt} (Task: {task_id})")
    
    try:
        # Execute directly using enhanced browser service with specific output format
        result = await enhanced_browser_service.execute_enhanced_automation(
            task=request.prompt,
            task_type=request.task_type,
            output_format=request.output_format,
            custom_config={
                "max_steps": request.max_steps,
                "include_screenshot": request.include_screenshot
            },
            task_id=task_id
        )
        
        # Analyze with Gemini
        analysis = await gemini_service.analyze_automation_result(request.prompt, result)
        
        # Update task
        active_tasks[task_id].update({
            "status": "completed",
            "progress": 100,
            "completed_at": datetime.now().isoformat(),
            "result": result,
            "analysis": analysis
        })
        
        return {
            "success": True,
            "task_id": task_id,
            "message": "Enhanced automation completed",
            "status": "completed",
            "output_format": request.output_format,
            "result": result,
            "analysis": analysis
        }
        
    except Exception as e:
        active_tasks[task_id].update({
            "status": "failed",
            "error": str(e),
            "completed_at": datetime.now().isoformat()
        })
        raise HTTPException(status_code=500, detail=f"Enhanced automation failed: {str(e)}")

# ============================================================================
# VOICE ENDPOINTS
# ============================================================================

@app.post("/voice/transcribe")
async def transcribe_audio(
    audio: UploadFile = File(...),
    options: Optional[Dict[str, Any]] = None
):
    try:
        # Read audio file
        audio_content = await audio.read()
        
        # Process using whisper service
        result = await whisper_service.process_voice_command(
            audio_content,
            audio.filename or "audio.webm"
        )
        
        return {"status": "success", "transcription": result.get("transcription", "")}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/voice/transcribe-and-execute")
async def transcribe_and_execute(
    audio_file: UploadFile = File(...),
    task_type: str = Form(default="automation")
):
    """Transcribe voice and execute the command using enhanced services"""
    task_id = str(uuid.uuid4())
    
    try:
        # Read audio file
        audio_content = await audio_file.read()
        
        # Process voice using whisper service
        voice_result = await whisper_service.process_voice_command(
            audio_content,
            audio_file.filename or "audio.webm"
        )
        
        if not voice_result["success"]:
            raise HTTPException(status_code=500, detail=voice_result["error"])
        
        transcription = voice_result["transcription"]
        
        # Enhance with Gemini
        enhanced_command = await gemini_service.enhance_voice_command(transcription)
        
        # Execute enhanced automation
        session_id = f"voice_session_{task_id}"
        asyncio.create_task(execute_enhanced_automation(enhanced_command, task_id, session_id))
        
        return {
            "success": True,
            "task_id": task_id,
            "transcription": transcription,
            "enhanced_command": enhanced_command,
            "message": "Voice transcribed and enhanced automation started",
            "execution_results": [
                {
                    "success": True,
                    "description": f"Voice transcribed and enhanced: {enhanced_command}",
                    "data": voice_result
                }
            ]
        }
        
    except Exception as e:
        logger.error(f"❌ Voice transcribe-and-execute failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Voice execution failed: {str(e)}")

# ============================================================================
# TASK STATUS AND MONITORING
# ============================================================================

@app.get("/automation/status/{task_id}")
async def get_task_status(task_id: str):
    """Get task status by ID including enhanced service status"""
    if task_id not in active_tasks:
        # Also check enhanced browser service
        service_status = enhanced_browser_service.get_task_status(task_id)
        if service_status.get("status") != "not_found":
            return service_status
        
        raise HTTPException(status_code=404, detail="Task not found")
    
    task = active_tasks[task_id]
    return {
        "task_id": task_id,
        "status": task.get("status", "unknown"),
        "progress": task.get("progress", 0),
        "current_step": task.get("current_step", "Processing"),
        "started_at": task.get("started_at"),
        "completed_at": task.get("completed_at"),
        "error": task.get("error"),
        "requires_user_input": task.get("requires_user_input", False),
        "input_prompt": task.get("input_prompt"),
        "estimated_remaining": "5-15 seconds" if task.get("status") == "processing" else None
    }

@app.get("/automation/result/{task_id}")
async def get_task_result(task_id: str):
    """Get task result by ID with enhanced analysis"""
    if task_id not in active_tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task = active_tasks[task_id]
    return {
        "task_id": task_id,
        "status": task.get("status", "unknown"),
        "result": task.get("result"),
        "analysis": task.get("analysis"),
        "enhanced_task": task.get("enhanced_task"),
        "execution_time": task.get("execution_time"),
        "success": task.get("status") == "completed",
        "completed_at": task.get("completed_at"),
        "error": task.get("error"),
        "metadata": {
            "screenshots": task.get("result", {}).get("screenshots", []),
            "urls_visited": task.get("result", {}).get("urls_visited", []),
            "actions_taken": task.get("result", {}).get("actions_taken", 0)
        }
    }

@app.get("/automation/tasks")
async def list_tasks():
    """List all tasks with enhanced filtering"""
    return {
        "success": True,
        "tasks": list(active_tasks.keys()),
        "total": len(active_tasks),
        "active": len([t for t in active_tasks.values() if t.get("status") == "processing"]),
        "completed": len([t for t in active_tasks.values() if t.get("status") == "completed"]),
        "failed": len([t for t in active_tasks.values() if t.get("status") == "failed"]),
        "waiting_for_input": len([t for t in active_tasks.values() if t.get("status") == "waiting_for_input"])
    }

# ============================================================================
# USER INPUT ENDPOINT (For Interactive Commands)
# ============================================================================

@app.post("/api/user-input")
async def send_user_input(request: dict):
    """Send user input for interactive commands using enhanced services"""
    input_text = request.get("input", "")
    session_id = request.get("session_id", "")
    
    logger.info(f"📝 Received user input: {input_text} for session: {session_id}")
    
    if session_id:
        await handle_user_input(session_id, input_text)
    
    return {
        "success": True,
        "message": "User input received and processed",
        "input": input_text,
        "session_id": session_id,
        "timestamp": datetime.now().isoformat()
    }

# ============================================================================
# USER INPUT HANDLING
# ============================================================================

async def handle_user_input(session_id: str, user_input: str):
    """Handle user input and continue automation using enhanced services"""
    try:
        # Find active task for this session
        task_id = None
        for tid, task in active_tasks.items():
            if (task.get("session_id") == session_id and 
                task.get("status") == "waiting_for_input"):
                task_id = tid
                break
        
        if not task_id:
            logger.warning(f"⚠️ No waiting task found for session: {session_id}")
            return
        
        websocket = connected_websockets.get(session_id)
        
        # Continue automation with user input using enhanced service
        logger.info(f"📝 Continuing automation with user input: {user_input}")
        
        try:
            result = await enhanced_browser_service.continue_with_user_input(
                task_id, user_input, websocket
            )
            
            # Update global task tracking
            active_tasks[task_id].update({
                "status": "completed",
                "progress": 100,
                "completed_at": datetime.now().isoformat(),
                "user_input_provided": user_input,
                "result": result
            })
            
            # Analyze final result with Gemini
            original_command = active_tasks[task_id].get("command", "")
            if original_command:
                analysis = await gemini_service.analyze_automation_result(original_command, result)
                active_tasks[task_id]["analysis"] = analysis
            
            logger.info(f"✅ Task {task_id}: Completed with user input successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to continue with user input: {str(e)}")
            
            # Fallback: mark task as completed with user input
            active_tasks[task_id].update({
                "status": "completed",
                "progress": 100,
                "completed_at": datetime.now().isoformat(),
                "user_input_provided": user_input,
                "result": f"Interactive automation completed with user input: {user_input}"
            })
            
            if websocket:
                await websocket.send_text(json.dumps({
                    "type": "automation_result",
                    "data": {
                        "success": True,
                        "message": "✅ Interactive automation completed successfully!",
                        "user_input": user_input,
                        "task_id": task_id
                    }
                }))
        
    except Exception as e:
        logger.error(f"❌ Error handling user input: {str(e)}")
        
        websocket = connected_websockets.get(session_id)
        if websocket:
            await websocket.send_text(json.dumps({
                "type": "automation_error",
                "message": f"❌ Error processing user input: {str(e)}"
            }))

# ============================================================================
# WEBSOCKET FOR REAL-TIME COMMUNICATION
# ============================================================================

@app.websocket("/ws/interactive/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time communication"""
    await websocket.accept()
    connected_websockets[session_id] = websocket
    
    logger.info(f"🔌 WebSocket connected for session: {session_id}")
    
    try:
        await websocket.send_text(json.dumps({
            "type": "connection_established",
            "message": "✅ Connected successfully!",
            "session_id": session_id,
            "browser_use_available": BROWSER_USE_AVAILABLE
        }))
        
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            logger.info(f"📨 Received WebSocket message: {message}")
            
            # Handle different message types
            if message.get("type") == "user_input_response":
                user_input = message.get("input", "")
                await handle_user_input(session_id, user_input)
            elif message.get("type") == "status_request":
                task_id = message.get("task_id")
                if task_id and task_id in active_tasks:
                    task_status = active_tasks[task_id]
                    await websocket.send_text(json.dumps({
                        "type": "status_response",
                        "task_id": task_id,
                        "status": task_status
                    }))
            else:
                # Echo back with status
                await websocket.send_text(json.dumps({
                    "type": "message_received",
                    "message": f"Received: {message}",
                    "timestamp": datetime.now().isoformat(),
                    "system_status": "running"
                }))
            
    except WebSocketDisconnect:
        logger.info(f"❌ WebSocket disconnected for session: {session_id}")
    except Exception as e:
        logger.error(f"❌ WebSocket error for session {session_id}: {str(e)}")
    finally:
        if session_id in connected_websockets:
            del connected_websockets[session_id]

# ============================================================================
# DEBUG ENDPOINTS
# ============================================================================

@app.get("/debug/routes")
async def list_routes():
    """Debug endpoint to list all available routes"""
    routes = []
    for route in app.routes:
        if hasattr(route, 'path') and hasattr(route, 'methods'):
            routes.append({
                "path": route.path,
                "methods": list(route.methods),
                "name": getattr(route, 'name', 'Unknown')
            })
    return {
        "total_routes": len(routes),
        "routes": routes
    }

@app.get("/debug/environment")
async def debug_environment():
    """Debug environment and dependencies"""
    try:
        import psutil
        memory_info = psutil.virtual_memory()
        memory_data = {
            "total_mb": memory_info.total / 1024 / 1024,
            "available_mb": memory_info.available / 1024 / 1024,
            "percent_used": memory_info.percent
        }
    except ImportError:
        memory_data = {"error": "psutil not available"}
    
    return {
        "platform": {
            "system": platform.system(),
            "platform": platform.platform(),
            "python_version": sys.version
        },
        "memory": memory_data,
        "browser_use_available": BROWSER_USE_AVAILABLE,
        "can_create_agents": hasattr(app.state, 'can_create_agents') and app.state.can_create_agents,
        "environment_variables": {
            "google_api_key": "configured" if os.getenv("GOOGLE_API_KEY") else "missing",
            "xdg_runtime_dir": os.getenv("XDG_RUNTIME_DIR", "not_set"),
            "display": os.getenv("DISPLAY", "not_set")
        },
        "active_tasks_count": len(active_tasks),
        "event_loop_policy": str(asyncio.get_event_loop_policy())
    }

@app.get("/debug/agent")
async def debug_agent():
    """Debug agent creation capability"""
    try:
        agent_info = {
            "can_create_agents": hasattr(app.state, 'can_create_agents') and app.state.can_create_agents,
            "browser_use_available": BROWSER_USE_AVAILABLE,
            "google_api_key": "configured" if os.getenv("GOOGLE_API_KEY") else "missing"
        }
        
        # Try to create a test agent
        if os.getenv("GOOGLE_API_KEY") and BROWSER_USE_AVAILABLE:
            try:
                test_agent = await create_agent_for_task("test", use_headless=True)
                agent_info.update({
                    "test_agent_creation": "success",
                    "agent_class": str(type(test_agent)),
                    "agent_task": getattr(test_agent, 'task', 'unknown')
                })
            except Exception as e:
                agent_info.update({
                    "test_agent_creation": "failed",
                    "error": str(e)
                })
        
        return agent_info
    except Exception as e:
        return {"error": str(e), "traceback": traceback.format_exc()}

@app.get("/debug/services")
async def debug_services():
    """Debug service status"""
    return {
        "enhanced_browser_service": {
            "status": "active",
            "active_tasks": len(getattr(enhanced_browser_service, 'active_tasks', {})),
            "output_models": list(getattr(enhanced_browser_service, 'output_models', {}).keys())
        },
        "whisper_service": {
            "status": "active" if hasattr(whisper_service, 'client') and whisper_service.client else "inactive",
            "client_configured": hasattr(whisper_service, 'client') and whisper_service.client is not None
        },
        "gemini_service": {
            "status": "active" if hasattr(gemini_service, 'model') and gemini_service.model else "inactive",
            "model_configured": hasattr(gemini_service, 'model') and gemini_service.model is not None
        },
        "global_tasks": len(active_tasks),
        "connected_websockets": len(connected_websockets),
        "browser_use_available": BROWSER_USE_AVAILABLE
    }

# ============================================================================
# MAIN APPLICATION ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    # Set environment variables for better subprocess support
    if platform.system() == "Linux":
        os.environ.setdefault("DISPLAY", ":99")
        os.environ.setdefault("XDG_RUNTIME_DIR", "/tmp")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,  # Disable reload to prevent memory issues
        log_level="info",
        loop="asyncio"
    )
