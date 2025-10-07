'use client';

import React, { useState, useEffect, useRef } from 'react';
import { PromptInputBox } from './ui/ai-prompt-box';
import { motion, AnimatePresence } from 'framer-motion';
import { Loader2, Settings, Activity, Wifi, WifiOff, TestTube } from 'lucide-react';

interface Message {
  id: string;
  type: 'user' | 'assistant';
  content: string;
  transcription?: string;
  executionTime?: number;
  timestamp: Date;
  tools?: string[];
  error?: boolean;
}

interface VoiceBrowserAPI {
  processTextCommand: (command: string, sessionId: string) => Promise<any>;
  processVoiceCommand: (audioBlob: Blob, sessionId: string) => Promise<any>;
  getAvailableTools: () => Promise<any>;
  checkHealth: () => Promise<any>;
  processInteractiveCommand: (command: string, sessionId: string) => Promise<any>;
}

class VoiceBrowserAPIClient implements VoiceBrowserAPI {
  private baseUrl: string;

  // ✅ FIXED: Use empty baseUrl for Next.js proxy
  constructor(baseUrl = '') {
    this.baseUrl = baseUrl;
  }

  async processTextCommand(command: string, sessionId: string) {
    console.log('🚀 Processing text command:', command);
    
    // ✅ FIXED: Using Next.js proxy route
    const response = await fetch(`${this.baseUrl}/api/command`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ command, session_id: sessionId }) // ✅ FIXED: No escape characters
    });
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }
    
    const result = await response.json();
    console.log('✅ Text command result:', result);
    return result;
  }

  async processInteractiveCommand(command: string, sessionId: string) {
    console.log('🎬 Processing interactive command:', command);
    
    const response = await fetch(`${this.baseUrl}/api/interactive-command`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ command, session_id: sessionId }) // ✅ FIXED: No escape characters
    });
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }
    
    const result = await response.json();
    console.log('✅ Interactive command result:', result);
    return result;
  }

  async processVoiceCommand(audioBlob: Blob, sessionId: string) {
    console.log('🎤 Processing voice command, blob size:', audioBlob.size);
    
    const formData = new FormData();
    formData.append('audio', audioBlob, 'recording.webm');
    formData.append('session_id', sessionId); // ✅ FIXED: No escape characters
    formData.append('provider', 'groq');

    const response = await fetch(`${this.baseUrl}/api/voice-command`, {
      method: 'POST',
      body: formData
    });
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }
    
    const result = await response.json();
    console.log('✅ Voice command result:', result);
    return result;
  }

  async getAvailableTools() {
    const response = await fetch(`${this.baseUrl}/api/tools`);
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }
    
    return response.json();
  }

  async checkHealth() {
    const response = await fetch(`${this.baseUrl}/health`);
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }
    
    return response.json();
  }

  async sendUserInput(input: string) {
    const response = await fetch(`${this.baseUrl}/api/user-input`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ input })
    });
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }
    
    return response.json();
  }
}

export const VoiceBrowserInterface: React.FC = () => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [sessionId] = useState(`session_${Date.now()}`); // ✅ FIXED: No escape characters
  const [apiClient] = useState(new VoiceBrowserAPIClient());
  const [availableTools, setAvailableTools] = useState<any[]>([]);
  const [isConnected, setIsConnected] = useState(false);
  const [connectionError, setConnectionError] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Interactive automation state
  const [interactiveWs, setInteractiveWs] = useState<WebSocket | null>(null);
  const [waitingForInput, setWaitingForInput] = useState(false);
  const [inputPrompt, setInputPrompt] = useState('');
  const [userInput, setUserInput] = useState('');

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Check backend connection and load tools on mount
  useEffect(() => {
    const initializeConnection = async () => {
      try {
        console.log('🔍 Initializing connection to backend...');
        
        const healthCheck = await apiClient.checkHealth();
        console.log('✅ Health check passed:', healthCheck);
        setIsConnected(true);
        setConnectionError(null);
        
        const toolsResponse = await apiClient.getAvailableTools();
        console.log('🔧 Tools loaded:', toolsResponse);
        if (toolsResponse.success) {
          setAvailableTools(Object.keys(toolsResponse.tools));
        }
        
        addMessage({
          type: 'assistant',
          content: `🎉 **Interactive Browser Use Voice Agent is ready!** 

I can help you automate web browsing tasks using AI, including **interactive automation** that asks for your input when needed.

**Standard Commands:**
• "Go to Google and search for cats"
• "Navigate to Wikipedia and find information about AI"
• "Take a screenshot and analyze the page"

**Interactive Commands (with user input):**
• "Go to AJIO website and login with number 9381880485 and ask me for OTP"
• "Navigate to any website and ask me what to search for"
• "Login to Gmail and ask me for the verification code"

**✨ Interactive features:**
- Automation pauses when user input is needed
- Modal prompts appear for OTP, passwords, or other inputs
- Real-time communication during automation

Try speaking or typing a command to get started!`
        });
        
      } catch (error) {
        console.error('❌ Connection failed:', error);
        setIsConnected(false);
        setConnectionError(error instanceof Error ? error.message : 'Unknown error');
        addMessage({
          type: 'assistant',
          content: `❌ **Could not connect to Interactive Browser Use backend server**

Please make sure your Python backend is running on http://localhost:8000

**To start the backend:**
\`\`\`bash
cd backend
python main.py
\`\`\`

**Check if it's running:**
- Open http://localhost:8000/health in your browser
- You should see a "healthy" status message`,
          error: true
        });
      }
    };

    initializeConnection();
  }, [apiClient]);

  // ✅ IMPROVED: WebSocket connection with better error handling
  useEffect(() => {
    if (isConnected && !interactiveWs) {
      const connectInteractiveWS = () => {
        // ✅ FIXED: Use appropriate WebSocket URL for development
        const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsHost = process.env.NODE_ENV === 'production' 
          ? window.location.host 
          : 'localhost:8000'; // Direct connection to Python backend in development
        
        const ws = new WebSocket(`${wsProtocol}//${wsHost}/ws/interactive/${sessionId}`);
        
        ws.onopen = () => {
          console.log('🔌 Interactive WebSocket connected');
        };
        
        ws.onmessage = (event) => {
          const data = JSON.parse(event.data);
          console.log('📨 Interactive message received:', data);
          
          if (data.type === 'user_input_request') { // ✅ FIXED: No escape characters
            setWaitingForInput(true);
            setInputPrompt(data.prompt);
            addMessage({
              type: 'assistant',
              content: `🤔 **User Input Needed:**\n\n${data.prompt}\n\nPlease provide the requested information in the modal that appeared.`
            });
          } else if (data.type === 'automation_status') { // ✅ FIXED: No escape characters
            addMessage({
              type: 'assistant', 
              content: `🔄 **Automation Status:** ${data.message}`
            });
          } else if (data.type === 'automation_result') { // ✅ FIXED: No escape characters
            addMessage({
              type: 'assistant',
              content: `✅ **Automation Complete:** ${JSON.stringify(data.data)}`
            });
          } else if (data.type === 'automation_error') { // ✅ FIXED: No escape characters
            addMessage({
              type: 'assistant',
              content: `❌ **Automation Error:** ${data.message}`,
              error: true
            });
          }
        };
        
        ws.onclose = () => {
          console.log('❌ Interactive WebSocket disconnected');
          setWaitingForInput(false);
          setInputPrompt('');
        };
        
        ws.onerror = (error) => {
          console.error('❌ Interactive WebSocket error:', error);
        };
        
        setInteractiveWs(ws);
      };
      
      connectInteractiveWS();
    }
    
    return () => {
      if (interactiveWs) {
        interactiveWs.close();
        setInteractiveWs(null);
      }
    };
  }, [isConnected, sessionId, interactiveWs]);

  const addMessage = (message: Omit<Message, 'id' | 'timestamp'>) => {
    const newMessage: Message = {
      ...message,
      id: `${message.type}_${Date.now()}_${Math.random()}`, // ✅ FIXED: No escape characters
      timestamp: new Date()
    };
    setMessages(prev => [...prev, newMessage]);
  };

  // Handle user input submission
  const handleUserInputSubmission = async () => {
    if (!userInput.trim() || !waitingForInput) return;
    
    try {
      // Send input via WebSocket
      if (interactiveWs && interactiveWs.readyState === WebSocket.OPEN) {
        interactiveWs.send(JSON.stringify({
          type: 'user_input_response', // ✅ FIXED: No escape characters
          input: userInput
        }));
        console.log('📤 Sent user input via WebSocket:', userInput);
      }
      
      // Also send via REST API as backup
      await apiClient.sendUserInput(userInput);
      
      addMessage({
        type: 'user',
        content: `📝 User Input: ${userInput}`
      });
      
      setUserInput('');
      setWaitingForInput(false);
      setInputPrompt('');
      
    } catch (error) {
      console.error('Failed to send user input:', error);
      addMessage({
        type: 'assistant',
        content: `❌ Failed to send input: ${error instanceof Error ? error.message : 'Unknown error'}`,
        error: true
      });
    }
  };

  // Handle interactive commands
  const handleInteractiveCommand = async (command: string) => {
    if (!command.trim()) return;

    if (!isConnected) {
      addMessage({
        type: 'assistant',
        content: '❌ **Not connected to backend**\n\nPlease check your Python server is running.',
        error: true
      });
      return;
    }

    console.log('🎬 Starting interactive command processing:', command);
    setIsProcessing(true);
    addMessage({ type: 'user', content: command });

    try {
      console.log('📡 Sending interactive request to Browser Use backend...');
      const result = await apiClient.processInteractiveCommand(command, sessionId);
      console.log('✅ Interactive automation result:', result);
      
      let responseContent = result.response || '✅ Interactive command executed successfully!';
      
      // Add execution details if available
      if (result.execution_results && result.execution_results.length > 0) { // ✅ FIXED: No escape characters
        const successfulActions = result.execution_results.filter((r: any) => r.success); // ✅ FIXED: No escape characters
        const failedActions = result.execution_results.filter((r: any) => !r.success); // ✅ FIXED: No escape characters
        
        if (successfulActions.length > 0) {
          responseContent += `\n\n✅ **Interactive Actions Completed:**\n${successfulActions.map((r: any) => `• ${r.description}`).join('\n')}`;
        }
        
        if (failedActions.length > 0) {
          responseContent += `\n\n❌ **Failed Actions:**\n${failedActions.map((r: any) => `• ${r.description}: ${r.error}`).join('\n')}`;
        }
      }

      addMessage({
        type: 'assistant',
        content: responseContent,
        executionTime: result.execution_time, // ✅ FIXED: No escape characters
        tools: result.execution_results?.map((r: any) => r.description) || [] // ✅ FIXED: No escape characters
      });
    } catch (error) {
      console.error('❌ Interactive command error:', error);
      addMessage({
        type: 'assistant',
        content: `❌ **Error processing interactive command:**\n\n${error instanceof Error ? error.message : 'Unknown error'}\n\nPlease check that your backend is running and try again.`,
        error: true
      });
    } finally {
      setIsProcessing(false);
    }
  };

  const handleTextCommand = async (command: string, files?: File[]) => {
    if (!command.trim()) return;

    if (!isConnected) {
      addMessage({
        type: 'assistant',
        content: '❌ **Not connected to backend**\n\nPlease check your Python server is running on http://localhost:8000',
        error: true
      });
      return;
    }

    // Auto-detect interactive commands
    const isInteractiveCommand = /\b(otp|login|ask me|user input|interactive|password|verify)\b/i.test(command);
    
    if (isInteractiveCommand) {
      console.log('🎬 Detected interactive command, using interactive handler');
      await handleInteractiveCommand(command);
      return;
    }

    console.log('🔄 Starting standard text command processing:', command);
    setIsProcessing(true);
    addMessage({ type: 'user', content: command });

    try {
      console.log('📡 Sending request to Browser Use backend...');
      const result = await apiClient.processTextCommand(command, sessionId);
      console.log('✅ Browser Use automation result:', result);
      
      let responseContent = result.response || '✅ Browser Use command executed successfully!';
      
      // Add execution details if available
      if (result.execution_results && result.execution_results.length > 0) { // ✅ FIXED: No escape characters
        console.log('📊 Detailed execution results:', result.execution_results); // ✅ FIXED: No escape characters
        const successfulActions = result.execution_results.filter((r: any) => r.success); // ✅ FIXED: No escape characters
        const failedActions = result.execution_results.filter((r: any) => !r.success); // ✅ FIXED: No escape characters
        
        if (successfulActions.length > 0) {
          responseContent += `\n\n✅ **Completed Browser Actions:**\n${successfulActions.map((r: any) => `• ${r.description}`).join('\n')}`;
          
          if (successfulActions.some((r: any) => r.data)) {
            const dataResults = successfulActions.filter((r: any) => r.data);
            if (dataResults.length > 0) {
              responseContent += `\n\n📄 **Extracted Data:**\n${dataResults.map((r: any) => `• ${r.data}`).slice(0, 3).join('\n')}`;
            }
          }
        }
        
        if (failedActions.length > 0) {
          responseContent += `\n\n❌ **Failed Actions:**\n${failedActions.map((r: any) => `• ${r.description}: ${r.error}`).join('\n')}`;
        }
      }

      addMessage({
        type: 'assistant',
        content: responseContent,
        executionTime: result.execution_time, // ✅ FIXED: No escape characters
        tools: result.execution_results?.map((r: any) => r.description) || [] // ✅ FIXED: No escape characters
      });
    } catch (error) {
      console.error('❌ Text command error:', error);
      addMessage({
        type: 'assistant',
        content: `❌ **Error processing Browser Use command:**\n\n${error instanceof Error ? error.message : 'Unknown error'}\n\nPlease check that your backend is running and try again.`,
        error: true
      });
    } finally {
      setIsProcessing(false);
    }
  };

  const handleVoiceCommand = async (audioBlob: Blob) => {
    if (!isConnected) {
      addMessage({
        type: 'assistant',
        content: '❌ **Not connected to backend**\n\nPlease check your Python server is running.',
        error: true
      });
      return;
    }

    console.log('🎤 Processing voice command, blob size:', audioBlob.size);
    setIsProcessing(true);
    
    addMessage({ type: 'user', content: '🎤 Processing voice command...' });

    try {
      console.log('📡 Sending voice data to Browser Use backend...');
      const result = await apiClient.processVoiceCommand(audioBlob, sessionId);
      console.log('✅ Voice command result:', result);
      
      // Remove temporary message
      setMessages(prev => prev.filter(m => !m.content.includes('🎤 Processing')));
      
      // Add transcribed user message
      addMessage({
        type: 'user',
        content: result.transcription || '[Voice command processed]',
        transcription: result.transcription
      });

      // Add assistant response
      let responseContent = result.response || '✅ Voice command executed successfully!';
      
      if (result.execution_results && result.execution_results.length > 0) { // ✅ FIXED: No escape characters
        const successfulActions = result.execution_results.filter((r: any) => r.success); // ✅ FIXED: No escape characters
        const failedActions = result.execution_results.filter((r: any) => !r.success); // ✅ FIXED: No escape characters
        
        if (successfulActions.length > 0) {
          responseContent += `\n\n✅ **Browser Actions Completed:**\n${successfulActions.map((r: any) => `• ${r.description}`).join('\n')}`;
        }
        
        if (failedActions.length > 0) {
          responseContent += `\n\n❌ **Failed Actions:**\n${failedActions.map((r: any) => `• ${r.description}: ${r.error}`).join('\n')}`;
        }
      }

      addMessage({
        type: 'assistant',
        content: responseContent,
        executionTime: result.execution_time, // ✅ FIXED: No escape characters
        tools: result.execution_results?.map((r: any) => r.description) || [] // ✅ FIXED: No escape characters
      });
    } catch (error) {
      console.error('❌ Voice command error:', error);
      setMessages(prev => prev.filter(m => !m.content.includes('🎤 Processing')));
      addMessage({
        type: 'assistant',
        content: `❌ **Error processing voice command:**\n\n${error instanceof Error ? error.message : 'Unknown error'}`,
        error: true
      });
    } finally {
      setIsProcessing(false);
    }
  };

  const testBrowserUse = async () => {
    console.log('🧪 Testing Browser Use integration...');
    setIsProcessing(true);
    
    try {
      const health = await apiClient.checkHealth();
      console.log('✅ Health check passed:', health);
      
      const tools = await apiClient.getAvailableTools();
      console.log('✅ Tools loaded:', tools);
      
      console.log('3. Testing simple browser command...');
      addMessage({ type: 'user', content: '🧪 Testing Browser Use with: navigate to example.com' });
      
      const result = await apiClient.processTextCommand('navigate to example.com', sessionId);
      console.log('✅ Browser command result:', result);
      
      addMessage({
        type: 'assistant',
        content: `🧪 **Browser Use Test Results:**\n\n✅ Health Check: ${health.status}\n✅ Tools Available: ${Object.keys(tools.tools || {}).length}\n✅ Browser Automation: ${result.success ? 'Working' : 'Failed'}\n\n**Full Test Response:**\n${result.response}`,
        tools: ['browser_use_test'] // ✅ FIXED: No escape characters
      });
      
    } catch (error) {
      console.error('❌ Test failed:', error);
      addMessage({
        type: 'assistant',
        content: `❌ **Browser Use Test Failed:**\n\n${error instanceof Error ? error.message : 'Unknown error'}\n\nPlease check your backend is running properly.`,
        error: true
      });
    } finally {
      setIsProcessing(false);
    }
  };

  const clearMessages = () => {
    setMessages([]);
    addMessage({
      type: 'assistant',
      content: `🎉 **Messages cleared!** 

Ready for new browser automation commands. Try:
• "Go to Google and search for something"
• "Navigate to any website and analyze it"
• "Go to AJIO and login with OTP support"`
    });
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
      <div className="container mx-auto px-4 py-8 max-w-4xl">
        {/* Header */}
        <motion.div 
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center mb-8"
        >
          <h1 className="text-4xl font-bold text-white mb-2">
            🎬 Interactive Browser Use Voice Agent
          </h1>
          <p className="text-gray-300 mb-4">
            AI-powered browser automation with real-time user interaction
          </p>
          
          {/* Status Bar */}
          <div className="flex items-center justify-center gap-4 text-sm flex-wrap">
            <div className={`flex items-center gap-2 ${isConnected ? 'text-green-400' : 'text-red-400'}`}>
              {isConnected ? <Wifi className="w-4 h-4" /> : <WifiOff className="w-4 h-4" />}
              <span>{isConnected ? 'Connected' : 'Disconnected'}</span>
            </div>
            
            <div className="text-gray-400">•</div>
            
            <div className="flex items-center gap-2 text-gray-400">
              <Settings className="w-4 h-4" />
              <span>{availableTools.length} Browser Use tools</span>
            </div>
            
            <div className="text-gray-400">•</div>
            
            <div className="flex items-center gap-2 text-gray-400">
              <Activity className="w-4 h-4" />
              <span>Session: {sessionId.slice(-8)}</span>
            </div>

            {/* Interactive WebSocket status */}
            <div className="text-gray-400">•</div>
            
            <div className={`flex items-center gap-2 ${interactiveWs && interactiveWs.readyState === WebSocket.OPEN ? 'text-blue-400' : 'text-gray-400'}`}>
              🎬 <span>Interactive</span>
            </div>
          </div>

          <div className="mt-4 flex gap-2 justify-center flex-wrap">
            <button
              onClick={testBrowserUse}
              disabled={isProcessing || !isConnected}
              className="flex items-center gap-2 px-4 py-2 bg-yellow-600 hover:bg-yellow-700 text-white rounded-lg text-sm transition-colors disabled:opacity-50"
            >
              <TestTube className="w-4 h-4" />
              Test Browser Use
            </button>
            
            {messages.length > 1 && (
              <button
                onClick={clearMessages}
                className="px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded-lg text-sm transition-colors"
              >
                Clear Chat
              </button>
            )}
          </div>
        </motion.div>

        {/* Messages Area */}
        <motion.div 
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          className="bg-white/10 backdrop-blur-lg rounded-2xl p-6 mb-6 h-96 overflow-y-auto relative"
        >
          <AnimatePresence>
            {messages.map((message) => (
              <motion.div
                key={message.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -20 }}
                className={`mb-4 ${
                  message.type === 'user' ? 'text-right' : 'text-left'
                }`}
              >
                <div
                  className={`inline-block max-w-[80%] p-4 rounded-2xl ${
                    message.type === 'user'
                      ? 'bg-blue-600 text-white'
                      : message.error
                      ? 'bg-red-600/20 border border-red-500/30 text-red-200'
                      : 'bg-white/20 text-gray-100'
                  }`}
                >
                  <div className="text-sm mb-2 whitespace-pre-wrap">{message.content}</div>
                  
                  {message.transcription && message.type === 'user' && (
                    <div className="text-xs opacity-75 italic border-t border-white/20 pt-2 mt-2">
                      🎤 Transcribed from voice
                    </div>
                  )}
                  
                  {message.tools && message.tools.length > 0 && (
                    <div className="text-xs opacity-75 mt-2 border-t border-white/20 pt-2">
                      🔧 Browser Use tools: {message.tools.slice(0, 2).join(', ')}
                      {message.tools.length > 2 && ` +${message.tools.length - 2} more`}
                    </div>
                  )}
                  
                  <div className="flex items-center justify-between text-xs opacity-50 mt-2">
                    <span>{message.timestamp.toLocaleTimeString()}</span>
                    {message.executionTime && (
                      <span>⏱️ {message.executionTime}ms</span>
                    )}
                  </div>
                </div>
              </motion.div>
            ))}
          </AnimatePresence>
          
          {isProcessing && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="text-center py-4"
            >
              <Loader2 className="animate-spin h-6 w-6 text-blue-400 mx-auto mb-2" />
              <p className="text-gray-300 text-sm">
                {messages.some(m => m.content.includes('🎤')) 
                  ? 'Transcribing and processing with Browser Use...' 
                  : waitingForInput
                  ? 'Automation paused - waiting for your input...'
                  : 'Browser Use is working on your request...'}
              </p>
            </motion.div>
          )}
          
          <div ref={messagesEndRef} />
        </motion.div>

        {/* User Input Modal */}
        {waitingForInput && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50"
          >
            <motion.div
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              className="bg-white rounded-lg p-6 max-w-md w-full mx-4 shadow-2xl"
            >
              <h3 className="text-lg font-semibold text-gray-900 mb-4">🤔 User Input Required</h3>
              <p className="text-gray-600 mb-4">{inputPrompt}</p>
              
              <input
                type="text"
                value={userInput}
                onChange={(e) => setUserInput(e.target.value)}
                placeholder="Enter your response..."
                className="w-full p-3 border border-gray-300 rounded-lg mb-4 focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                onKeyPress={(e) => e.key === 'Enter' && handleUserInputSubmission()}
                autoFocus
              />
              
              <div className="flex gap-2">
                <button
                  onClick={handleUserInputSubmission}
                  className="flex-1 bg-blue-600 text-white py-2 px-4 rounded-lg hover:bg-blue-700 transition-colors"
                  disabled={!userInput.trim()}
                >
                  Submit
                </button>
                <button
                  onClick={() => {
                    setWaitingForInput(false);
                    setUserInput('');
                    setInputPrompt('');
                  }}
                  className="px-4 py-2 text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
                >
                  Cancel
                </button>
              </div>
            </motion.div>
          </motion.div>
        )}

        {/* AI Prompt Box */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
        >
          <PromptInputBox
            onSend={handleTextCommand}
            onVoiceRecord={handleVoiceCommand}
            isLoading={isProcessing}
            placeholder={
              isConnected
                ? waitingForInput 
                  ? "Automation paused - please provide input in the modal above"
                  : "Speak or type your browser automation command..."
                : "Backend disconnected - please start your Python server"
            }
            className={!isConnected || waitingForInput ? "opacity-50" : ""}
            disabled={waitingForInput}
          />
        </motion.div>

        {/* Connection Error */}
        {connectionError && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="mt-4 p-4 bg-red-600/20 border border-red-500/30 rounded-lg"
          >
            <p className="text-red-200 text-sm">
              <strong>🔌 Connection Error:</strong> {connectionError}
            </p>
            <p className="text-red-300 text-xs mt-2">
              Make sure your Python backend is running: <code>cd backend && python main.py</code>
            </p>
          </motion.div>
        )}

        {/* Interactive command buttons */}
        {isConnected && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.4 }}
            className="mt-4 space-y-3"
          >
            {/* Standard Commands */}
            <div className="text-center">
              <p className="text-gray-400 text-sm mb-2">Standard Commands</p>
              <div className="flex flex-wrap gap-2 justify-center">
                <button
                  onClick={() => handleTextCommand('navigate to google.com')}
                  disabled={isProcessing || waitingForInput}
                  className="px-3 py-1 bg-blue-600/20 hover:bg-blue-600/40 text-blue-200 rounded-full text-xs transition-colors disabled:opacity-50"
                >
                  Go to Google
                </button>
                <button
                  onClick={() => handleTextCommand('navigate to github.com')}
                  disabled={isProcessing || waitingForInput}
                  className="px-3 py-1 bg-purple-600/20 hover:bg-purple-600/40 text-purple-200 rounded-full text-xs transition-colors disabled:opacity-50"
                >
                  Visit GitHub
                </button>
                <button
                  onClick={() => handleTextCommand('navigate to example.com and analyze the page')}
                  disabled={isProcessing || waitingForInput}
                  className="px-3 py-1 bg-green-600/20 hover:bg-green-600/40 text-green-200 rounded-full text-xs transition-colors disabled:opacity-50"
                >
                  Analyze Example.com
                </button>
              </div>
            </div>

            {/* Interactive Commands */}
            <div className="text-center">
              <p className="text-yellow-400 text-sm mb-2">🎬 Interactive Commands (with OTP/User Input)</p>
              <div className="flex flex-wrap gap-2 justify-center">
                <button
                  onClick={() => handleInteractiveCommand('go to ajio website and login with number 9381880485 and ask me for the otp once you clicked on continue')}
                  disabled={isProcessing || waitingForInput}
                  className="px-3 py-1 bg-orange-600/20 hover:bg-orange-600/40 text-orange-200 rounded-full text-xs transition-colors disabled:opacity-50"
                >
                  🔐 AJIO Login with OTP
                </button>
                <button
                  onClick={() => handleInteractiveCommand('go to any website and ask me what to search for')}
                  disabled={isProcessing || waitingForInput}
                  className="px-3 py-1 bg-pink-600/20 hover:bg-pink-600/40 text-pink-200 rounded-full text-xs transition-colors disabled:opacity-50"
                >
                  🤔 Interactive Search
                </button>
                <button
                  onClick={() => handleInteractiveCommand('navigate to gmail.com and ask me for login credentials')}
                  disabled={isProcessing || waitingForInput}
                  className="px-3 py-1 bg-indigo-600/20 hover:bg-indigo-600/40 text-indigo-200 rounded-full text-xs transition-colors disabled:opacity-50"
                >
                  📧 Gmail Interactive Login
                </button>
              </div>
            </div>
          </motion.div>
        )}
      </div>
    </div>
  );
};
