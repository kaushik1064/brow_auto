import React, { useState, useEffect, useRef, forwardRef, useImperativeHandle } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Bot, User, Loader2, CheckCircle, XCircle, Clock } from 'lucide-react';
import { automationAPI, TaskStatus } from '../services/api';

interface Message {
  id: string;
  type: 'user' | 'bot' | 'system';
  content: string;
  timestamp: Date;
  taskId?: string;
  status?: 'pending' | 'running' | 'completed' | 'failed';
}

interface ChatInterfaceProps {
  className?: string;
}

export const ChatInterface = forwardRef<any, ChatInterfaceProps>(({ className }, ref) => {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      type: 'bot',
      content: 'Hi! I can help you automate browser tasks. Just tell me what you want to do, like "Search for the latest AI news" or "Fill out a contact form on example.com".',
      timestamp: new Date()
    }
  ]);
  const [activeTaskIds, setActiveTaskIds] = useState<Set<string>>(new Set());
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Expose addMessage method to parent component
  useImperativeHandle(ref, () => ({
    addMessage: (message: Message) => {
      setMessages(prev => [...prev, message]);
    }
  }));

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(scrollToBottom, [messages]);

  // Poll for task status updates
  useEffect(() => {
    const pollInterval = setInterval(async () => {
      for (const taskId of activeTaskIds) {
        try {
          const status = await automationAPI.getTaskStatus(taskId);
          
          setMessages(prev => prev.map(msg => 
            msg.taskId === taskId ? { ...msg, status: status.status as any } : msg
          ));

          if (status.status === 'completed' || status.status === 'failed') {
            setActiveTaskIds(prev => {
              const newSet = new Set(prev);
              newSet.delete(taskId);
              return newSet;
            });

            // Add completion message
            if (status.status === 'completed') {
              const completionMessage: Message = {
                id: Date.now().toString(),
                type: 'bot',
                content: '✅ Task completed successfully! The automation has finished executing.',
                timestamp: new Date()
              };
              setMessages(prev => [...prev, completionMessage]);
            } else if (status.status === 'failed') {
              const errorMessage: Message = {
                id: Date.now().toString(),
                type: 'bot',
                content: `❌ Task failed: ${status.error || 'Unknown error occurred'}`,
                timestamp: new Date()
              };
              setMessages(prev => [...prev, errorMessage]);
            }
          }
        } catch (error) {
          console.error('Failed to get task status:', error);
        }
      }
    }, 2000);

    return () => clearInterval(pollInterval);
  }, [activeTaskIds]);

  const handleSendMessage = async (content: string, files?: File[]) => {
    if (!content.trim()) return;

    // Add user message
    const userMessage: Message = {
      id: Date.now().toString(),
      type: 'user',
      content,
      timestamp: new Date()
    };
    setMessages(prev => [...prev, userMessage]);

    try {
      // Check if it's a voice message
      if (content.includes('[Voice message')) {
        // Handle voice transcription if needed
        const botResponse: Message = {
          id: (Date.now() + 1).toString(),
          type: 'bot',
          content: 'Voice message received! Processing your request...',
          timestamp: new Date()
        };
        setMessages(prev => [...prev, botResponse]);
        return;
      }

      // Execute automation
      const response = await automationAPI.executeAutomation({
        prompt: content,
        task_type: content.includes('[Search:') ? 'search' : 
                  content.includes('[Think:') ? 'think' : 
                  content.includes('[Canvas:') ? 'canvas' : 'automation',
        include_screenshot: true
      });

      // Add bot response
      const botMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: 'bot',
        content: `🤖 Started automation task: "${content}"\n\nTask ID: ${response.task_id}`,
        timestamp: new Date(),
        taskId: response.task_id,
        status: 'running'
      };
      setMessages(prev => [...prev, botMessage]);

      // Track active task
      setActiveTaskIds(prev => new Set([...prev, response.task_id]));

    } catch (error) {
      console.error('Failed to execute automation:', error);
      
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: 'bot',
        content: '❌ Sorry, I encountered an error while processing your request. Please try again.',
        timestamp: new Date()
      };
      setMessages(prev => [...prev, errorMessage]);
    }
  };

  const getStatusIcon = (status?: string) => {
    switch (status) {
      case 'running':
      case 'pending':
        return <Loader2 className="h-4 w-4 animate-spin text-blue-500" />;
      case 'completed':
        return <CheckCircle className="h-4 w-4 text-green-500" />;
      case 'failed':
        return <XCircle className="h-4 w-4 text-red-500" />;
      default:
        return null;
    }
  };

  return (
    <div className={`flex flex-col h-full ${className}`}>
      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        <AnimatePresence>
          {messages.map((message) => (
            <motion.div
              key={message.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.3 }}
              className={`flex items-start gap-3 ${
                message.type === 'user' ? 'flex-row-reverse' : 'flex-row'
              }`}
            >
              {/* Avatar */}
              <div className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center ${
                message.type === 'user' 
                  ? 'bg-blue-500 text-white' 
                  : 'bg-gray-600 text-gray-200'
              }`}>
                {message.type === 'user' ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
              </div>

              {/* Message Content */}
              <div className={`flex-1 max-w-[80%] ${
                message.type === 'user' ? 'text-right' : 'text-left'
              }`}>
                <div className={`inline-block p-3 rounded-2xl ${
                  message.type === 'user'
                    ? 'bg-blue-500 text-white rounded-br-md'
                    : 'bg-gray-700 text-gray-100 rounded-bl-md'
                }`}>
                  <div className="whitespace-pre-wrap">{message.content}</div>
                  
                  {/* Status indicator for automation tasks */}
                  {message.taskId && (
                    <div className="flex items-center gap-2 mt-2 pt-2 border-t border-gray-600">
                      {getStatusIcon(message.status)}
                      <span className="text-sm opacity-80">
                        {message.status === 'running' ? 'Executing...' : 
                         message.status === 'completed' ? 'Completed' :
                         message.status === 'failed' ? 'Failed' : 'Pending'}
                      </span>
                    </div>
                  )}
                </div>
                
                <div className="text-xs text-gray-400 mt-1">
                  {message.timestamp.toLocaleTimeString()}
                </div>
              </div>
            </motion.div>
          ))}
        </AnimatePresence>
        <div ref={messagesEndRef} />
      </div>
    </div>
  );
});

ChatInterface.displayName = 'ChatInterface';
