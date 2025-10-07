# services/whisper_service.py
import aiofiles
import tempfile
import os
from groq import AsyncGroq
from config import settings
import logging

logger = logging.getLogger(__name__)

class WhisperService:
    def __init__(self):
        if hasattr(settings, 'GROQ_API_KEY') and settings.GROQ_API_KEY:
            self.client = AsyncGroq(api_key=settings.GROQ_API_KEY)
        else:
            self.client = None
            logger.warning("⚠️ Groq API key not configured - voice features will be limited")
    
    async def transcribe_audio(self, audio_data: bytes, filename: str = "audio.webm") -> str:
        """Transcribe audio data using Groq Whisper"""
        
        if not self.client:
            raise Exception("Groq API key not configured")
        
        # Create temporary file for audio data
        with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as temp_file:
            temp_file.write(audio_data)
            temp_file_path = temp_file.name
        
        try:
            # Transcribe using Groq Whisper
            with open(temp_file_path, 'rb') as audio_file:
                transcription = await self.client.audio.transcriptions.create(
                    file=(filename, audio_file.read()),
                    model="whisper-large-v3",
                    language="en",  # Auto-detect or specify language
                    response_format="text"
                )
            
            return transcription.strip()
        
        except Exception as e:
            logger.error(f"❌ Groq transcription failed: {str(e)}")
            raise Exception(f"Failed to transcribe audio: {str(e)}")
        
        finally:
            # Clean up temporary file
            if os.path.exists(temp_file_path):
                os.unlink(temp_file_path)

    async def process_voice_command(self, audio_data: bytes, filename: str = "recording.webm") -> dict:
        """Process voice command and return structured result"""
        try:
            transcription = await self.transcribe_audio(audio_data, filename)
            
            return {
                "success": True,
                "transcription": transcription,
                "audio_size": len(audio_data),
                "filename": filename,
                "service": "groq-whisper-large-v3",
                "timestamp": str(datetime.now())
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "audio_size": len(audio_data),
                "filename": filename,
                "timestamp": str(datetime.now())
            }

# Create singleton instance
whisper_service = WhisperService()
