from pydantic import BaseModel, Field
from typing import Optional, Dict, Any

class AutomationRequest(BaseModel):
    command: str
    url: Optional[str] = None
    inputs: Optional[Dict[str, Any]] = None
    options: Optional[Dict[str, Any]] = None

class InteractiveCommandRequest(BaseModel):
    command: str
    session_id: str
    context: Optional[Dict[str, Any]] = None
    options: Optional[Dict[str, Any]] = None

class VoiceCommandOptions(BaseModel):
    language: Optional[str] = "en"
    model: Optional[str] = "whisper-1"
    timeout: Optional[int] = 30

class EnhancedAutomationRequest(BaseModel):
    prompt: str
    task_type: str = Field(default="automation", description="Type of automation task")
    output_format: str = Field(default="general", description="Desired output format")
    max_steps: Optional[int] = Field(default=10, description="Maximum number of automation steps")
    include_screenshot: Optional[bool] = Field(default=False, description="Include screenshots in result")
    custom_config: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional configuration options")