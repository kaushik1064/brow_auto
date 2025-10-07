from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class AutomationRequest(BaseModel):
    prompt: str = Field(..., description="The automation task to perform")
    task_type: str = Field(default="automation", description="Type of task")
    include_screenshot: bool = Field(default=True, description="Include screenshots in response")

class VoiceTranscriptionRequest(BaseModel):
    audio_data: bytes = Field(..., description="Audio data to transcribe")

class AutomationResponse(BaseModel):
    task_id: str
    status: str
    message: str
    result: Optional[dict] = None
    screenshots: Optional[List[str]] = None
    execution_time: Optional[float] = None
    timestamp: datetime = Field(default_factory=datetime.now)

class TaskStatus(BaseModel):
    task_id: str
    status: str  # pending, running, completed, failed
    progress: int = 0
    current_step: Optional[str] = None
    error: Optional[str] = None
