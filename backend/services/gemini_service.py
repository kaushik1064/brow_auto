# services/gemini_service.py
import google.generativeai as genai
from config import settings
from typing import List, Dict, Any
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class GeminiService:
    def __init__(self):
        if hasattr(settings, 'GOOGLE_API_KEY') and settings.GOOGLE_API_KEY:
            genai.configure(api_key=settings.GOOGLE_API_KEY)
            self.model = genai.GenerativeModel('gemini-2.5-flash')
        else:
            self.model = None
            logger.warning("⚠️ Google API key not configured - Gemini features will be limited")
    
    async def process_automation_request(self, prompt: str, task_type: str = "automation") -> str:
        """Process the user prompt and convert it to a structured automation task"""
        
        if not self.model:
            return f"Enhanced task: {prompt} (Type: {task_type})"
        
        system_prompt = f"""
        You are an AI assistant that converts user requests into browser automation tasks.
        The user wants to automate: "{prompt}"
        
        Task type: {task_type}
        
        Please provide a clear, specific automation task description that can be executed by a browser automation tool.
        Focus on:
        1. Specific websites to visit
        2. Elements to interact with
        3. Data to extract or actions to perform
        4. Expected outcomes
        
        For interactive tasks that require user input (like OTP, login credentials), explicitly mention:
        - When to pause for user input
        - What type of input is needed
        - How to continue after receiving input
        
        Keep the response concise and actionable.
        """
        
        try:
            response = self.model.generate_content(system_prompt)
            return response.text.strip()
        except Exception as e:
            logger.error(f"❌ Gemini processing failed: {str(e)}")
            # Fallback to original prompt
            return f"Enhanced task: {prompt}"
    
    async def analyze_automation_result(self, task: str, result: Dict[str, Any]) -> str:
        """Analyze the automation result and provide a human-friendly summary"""
        
        if not self.model:
            return f"Task '{task}' completed. Result: {result.get('content', 'Success')}"
        
        analysis_prompt = f"""
        Analyze this browser automation result:
        
        Original Task: {task}
        Result: {result}
        
        Provide a clear, concise summary of what was accomplished, any important findings,
        and whether the task was completed successfully.
        
        Focus on:
        - What actions were taken
        - What data was found or extracted
        - Whether the user's goal was achieved
        - Any issues or limitations encountered
        
        Keep the response user-friendly and informative.
        """
        
        try:
            response = self.model.generate_content(analysis_prompt)
            return response.text.strip()
        except Exception as e:
            logger.error(f"❌ Gemini analysis failed: {str(e)}")
            return f"Task '{task}' completed. Raw result: {result}"
    
    async def enhance_voice_command(self, transcription: str) -> str:
        """Enhance voice transcription for better automation understanding"""
        
        if not self.model:
            return transcription
        
        enhancement_prompt = f"""
        The user spoke this command: "{transcription}"
        
        Please enhance this voice command for browser automation by:
        1. Correcting any transcription errors
        2. Making the intent clearer
        3. Adding specific details if the command is too vague
        4. Ensuring it's actionable for browser automation
        
        Return only the enhanced command, nothing else.
        """
        
        try:
            response = self.model.generate_content(enhancement_prompt)
            enhanced = response.text.strip()
            return enhanced if enhanced else transcription
        except Exception as e:
            logger.error(f"❌ Voice enhancement failed: {str(e)}")
            return transcription

# Create singleton instance
gemini_service = GeminiService()
