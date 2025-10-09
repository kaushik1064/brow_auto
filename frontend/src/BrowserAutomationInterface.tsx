'use client';

import React, { useState, useRef, useEffect } from 'react';
import { PromptInputBox } from '@/components/ui/ai-prompt-box'; // ← Your component
import { ChatInterface } from '@/components/ChatInterface';
import { Bot, Settings, BarChart3, Wifi, WifiOff } from 'lucide-react';
import { Button } from '@/components/ui/button';

export const BrowserAutomationInterface: React.FC = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [isConnected, setIsConnected] = useState(false);
  const chatRef = useRef<any>(null);

  // Enhanced message handler for your advanced component
  const handleSendMessage = async (message: string, files?: File[]) => {
    if (!message.trim() && (!files || files.length === 0)) return;
    
    setIsLoading(true);
    
    try {
      // Handle different message types based on prefixes
      let taskType = 'automation';
      let actualMessage = message;
      
      if (message.startsWith('[Search:')) {
        taskType = 'research';
        actualMessage = message.replace(/^\[Search:\s*/, '').replace(/\]$/, '');
      } else if (message.startsWith('[Think:')) {
        taskType = 'extraction';
        actualMessage = message.replace(/^\[Think:\s*/, '').replace(/\]$/, '');
      } else if (message.startsWith('[Canvas:')) {
        taskType = 'ecommerce';
        actualMessage = message.replace(/^\[Canvas:\s*/, '').replace(/\]$/, '');
      }

      // API call with enhanced features
      const formData = new FormData();
      formData.append('prompt', actualMessage);
      formData.append('task_type', taskType);
      formData.append('include_screenshot', 'true');
      
      // Add files if provided
      if (files && files.length > 0) {
        files.forEach((file, index) => {
          formData.append(`file_${index}`, file);
        });
      }

      const response = await fetch('/api/automation/enhanced', {
        method: 'POST',
        body: formData // Using FormData for file support
      });

      const result = await response.json();
      
      if (chatRef.current && chatRef.current.addMessage) {
        chatRef.current.addMessage({
          type: 'bot',
          content: `✅ ${taskType} task started! Task ID: ${result.task_id}`,
          timestamp: new Date()
        });
      }
    } catch (error) {
      console.error('Error sending message:', error);
      if (chatRef.current && chatRef.current.addMessage) {
        chatRef.current.addMessage({
          type: 'bot',
          content: `❌ Error: ${error instanceof Error ? error.message : 'Unknown error'}`,
          timestamp: new Date()
        });
      }
    } finally {
      setIsLoading(false);
    }
  };

  // Voice recording handler
  const handleVoiceRecord = async (audioBlob: Blob) => {
    setIsLoading(true);
    
    try {
      const formData = new FormData();
      formData.append('audio_file', audioBlob, 'recording.webm');
      
      const response = await fetch('/api/voice/transcribe-and-execute', {
        method: 'POST',
        body: formData
      });

      const result = await response.json();
      
      if (chatRef.current && chatRef.current.addMessage) {
        chatRef.current.addMessage({
          type: 'user',
          content: `🎤 ${result.transcription}`,
          timestamp: new Date()
        });
        
        chatRef.current.addMessage({
          type: 'bot',
          content: `✅ Voice command processed! Task ID: ${result.task_id}`,
          timestamp: new Date()
        });
      }
    } catch (error) {
      console.error('Voice recording error:', error);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-zinc-900 via-zinc-800 to-zinc-900 text-white">
      <div className="container mx-auto max-w-6xl h-screen flex flex-col">
        {/* Header - same as before */}
        <header className="flex items-center justify-between p-6 border-b border-zinc-700">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-purple-600 rounded-xl flex items-center justify-center">
              <Bot className="h-6 w-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-white">Browser Automation Platform</h1>
              <p className="text-sm text-zinc-400">AI-powered automation with voice & file support</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className={`flex items-center gap-2 text-sm ${isConnected ? 'text-green-400' : 'text-red-400'}`}>
              {isConnected ? <Wifi className="w-4 h-4" /> : <WifiOff className="w-4 h-4" />}
              <span>{isConnected ? 'Connected' : 'Disconnected'}</span>
            </div>
            <Button variant="ghost" size="icon" className="text-zinc-400 hover:text-white">
              <Settings className="h-5 w-5" />
            </Button>
          </div>
        </header>

        {/* Main Content */}
        <div className="flex-1 flex flex-col min-h-0">
          <div className="flex-1 min-h-0">
            <ChatInterface ref={chatRef} className="h-full" />
          </div>

          {/* Your Advanced Prompt Input */}
          <div className="border-t border-zinc-700 p-4">
            <PromptInputBox
              onSend={handleSendMessage}
              onVoiceRecord={handleVoiceRecord} // ← Voice recording support
              isLoading={isLoading}
              placeholder="🎙️ Voice, 📎 Files, 🔍 Search, 🧠 Think, 🎨 Canvas - All supported!"
              className="bg-zinc-800 border-zinc-700"
            />
            
            {/* Enhanced feature info */}
            <div className="mt-2 text-xs text-zinc-500 text-center">
              💡 Try: Voice recording, drag & drop images, Search/Think/Canvas modes
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
